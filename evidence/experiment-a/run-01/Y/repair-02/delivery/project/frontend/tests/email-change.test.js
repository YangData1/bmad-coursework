import { test } from 'node:test'
import assert from 'node:assert/strict'
import { reactive } from 'vue'
import { createEmailChange, emailChangePath } from '../src/email-change.js'
import { createAuth } from '../src/auth.js'
import { ApiError } from '../src/api.js'

const initial = { account: { account_id: 1, email: 'old@example.org', email_version: 1, membership_status: 'none', role: 'member' }, permissions: { own_account: true } }
const flow = () => ({ account_id: 1, flow_id: 8, flow_token: 'x'.repeat(43), generation: 1, submission_version: 1,
  email: 'new@example.org', email_version: 1, send_state: 'accepted', server_now: '2026-11-24T00:00:00Z', resend_at: '2026-11-24T00:01:00Z' })
const gate = () => { let resolve, reject; const promise = new Promise((a, b) => { resolve = a; reject = b }); return { promise, resolve, reject } }
async function setup(handler, actual = false) {
  let saved = structuredClone(initial), time = 0
  const calls = []
  const auth = actual ? createAuth(async () => structuredClone(saved), () => {}) : {
    state: reactive({ status: 'authenticated', ...structuredClone(saved) }),
    async check() { this.state.account = structuredClone(saved.account); return true },
  }
  if (actual) await auth.check()
  const changed = () => { saved.account.email = 'new@example.org'; saved.account.email_version = 2 }
  const send = async (path, options) => {
    calls.push({ path, ...options })
    if (handler) return handler(path, options, { changed, auth })
    if (path.endsWith('start')) return flow()
    changed(); return structuredClone(saved)
  }
  const model = createEmailChange(auth, send, () => time)
  model.state.email = 'new@example.org'
  return { model, auth, calls, changed, clock: n => { time = n; model.tick() } }
}

for (const actual of [false, true]) test(`同页开始→验证→核对同一身份，真实auth=${actual}`, async () => {
  const { model, calls } = await setup(null, actual)
  assert.equal(await model.begin(), true)
  assert.equal(model.state.current.email, 'old@example.org')
  model.state.code = '001234'
  assert.equal(await model.complete(), true)
  assert.equal(model.state.current.email, 'new@example.org'); assert.equal(model.state.flow, null)
  assert.equal(model.state.code, ''); assert.match(model.state.notice, /已核对/)
  assert.deepEqual(calls[1].body, { flow_id: 8, flow_token: 'x'.repeat(43), generation: 1, submission_version: 1, email: 'new@example.org', code: '001234' })
  model.dispose()
})

for (const send_state of ['accepted', 'failed', 'unknown']) test(`发送${send_state}不等于已更换`, async () => {
  const { model } = await setup(() => ({ ...flow(), send_state }))
  await model.begin(); assert.equal(model.state.current.email, 'old@example.org')
  assert.equal(model.state.flow.send_state, send_state)
  assert.match(model.state.notice, send_state === 'unknown' ? /发送结果未确认/ : send_state === 'failed' ? /明确失败/ : /提交发送/)
  if (send_state === 'failed') { model.state.code = '001234'; assert.equal(await model.complete(), false) }
  model.dispose()
})

test('格式错误不发请求；已占用保留普通输入并就近提示', async () => {
  const { model, calls } = await setup(() => { throw new ApiError('已注册', 'EMAIL_REGISTERED', null, { email: '请换另一个地址' }) })
  model.state.email = 'bad'; assert.equal(await model.begin(), false); assert.equal(calls.length, 0)
  model.state.email = 'new@example.org'; await model.begin()
  assert.equal(model.state.email, 'new@example.org'); assert.equal(model.state.fields.email, '请换另一个地址')
  model.dispose()
})

test('60秒限制用服务器差值及单调时钟；过早不替代原流程', async () => {
  const { model, calls, clock } = await setup()
  await model.begin(); const token = model.state.flow.flow_token
  clock(59999); assert.equal(model.remaining(), 1); assert.equal(await model.begin(), false)
  assert.equal(model.state.flow.flow_token, token); assert.equal(calls.length, 1)
  clock(60000); assert.equal(model.remaining(), 0); assert.equal(await model.begin(), true)
  model.dispose()
})

test('服务端过早响应只更新时间，不泄露/替换原流程', async () => {
  let count = 0
  const { model, clock } = await setup(() => {
    if (!count++) return flow()
    throw new ApiError('过早', 'RESEND_TOO_EARLY', null, {}, { ...flow(), server_now: '2026-11-24T00:00:30Z' })
  })
  await model.begin(); clock(60000); await model.begin()
  assert.equal(model.remaining(), 30); assert.equal(model.state.flow.generation, 1); model.dispose()
})

test('错误/过期码保留目标、清验证码；不误报成功', async () => {
  for (const code of ['CODE_INCORRECT', 'CODE_UNAVAILABLE']) {
    const { model } = await setup(path => {
      if (path.endsWith('start')) return flow()
      throw new ApiError('码不可用', code, null, { code: '请重新输入或获取' })
    })
    await model.begin(); model.state.code = '123456'; await model.complete()
    assert.equal(model.state.flow.email, 'new@example.org'); assert.equal(model.state.code, '')
    assert.equal(model.state.current.email, 'old@example.org'); assert.equal(model.state.uncertain, false)
    assert.equal(model.state.fields.code, '请重新输入或获取'); model.dispose()
  }
})

for (const committed of [false, true]) test(`最终响应丢失先GET核对，已提交=${committed}，不自动重放`, async () => {
  const { model, calls } = await setup((path, _, { changed }) => {
    if (path.endsWith('start')) return flow()
    if (committed) changed()
    throw new ApiError('中断', 'NETWORK_UNKNOWN')
  }, true)
  await model.begin(); model.state.code = '123456'; await model.complete()
  assert.equal(calls.filter(c => c.path.endsWith('complete')).length, 1)
  assert.equal(model.state.current.email, committed ? 'new@example.org' : 'old@example.org')
  assert.match(model.state.notice, committed ? /已更换/ : /尚未更换/); model.dispose()
})

test('发送响应丢失，清旧能力并等待，不冒充换绑结果未知', async () => {
  const { model, calls } = await setup(() => { throw new ApiError('中断', 'NETWORK_UNKNOWN') })
  await model.begin(); assert.equal(model.state.flow, null); assert.equal(model.state.uncertain, false)
  assert.match(model.state.notice, /发送结果未确认/); assert.equal(model.remaining(), 60)
  await model.begin(); assert.equal(calls.length, 1); model.dispose()
})

for (const state of ['checking', 'anonymous', 'other_account', 'dispose']) test(`发送晚响应在${state}后不回填`, async () => {
  const pending = gate(); const { model, auth } = await setup(() => pending.promise)
  const sent = model.begin(); await Promise.resolve(); await Promise.resolve()
  if (state === 'dispose') model.dispose()
  else if (state === 'other_account') auth.state.account = { account_id: 2 }
  else auth.state.status = state
  pending.resolve(flow()); await sent
  assert.equal(model.state.flow, null)
  if (state !== 'checking') assert.equal(model.state.email, '')
  model.dispose()
})

test('取消/离开仅清内存能力，原邮箱保持，重新获取仍受限制', async () => {
  const { model, calls } = await setup()
  await model.begin(); model.state.code = '123456'; model.edit()
  assert.equal(model.state.flow, null); assert.equal(model.state.code, '')
  assert.equal(model.state.current.email, 'old@example.org'); assert.equal(calls.length, 1)
  assert.equal(await model.begin(), false); model.dispose()
})

test('取消后换另一目标不额外增加跨目标冷却，原目标仍受60秒限制', async () => {
  const { model, calls } = await setup()
  await model.begin(); model.edit(); assert.equal(model.remaining(), 60)
  model.state.email = 'another@example.org'; assert.equal(model.remaining(), 0)
  assert.equal(await model.begin(), true); assert.equal(calls.length, 2)
  assert.equal(calls[1].body.email, 'another@example.org'); model.dispose()
})

test('核对失败保持结果未知，禁提交且可手动再次核对', async () => {
  const { model, auth } = await setup((path) => {
    if (path.endsWith('start')) return flow()
    auth.check = async () => { auth.state.status = 'error'; return false }
    throw new ApiError('中断', 'NETWORK_UNKNOWN')
  })
  await model.begin(); model.state.code = '123456'; await model.complete()
  assert.equal(model.state.uncertain, true); assert.equal(model.state.current, null)
  assert.equal(await model.complete(), false); model.dispose()
})

test('重复操作在处理中不产生第二POST', async () => {
  const pending = gate(); const { model, calls } = await setup(() => pending.promise)
  const first = model.begin(); await Promise.resolve(); await Promise.resolve()
  assert.equal(await model.begin(), false); pending.resolve(flow()); await first
  assert.equal(calls.length, 1); model.dispose()
})

for (const action of ['start', 'complete']) test(`身份重新核实后${action}旧失败不能覆盖新状态`, async () => {
  const pending = gate()
  const { model, auth } = await setup(path => path.endsWith('start') && action === 'complete' ? flow() : pending.promise)
  if (action === 'complete') { await model.begin(); model.state.code = '123456' }
  const job = action === 'start' ? model.begin() : model.complete()
  await Promise.resolve(); await Promise.resolve()
  auth.state.status = 'checking'; auth.state.status = 'authenticated'
  model.state.notice = '新的核实结果'
  pending.reject(new ApiError('旧请求字段错误', 'VALIDATION_ERROR', null, { email: '旧字段错误' }))
  await job
  assert.equal(model.state.error, ''); assert.deepEqual(model.state.fields, {})
  assert.equal(model.state.notice, '新的核实结果'); model.dispose()
})

test('同一账号邮箱版本由另一页变化，清旧能力并展示当前地址', async () => {
  const { model, auth } = await setup()
  await model.begin(); model.state.code = '123456'
  auth.state.account = { ...initial.account, email: 'another@example.org', email_version: 3 }
  assert.equal(model.state.flow, null); assert.equal(model.state.code, '')
  assert.equal(model.state.current.email, 'another@example.org'); model.dispose()
})

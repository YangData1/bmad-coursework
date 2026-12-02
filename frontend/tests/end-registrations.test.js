import { test } from 'node:test'
import assert from 'node:assert/strict'
import { reactive } from 'vue'
import { ApiError } from '../src/api.js'
import { createAuth } from '../src/auth.js'
import { createUsageRegistration, createEndRegistration, unknownResult } from '../src/usage-registrations.js'

const now = '2026-12-02T12:00:00.000Z'
const item = { id: 7, account_id: 1, server_id: 3, estimate_kind: 'unknown', expected_end_at: null,
  updated_at: now, created_at: now, version: 1, ended_at: null, end_kind: null, change_note: '' }
const ended = { ...item, version: 2, ended_at: now, end_kind: 'self', end_reason: '本人结束', ended_by: 1 }
const gate = () => { let resolve, reject; const promise = new Promise((a, b) => { resolve = a; reject = b }); return { promise, resolve, reject } }
const settle = () => new Promise(resolve => setImmediate(resolve))
function setup({ auth: supplied, send: suppliedSend } = {}) {
  let stored = { ...item }, old = { ...item }, posts = 0, checks = 0
  const account = { account_id: 1, login_name: '虚构本人' }
  const auth = supplied || createAuth(async () => ({ account, permissions: { shared: true } }), () => {})
  const send = async (path, options) => {
    if (options) { posts++; if (suppliedSend) return suppliedSend(path, options); old = { ...ended }; stored = null; return { registration: old, server_now: now } }
    if (path.startsWith('/api/registrations/')) { checks++; if (suppliedSend) return suppliedSend(path); return { registration: old, server_now: now } }
    return { server: { id: Number(path.split('/').at(-1)), name: '<script>虚构完整名</script>', enabled: true }, registration: stored,
      plans: stored ? [{ ...stored, platform_account: '虚构平台', research_group: '虚构组', email: 'end@example.org', member_disabled: false }] : [], server_now: now }
  }
  const usage = createUsageRegistration(auth, send)
  const end = createEndRegistration(auth, usage, send)
  return { auth, usage, end, start: async () => { await auth.check(); await usage.load(3) }, dispose: () => { end.dispose(); usage.dispose() },
    counts: () => ({ posts, checks }), setStored: value => { stored = value }, setOld: value => { old = value } }
}

test('真实createAuth核实后打开目标，取消零写；确认后刷新共享表并保留原ID结果', async () => {
  const s = setup(); await s.start()
  assert.equal(await s.end.ask(), true)
  assert.equal(s.end.state.confirmation.id, 7); assert.equal(s.end.state.confirmation.login_name, '虚构本人')
  s.end.cancel(); assert.equal(s.end.state.confirmation, null); assert.equal(s.counts().posts, 0)
  s.usage.state.feedback = '先前创建已保存'; s.usage.state.outcome = 'saved'
  await s.end.ask(); assert.equal(await s.end.confirm(), true)
  assert.equal(s.counts().posts, 1); assert.equal(s.usage.state.registration, null); assert.deepEqual(s.usage.state.plans, [])
  assert.equal(s.end.state.result.id, 7); assert.equal(s.end.state.uncertain, false)
  assert.equal(s.usage.state.feedback, ''); s.dispose()
})

for (const persisted of [true, false]) test(`丢响应原ID核对，已提交=${persisted}；不以当前新条/空表推断，不自动重放`, async () => {
  const calls = []; let readFails = true
  const s = setup({ send: async (path, options) => {
    calls.push({ path, options })
    if (options) throw new ApiError('连接丢失', 'NETWORK_UNKNOWN')
    if (readFails) throw new ApiError('读取失败', 'DATABASE_UNAVAILABLE')
    return { registration: persisted ? ended : item, server_now: now }
  } })
  await s.start(); await s.end.ask(); await s.end.confirm()
  assert.equal(s.end.state.uncertain, true); assert.equal(s.end.state.feedback, unknownResult)
  assert.equal(await s.end.ask(), false); assert.equal(s.counts().posts, 1)
  s.setStored(persisted ? { ...item, id: 8 } : null); await s.usage.load()
  assert.equal(s.end.state.uncertain, true)
  assert.equal(await s.end.checkResult(), false); assert.equal(s.end.state.uncertain, true)
  readFails = false; assert.equal(await s.end.checkResult(), true)
  assert.equal(s.counts().posts, 1); assert.equal(s.end.state.result.id, 7)
  assert.equal(s.end.state.result.ended_at, persisted ? now : null)
  assert.equal(s.usage.state.registration?.id, persisted ? 8 : undefined)
  assert.ok(calls.filter(c => !c.options).every(c => c.path === '/api/registrations/7')); s.dispose()
})

test('并发连点仅一次POST，晚R结果不移除刷新读回的新N', async () => {
  const pending = gate(); const s = setup({ send: async (_path, options) => options ? pending.promise : { registration: ended, server_now: now } })
  await s.start(); await s.end.ask()
  const ending = s.end.confirm(); await settle()
  assert.equal(await s.end.confirm(), false)
  s.setStored({ ...item, id: 8 }); pending.resolve({ registration: ended, server_now: now })
  assert.equal(await ending, true)
  assert.equal(s.usage.state.registration.id, 8); assert.equal(s.end.state.result.id, 7); assert.equal(s.counts().posts, 1); s.dispose()
})

for (const change of ['target', 'revoked', 'account', 'anonymous', 'dispose']) test(`结束晚响应遇${change}不回填原目标`, async () => {
  const pending = gate()
  const auth = { state: reactive({ status: 'authenticated', account: { account_id: 1 }, permissions: { shared: true } }), async check() { return true } }
  const s = setup({ auth, send: () => pending.promise }); await s.start(); await s.end.ask()
  const ending = s.end.confirm(); await settle()
  if (change === 'target') { s.setStored(null); await s.usage.load(4) }
  else if (change === 'revoked') auth.state.permissions.shared = false
  else if (change === 'account') auth.state.account = { account_id: 2 }
  else if (change === 'anonymous') auth.state.status = 'anonymous'
  else s.dispose()
  pending.resolve({ registration: ended, server_now: now }); await ending
  assert.equal(s.end.state.result, null); assert.equal(s.end.state.confirmation, null)
  assert.equal(s.end.state.context, null); s.dispose()
})

test('弹窗打开后切目标/核实失权关闭；未核实目标禁止弹窗', async () => {
  const s = setup(); await s.start(); await s.end.ask()
  s.setStored(null); await s.usage.load(4)
  assert.equal(s.end.state.confirmation, null); assert.equal(await s.end.confirm(), false)
  assert.equal(s.counts().posts, 0); s.dispose()
})

for (const code of ['DATABASE_BUSY', 'CSRF_INVALID', 'VALIDATION_ERROR', 'FORBIDDEN']) test(`${code}确定拒绝不报成功不重放`, async () => {
  const s = setup({ send: async () => { throw new ApiError('本次未保存', code) } })
  await s.start(); await s.end.ask(); await s.end.confirm()
  assert.equal(s.end.state.result, null); assert.equal(s.end.state.uncertain, false); assert.equal(s.counts().posts, 1)
  assert.equal(s.usage.state.registration.id, 7); s.dispose()
})

test('生命周期核实打断POST响应时保持未确认，之后只读原ID核对', async () => {
  const pending = gate(); const s = setup({ send: async (_path, options) => options ? pending.promise : { registration: ended, server_now: now } })
  await s.start(); await s.end.ask(); const task = s.end.confirm(); await settle()
  await s.auth.check(); pending.resolve({ registration: ended, server_now: now }); await task
  assert.equal(s.end.state.uncertain, true); assert.equal(s.end.state.result, null)
  s.setStored(null); await s.end.checkResult()
  assert.equal(s.end.state.result.id, 7); assert.equal(s.counts().posts, 1); s.dispose()
})

test('原ID核对返回其他ID不能当作成功，保留未知状态', async () => {
  const s = setup({ send: async (_path, options) => {
    if (options) throw new ApiError('丢响应', 'NETWORK_UNKNOWN')
    return { registration: { ...ended, id: 8 }, server_now: now }
  } })
  await s.start(); await s.end.ask(); await s.end.confirm(); await s.end.checkResult()
  assert.equal(s.end.state.uncertain, true); assert.equal(s.end.state.result, null); s.dispose()
})

test('核对缺少终态字段时不能误称仍未结束', async () => {
  const malformed = { ...item }; delete malformed.ended_at
  const s = setup({ send: async (_path, options) => {
    if (options) throw new ApiError('丢响应', 'NETWORK_UNKNOWN')
    return { registration: malformed, server_now: now }
  } })
  await s.start(); await s.end.ask(); await s.end.confirm(); await s.end.checkResult()
  assert.equal(s.end.state.uncertain, true); assert.equal(s.end.state.result, null); s.dispose()
})

test('原ID只读核对被新身份核实打断后保留未知且恢复可重试页面', async () => {
  const pending = gate(); let hold = true
  const s = setup({ send: async (_path, options) => {
    if (options) throw new ApiError('丢响应', 'NETWORK_UNKNOWN')
    return hold ? pending.promise : { registration: ended, server_now: now }
  } })
  await s.start(); await s.end.ask(); await s.end.confirm()
  const checking = s.end.checkResult(); await settle()
  await s.auth.check(); pending.resolve({ registration: ended, server_now: now }); await checking
  assert.equal(s.end.state.uncertain, true); assert.equal(s.usage.state.status, 'ready')
  hold = false; assert.equal(await s.end.checkResult(), true)
  assert.equal(s.counts().posts, 1); s.dispose()
})

// R24-01：异常也必须服从操作代次，不能在S→T→S后复活已清除的上下文。
for (const phase of ['POST', 'GET']) {
  for (const navigation of ['return', 'stay', 'dispose', 'account-return']) {
    for (const nextRow of ['new', 'empty', 'original']) {
      test(`R24-01 ${phase}晚失败/${navigation}/${nextRow}不污染且可继续办理`, async () => {
        const pending = gate(); let hold = true
        const s = setup({ send: async (_path, options) => {
          if (options) {
            if (phase === 'POST' && hold) return pending.promise
            if (phase === 'GET' && hold) throw new ApiError('首次丢响应', 'NETWORK_UNKNOWN')
            return { registration: ended, server_now: now }
          }
          return hold ? pending.promise : { registration: ended, server_now: now }
        } })
        await s.start(); await s.end.ask()
        let operation = s.end.confirm()
        if (phase === 'GET') { await operation; operation = s.end.checkResult() }
        await settle(); assert.equal(s.end.state.busy, true)
        const next = nextRow === 'new' ? { ...item, id: 8 } : nextRow === 'original' ? item : null
        s.setStored(next)
        if (navigation === 'dispose') s.dispose()
        else if (navigation === 'account-return') {
          s.auth.state.account = { account_id: 2 }; await s.auth.check(); await s.usage.load(3)
        } else {
          s.setStored(null)
          await s.usage.load(4)
          if (navigation === 'return') { s.setStored(next); await s.usage.load(3) }
        }
        assert.equal(s.end.state.context, null)
        pending.reject(new ApiError('晚到网络失败', 'NETWORK_UNKNOWN')); await operation; hold = false
        assert.equal(s.end.state.uncertain, false)
        assert.equal(s.end.state.result, null); assert.equal(s.end.state.feedback, '')
        assert.equal(s.end.state.busy, false); assert.equal(s.counts().posts, 1)
        assert.equal(s.end.state.context, null)
        if (navigation !== 'dispose') {
          if (navigation === 'stay') { s.setStored(next); await s.usage.load(3) }
          await s.usage.load()
          assert.equal(s.end.state.uncertain, false)
          if (nextRow === 'empty') assert.equal(s.usage.canCreate.value, true)
          else {
            assert.equal(s.usage.state.registration.id, nextRow === 'new' ? 8 : 7)
            assert.equal(Boolean(s.end.canEnd.value), true)
            await s.end.ask()
            assert.equal(s.end.state.confirmation.id, nextRow === 'new' ? 8 : 7)
            s.end.cancel(); assert.equal(s.counts().posts, 1)
          }
        }
        s.dispose()
      })
    }
  }
}

for (const phase of ['POST', 'GET']) test(`R24-01 ${phase}当前上下文晚失败仍有原ID核对且不重放`, async () => {
  const pending = gate(); let hold = true
  const s = setup({ send: async (path, options) => {
    if (options) {
      if (phase === 'POST' && hold) return pending.promise
      throw new ApiError('首次丢响应', 'NETWORK_UNKNOWN')
    }
    assert.equal(path, '/api/registrations/7')
    return hold ? pending.promise : { registration: ended, server_now: now }
  } })
  await s.start(); await s.end.ask(); let operation = s.end.confirm()
  if (phase === 'GET') { await operation; operation = s.end.checkResult() }
  await settle(); pending.reject(new ApiError('当前请求失败', 'NETWORK_UNKNOWN')); await operation
  assert.equal(s.end.state.uncertain, true); assert.equal(s.end.state.context.id, 7)
  s.setStored({ ...item, id: 8 }); hold = false
  assert.equal(await s.end.checkResult(), true)
  assert.equal(s.end.state.result.id, 7); assert.equal(s.usage.state.registration.id, 8)
  assert.equal(s.counts().posts, 1); s.dispose()
})

import test from 'node:test'
import assert from 'node:assert/strict'
import { createPasswordReset, passwordResetPath } from '../src/password-reset.js'
import { ApiError } from '../src/api.js'

// 明确虚构的内存能力和时间；不会发信或访问真实数据库。
const flow = { flow_id: 1, flow_token: 'f'.repeat(43), generation: 1, submission_version: 1,
  email: 'fictional19@example.org', send_state: 'accepted', server_now: '2026-11-24T00:00:00Z',
  expires_at: '2026-11-24T00:10:00Z', resend_at: '2026-11-24T00:01:00Z' }
const capability = { reset_grant: 'g'.repeat(43), email: flow.email,
  server_now: '2026-11-24T00:00:01Z', expires_at: flow.expires_at }
const failure = code => new ApiError('明确虚构拒绝', code)
function harness(handler) {
  const calls = [], time = { now: 0 }
  const model = createPasswordReset(async (path, options) => {
    calls.push({ path, ...options })
    if (handler) return handler(path.slice(passwordResetPath.length), options.body)
    return path.endsWith('/start') ? { ...flow } : path.endsWith('/verify') ? { ...capability } : null
  }, () => time.now)
  model.state.email = flow.email
  return { ...model, calls, time }
}
async function verified(model) {
  assert.equal(await model.begin(), true)
  model.state.code = '001234'
  assert.equal(await model.verify(), true)
}

test('公共两步流程保留前导零，密码原值提交，成功不自动登录且清能力', async () => {
  const m = harness(); await verified(m)
  assert.equal(m.state.phase, 'password'); assert.equal(m.state.code, '')
  assert.equal(m.calls[1].body.code, '001234')
  m.state.password = '  中文虚构密码Ab  '
  assert.equal(await m.complete(), true)
  assert.equal(m.calls[2].body.password, '  中文虚构密码Ab  ')
  assert.deepEqual(m.calls.map(c => c.path), ['start', 'verify', 'complete'].map(p => passwordResetPath + p))
  assert.equal(m.state.phase, 'success'); assert.equal(m.state.grant, null); assert.equal(m.state.flow, null)
  assert.equal(m.state.password, ''); assert.match(m.state.notice, /全部旧登录/)
})

test('邮箱与码就近错误，无多余请求', async () => {
  const m = harness(); m.state.email = 'bad'
  assert.equal(await m.begin(), false); assert.ok(m.state.fields.email); assert.equal(m.calls.length, 0)
  m.state.email = flow.email; await m.begin()
  for (const value of ['１２３４５６', '12345', '1234567', ' 123456']) {
    m.state.code = value; assert.equal(await m.verify(), false); assert.ok(m.state.fields.code)
  }
  assert.equal(m.calls.length, 1)
})

test('验证码已用/错误只作相应反馈，不将验证等同改密', async () => {
  const m = harness(kind => { if (kind === 'verify') throw failure('CODE_INCORRECT'); return { ...flow } })
  await m.begin(); m.state.code = '001234'; assert.equal(await m.verify(), false)
  assert.equal(m.state.phase, 'code'); assert.equal(m.state.grant, null); assert.equal(m.state.code, '')
  assert.equal(m.state.uncertainty, '')
})

test('相同密码服务端拒绝保留限时grant，纠正后手动提交', async () => {
  let attempt = 0
  const m = harness(kind => {
    if (kind === 'complete' && attempt++ === 0) throw new ApiError('不能相同', 'PASSWORD_UNCHANGED', null, { password: '不同于当前密码' })
    return kind === 'start' ? { ...flow } : kind === 'verify' ? { ...capability } : null
  })
  await verified(m); m.state.password = '虚构当前密码abcd'
  assert.equal(await m.complete(), false); assert.equal(m.state.phase, 'password'); assert.ok(m.state.grant)
  assert.equal(m.state.password, ''); assert.ok(m.state.fields.password)
  m.state.password = '虚构不同密码abcd'; assert.equal(await m.complete(), true)
})

test('密码按Unicode码点及批准策略，不trim或强制组合', async () => {
  for (const value of ['a'.repeat(7), '😀'.repeat(129), '１２３４５６７８', '١٢٣٤٥٦٧٨', ' '.repeat(8)]) {
    const m = harness(); await verified(m); m.state.password = value
    assert.equal(await m.complete(), false); assert.equal(m.calls.length, 2); assert.equal(m.state.password, '')
  }
  for (const value of ['😀'.repeat(8), '😀'.repeat(128), 'abcdefgh', 'ABCDEFGH', '中文密码测试十九', '  abcdef  ', '²'.repeat(8)]) {
    const m = harness(); await verified(m); m.state.password = value
    assert.equal(await m.complete(), true); assert.equal(m.calls.at(-1).body.password, value)
  }
})

test('原截止剩余时间不延长，到期不再提交或偷偷续期', async () => {
  const m = harness(); await m.begin(); assert.equal(m.remaining(), 600)
  m.time.now = 599000; m.tick(); m.state.code = '001234'
  // 模拟在最后一秒验证；服务器仍只给原挑战截止。
  const late = { ...capability, server_now: '2026-11-24T00:09:59Z' }
  const v = createPasswordReset(async path => path.endsWith('/start') ? flow : late, () => m.time.now)
  v.state.email = flow.email; m.time.now = 0; await v.begin()
  m.time.now = 599000; v.tick(); v.state.code = '001234'; await v.verify()
  assert.equal(v.remaining(), 1)
  m.time.now = 600000; v.tick(); v.state.password = '虚构新的密码abcd'
  assert.equal(await v.complete(), false)
})

test('60秒冷却按目标且合法重发清除旧grant', async () => {
  const m = harness(); await verified(m)
  assert.equal(await m.begin(), false); assert.equal(m.calls.length, 2)
  m.time.now = 60000; m.tick(); assert.equal(await m.begin(), true)
  assert.equal(m.state.grant, null); assert.equal(m.state.phase, 'code')
  m.restart(); m.state.email = 'other-target19@example.org'; assert.equal(m.cooldown(), 0)
})

for (const state of ['accepted', 'failed', 'unknown']) test(`邮件${state}准确反馈，失败不可验证`, async () => {
  const m = harness(() => ({ ...flow, send_state: state })); await m.begin()
  assert.match(m.state.notice, state === 'failed' ? /明确失败/ : state === 'unknown' ? /发送结果未确认/ : /提交发送/)
  if (state === 'failed') { m.state.code = '001234'; assert.equal(await m.verify(), false); assert.equal(m.calls.length, 1) }
})

for (const kind of ['start', 'verify', 'complete']) test(`${kind}丢响应如实未知，清秘密且不自动重放`, async () => {
  const m = harness(action => {
    if (action === kind) throw failure('NETWORK_UNKNOWN')
    return action === 'start' ? { ...flow } : { ...capability }
  })
  if (kind === 'start') await m.begin()
  else {
    await m.begin(); m.state.code = '001234'; await m.verify()
    if (kind === 'complete') { m.state.password = '虚构新密码abcd'; await m.complete() }
  }
  assert.equal(m.calls.length, { start: 1, verify: 2, complete: 3 }[kind])
  assert.equal(m.state.uncertainty, kind); assert.equal(m.state.code, ''); assert.equal(m.state.password, '')
  assert.equal(m.state.grant, null); assert.equal(m.state.flow, null)
  assert.equal(await m.verify(), false); assert.equal(await m.complete(), false)
  if (kind === 'verify') assert.match(m.state.notice, /验证码可能已消费/)
  if (kind === 'complete') assert.match(m.state.notice, /前往登录页/)
  m.restart(); assert.equal(m.state.phase, 'email')
})

test('提交处理中防重复', async () => {
  let release
  const m = harness(() => new Promise(resolve => { release = resolve }))
  const first = m.begin(); assert.equal(m.state.busy, true)
  assert.equal(await m.begin(), false); assert.equal(m.calls.length, 1)
  release(flow); await first; assert.equal(m.state.busy, false)
})

test('离开页面后晚验证响应不回填能力', async () => {
  let release
  const m = harness(kind => kind === 'start' ? flow : new Promise(resolve => { release = resolve }))
  await m.begin(); m.state.code = '001234'; const pending = m.verify()
  m.dispose(); release(capability); assert.equal(await pending, false)
  assert.equal(m.state.grant, null); assert.equal(m.state.flow, null); assert.equal(m.state.email, '')
})

test('已失效grant不允许继续；CSRF/BUSY确定拒绝保留原限时能力', async () => {
  for (const code of ['RESET_UNAVAILABLE', 'CSRF_INVALID', 'DATABASE_BUSY']) {
    const m = harness(kind => {
      if (kind === 'complete') throw failure(code)
      return kind === 'start' ? flow : capability
    })
    await verified(m); m.state.password = '虚构新密码abcd'; await m.complete()
    assert.equal(m.state.phase, code === 'RESET_UNAVAILABLE' ? 'uncertain' : 'password')
    assert.equal(Boolean(m.state.grant), code !== 'RESET_UNAVAILABLE')
  }
})

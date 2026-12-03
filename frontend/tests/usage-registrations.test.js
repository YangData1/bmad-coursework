import { test } from 'node:test'
import assert from 'node:assert/strict'
import { reactive } from 'vue'
import { ApiError } from '../src/api.js'
import { createAuth } from '../src/auth.js'
import { createUsageRegistration, beijingInput, unknownResult } from '../src/usage-registrations.js'

const now = '2026-12-01T01:00:00.000Z'
const item = { id: 5, account_id: 1, server_id: 3, estimate_kind: 'at', expected_end_at: '2026-12-01T01:00:01.000Z',
  created_at: now, updated_at: now, version: 1, ended_at: null }
const detail = (id = 3, registration = null) => ({ server: { id, enabled: true, name: '虚构完整名', description: '' }, registration,
  plans: registration ? [{ ...registration, platform_account: '虚构平台账号', research_group: '虚构组', email: 'usage@example.org', member_disabled: false }] : [], server_now: now })
const gate = () => { let resolve, reject; const promise = new Promise((a, b) => { resolve = a; reject = b }); return { promise, resolve, reject } }
const settle = () => new Promise(resolve => setImmediate(resolve))
function setup(send, clock = () => 0) {
  const auth = { state: reactive({ status: 'authenticated', account: { account_id: 1 }, permissions: { shared: true } }), async check() { return true } }
  const model = createUsageRegistration(auth, send, clock)
  return { model, auth }
}

test('2.7已核实原登记终态后，旧创建/共享响应不恢复未结束；他台仍可办理', async () => {
  const pending = gate(); let writes = 0
  const { model } = setup(async (_path, options) => options ? (writes++, pending.promise) : detail())
  await model.load(3); model.state.kind = 'unknown'
  const saving = model.save(); await settle()
  model.observeRegistration({ ...item, version: 2, ended_at: now, end_kind: 'server_disabled' })
  pending.resolve({ registration: item, server_now: now }); await saving
  assert.equal(writes, 1); assert.equal(model.state.registration, null)
  assert.equal(model.state.plans.length, 0)
  model.dispose()
})

test('2.7已核实停用服务器版本后，旧读取不能恢复enabled或共享未结束表', async () => {
  let response = { ...detail(), server: { ...detail().server, enabled: false, version: 2 } }
  const { model } = setup(async () => response)
  await model.load(3)
  response = { ...detail(3, item), server: { ...detail().server, enabled: true, version: 1 } }
  await model.load(3)
  assert.equal(model.state.server.enabled, false); assert.equal(model.state.registration, null)
  assert.deepEqual(model.state.plans, []); assert.equal(model.canCreate.value, false)
  model.dispose()
})

test('北京时间显式+08:00，不接受无效日期或隐式正规化', () => {
  assert.equal(beijingInput('2090-01-02T03:04'), '2090-01-02T03:04+08:00')
  for (const value of ['', '2090-02-30T01:00', '2090-01-01', '2026-13-01T01:00']) assert.equal(beijingInput(value), null)
})

test('加载不假报空、读取失败禁止创建、重试和不存在目标', async () => {
  const pending = gate(); let response = () => pending.promise
  const { model } = setup(() => response())
  const load = model.load(3); await settle()
  assert.equal(model.state.status, 'loading'); assert.equal(model.canCreate.value, false)
  pending.resolve(detail()); await load
  assert.equal(model.state.registration, null); assert.equal(model.canCreate.value, true)
  response = async () => { throw new ApiError('故障', 'DATABASE_UNAVAILABLE') }; await model.load()
  assert.equal(model.state.status, 'error'); assert.equal(model.canCreate.value, false)
  response = async () => { throw new ApiError('未找到', 'SERVER_NOT_FOUND') }; await model.load()
  assert.equal(model.state.status, 'missing'); assert.equal(model.state.server, null)
  response = async () => detail(); await model.load()
  assert.equal(model.canCreate.value, true); model.dispose()
})

for (const kind of ['at', 'unknown']) test(`创建${kind}直接保存、本人目标和回显，防重复`, async () => {
  let posts = 0, body, stored = null
  const pending = gate()
  const saved = { ...item, estimate_kind: kind, expected_end_at: kind === 'at' ? item.expected_end_at : null }
  const { model } = setup(async (_path, options) => {
    if (options) { ++posts; body = options.body; return pending.promise.then(result => { stored = result.registration; return result }) }
    return detail(3, stored)
  })
  await model.load(3); model.state.kind = kind; model.state.date = '2090-01-02T03:04'
  const saving = model.save(); await settle()
  assert.equal(await model.save(), false); assert.equal(posts, 1)
  pending.resolve({ registration: saved, server_now: now }); assert.equal(await saving, true)
  assert.deepEqual(body, { estimate_kind: kind, expected_end_at: kind === 'at' ? '2090-01-02T03:04+08:00' : null })
  assert.equal(model.state.registration.id, 5); assert.equal(model.canCreate.value, false); model.dispose()
})

test('到时以服务端时刻+单调时间派生；unknown不随时间过期', async () => {
  let tick = 10
  const { model } = setup(async () => detail(3, item), () => tick)
  await model.load(3); const original = JSON.stringify(model.state.registration)
  assert.equal(model.overdue.value, false)
  tick = 1009; model.pulse(); assert.equal(model.overdue.value, false)
  tick = 1010; model.pulse(); assert.equal(model.overdue.value, true)
  assert.equal(JSON.stringify(model.state.registration), original)
  model.state.registration = { ...item, estimate_kind: 'unknown', expected_end_at: null }
  tick = 100000; model.pulse(); assert.equal(model.overdue.value, false); model.dispose()
})

for (const code of ['NETWORK_UNKNOWN', 'INVALID_RESPONSE', 'REGISTRATION_EXISTS']) test(`${code}先GET核对原记录，不重放POST`, async () => {
  let posts = 0, reads = 0
  const { model } = setup(async (_path, options) => {
    if (options) { ++posts; throw new ApiError('未知或已有', code) }
    return detail(3, ++reads >= 3 ? item : null)
  })
  await model.load(3); model.state.kind = 'unknown'; await model.save()
  assert.equal(posts, 1); assert.equal(model.state.registration.id, item.id)
  assert.equal(model.state.registration.estimate_kind, 'at'); assert.match(model.state.feedback, /已核对/)
  assert.equal(model.state.outcome, 'saved'); model.dispose()
})

test('结果不明而核对失败继续保留未知，禁止重试直到明确读取', async () => {
  let posts = 0, reads = 0, broken = true
  const { model } = setup(async (_path, options) => {
    if (options) { posts++; throw new ApiError('未知', 'NETWORK_UNKNOWN') }
    if (++reads >= 3 && broken) throw new ApiError('读失败', 'DATABASE_UNAVAILABLE')
    return detail()
  })
  await model.load(3); model.state.kind = 'unknown'; await model.save()
  assert.equal(model.state.outcome, 'unknown'); assert.equal(model.state.feedback, unknownResult)
  assert.equal(model.canCreate.value, false); assert.equal(await model.save(), false); assert.equal(posts, 1)
  broken = false; await model.load()
  assert.equal(model.state.outcome, 'checked'); assert.equal(model.canCreate.value, true); model.dispose()
})

for (const code of ['VALIDATION_ERROR', 'DATABASE_BUSY', 'CSRF_INVALID']) test(`${code}关联错误并保留普通输入`, async () => {
  const { model } = setup(async (_path, options) => {
    if (options) throw new ApiError('本次未保存', code, null, { expected_end_at: '请填写未来' })
    return detail()
  })
  await model.load(3); model.state.date = '2090-01-01T01:00'; await model.save()
  assert.equal(model.state.outcome, 'error'); assert.equal(model.state.date, '2090-01-01T01:00')
  assert.ok(model.state.fields.expected_end_at); model.dispose()
})

test('提交前重新读取发现已有或停用均不POST', async () => {
  for (const existing of [true, false]) {
    let reads = 0, posts = 0
    const { model } = setup(async (_path, options) => {
      if (options) { posts++; return {} }
      const result = detail(3, ++reads > 1 && existing ? item : null)
      if (reads > 1 && !existing) result.server.enabled = false
      return result
    })
    await model.load(3); model.state.kind = 'unknown'; await model.save()
    assert.equal(posts, 0); assert.equal(model.canCreate.value, false); model.dispose()
  }
})

test('切换服务器时旧读取/保存不能回填，新目标输入清理', async () => {
  for (const saving of [false, true]) {
    const pending = gate(); let reads = 0
    const { model } = setup(async (path, options) => {
      if (options || (!saving && ++reads === 1)) return pending.promise
      return detail(Number(path.split('/').at(-1)))
    })
    let old
    if (saving) { await model.load(3); model.state.kind = 'unknown'; old = model.save() }
    else old = model.load(3)
    await settle(); await model.load(4)
    pending.resolve(saving ? { registration: item, server_now: now } : detail(3, item))
    await old; await settle()
    assert.equal(model.state.target, 4); assert.equal(model.state.registration, null)
    assert.equal(model.state.server.id, 4); assert.equal(model.state.date, ''); model.dispose()
  }
})

for (const change of ['anonymous', 'revoked', 'account', 'error', 'dispose']) test(`身份${change}清内容并丢弃晚响应`, async () => {
  const pending = gate(); const { model, auth } = setup(() => pending.promise)
  const load = model.load(3); await settle()
  if (change === 'revoked') auth.state.permissions.shared = false
  else if (change === 'account') auth.state.account = { account_id: 9 }
  else if (change === 'dispose') model.dispose()
  else auth.state.status = change
  pending.resolve(detail(3, item)); await load
  assert.equal(model.state.server, null); assert.equal(model.state.registration, null); model.dispose()
})

test('真实createAuth暂时清账号不丢同人草稿，换人清理，身份核实失败不误报撤销', async () => {
  let account = 1, fail = false
  const auth = createAuth(async () => {
    if (fail) throw new ApiError('不可用', 'DATABASE_UNAVAILABLE')
    return { account: { account_id: account }, permissions: { shared: true } }
  }, () => {})
  await auth.check()
  const model = createUsageRegistration(auth, async () => detail())
  await model.load(3); model.state.date = '2090-01-02T03:04'; await model.load()
  assert.equal(model.state.date, '2090-01-02T03:04')
  account = 2; await auth.check(); assert.equal(model.state.date, '')
  fail = true; await model.load(); assert.equal(auth.state.status, 'error'); assert.equal(model.state.registration, null)
  assert.equal(auth.state.identityNotice, ''); model.dispose()
})

test('目标在身份核实等待期间切换，旧核实完成后读新目标', async () => {
  const pending = gate(); const { auth, model } = setup(async path => detail(Number(path.split('/').at(-1))))
  let checks = 0
  auth.check = async () => ++checks === 1 ? pending.promise : true
  const first = model.load(3); await settle(); await model.load(4)
  pending.resolve(true); await first
  assert.equal(model.state.target, 4); assert.equal(model.state.server.id, 4); model.dispose()
})

test('保存等待期间换账号不回填旧结果，并重新读取当前账号', async () => {
  const pending = gate(); let posts = 0
  const { auth, model } = setup(async (_path, options) => {
    if (options) { posts++; return pending.promise }
    return detail()
  })
  await model.load(3); model.state.kind = 'unknown'
  const saving = model.save(); await settle()
  auth.state.account = { account_id: 2 }
  pending.resolve({ registration: item, server_now: now }); await saving
  assert.equal(posts, 1); assert.equal(model.state.status, 'ready'); assert.equal(model.state.registration, null)
  assert.equal(model.state.feedback, ''); model.dispose()
})

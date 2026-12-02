import { test } from 'node:test'
import assert from 'node:assert/strict'
import { watch } from 'vue'
import { createAuth } from '../src/auth.js'
import { createUsageRegistration } from '../src/usage-registrations.js'
import { ApiError } from '../src/api.js'

const now = '2026-12-02T01:00:00.000Z'
const plan = (account = 2, target = 3) => ({ id: account + 10, account_id: account, server_id: target,
  estimate_kind: 'at', expected_end_at: '2026-12-02T01:00:01.000Z', updated_at: now,
  change_note: '虚构说明 <script>', platform_account: '虚构平台' + account, research_group: '虚构组' + account,
  email: `shared-${account}@example.org`, member_disabled: false })
const result = (target = 3, plans = [plan(2, target)], account = 1) => ({ server: { id: target, enabled: true, name: '虚构目标' + target },
  registration: plans.find(p => p.account_id === account) || null, plans, server_now: now })
const gate = () => { let resolve, reject; const promise = new Promise((a, b) => { resolve = a; reject = b }); return { promise, resolve, reject } }
const settle = () => new Promise(resolve => setImmediate(resolve))

async function setup(send, clock = () => 0) {
  let context = { account: { account_id: 1 }, permissions: { shared: true } }
  const auth = createAuth(() => typeof context === 'function' ? context() : context, () => {})
  await auth.check()
  const model = createUsageRegistration(auth, send, clock)
  const stop = watch(() => [auth.state.status, auth.state.account?.account_id, auth.state.permissions?.shared], () => {
    if (!model.state.verifying && !model.state.saving && auth.state.status === 'authenticated' && auth.state.permissions?.shared) void model.load(model.state.target)
  }, { flush: 'sync' })
  return { auth, model, setContext(value) { context = value }, close() { stop(); model.dispose() } }
}

test('第三人无本人登记仍读取完整多人共享，空结果须明确成功', async () => {
  let data = result(3, [plan(2), { ...plan(3), estimate_kind: 'unknown', expected_end_at: null, member_disabled: true }])
  const f = await setup(async () => structuredClone(data))
  try {
    await f.model.load(3)
    assert.equal(f.model.state.registration, null); assert.equal(f.model.state.plans.length, 2)
    assert.equal(f.model.canCreate.value, true)
    data = result(3, []); await f.model.load()
    assert.deepEqual(f.model.state.plans, []); assert.equal(f.model.state.status, 'ready')
  } finally { f.close() }
})

test('所有共享行按服务端+单调时间到点提示，unknown不变；不依赖本机时区', async () => {
  let tick = 10
  const data = result(3, [plan(2), { ...plan(3), estimate_kind: 'unknown', expected_end_at: null }])
  const f = await setup(async () => structuredClone(data), () => tick)
  try {
    await f.model.load(3); const before = JSON.stringify(f.model.state.plans)
    tick = 1009; f.model.pulse(); assert.equal(f.model.isOverdue(f.model.state.plans[0]), false)
    tick = 1010; f.model.pulse(); assert.equal(f.model.isOverdue(f.model.state.plans[0]), true)
    tick = 1000000; f.model.pulse(); assert.equal(f.model.isOverdue(f.model.state.plans[1]), false)
    assert.equal(JSON.stringify(f.model.state.plans), before)
  } finally { f.close() }
})

for (const broken of ['missing', 'wrong-target', 'missing-contact', 'duplicate', 'wrong-own']) test(`不完整响应${broken}报错不伪装为空，重试恢复`, async () => {
  let data = result()
  if (broken === 'missing') delete data.plans
  if (broken === 'wrong-target') data.plans[0].server_id = 4
  if (broken === 'missing-contact') data.plans[0].email = null
  if (broken === 'duplicate') data.plans.push(data.plans[0])
  if (broken === 'wrong-own') data.registration = plan(1)
  const f = await setup(async () => structuredClone(data))
  try {
    await f.model.load(3)
    assert.equal(f.model.state.status, 'error'); assert.equal(f.model.state.plans, null); assert.equal(f.model.canCreate.value, false)
    data = result(); await f.model.load(); assert.equal(f.model.state.status, 'ready')
  } finally { f.close() }
})

test('旧S晚响应不填T，共享表与本人区一起换目标', async () => {
  const old = gate()
  const f = await setup(path => path.endsWith('/3') ? old.promise : Promise.resolve(result(4)))
  try {
    const pending = f.model.load(3); await settle(); await f.model.load(4)
    old.resolve(result()); await pending
    assert.equal(f.model.state.server.id, 4); assert.equal(f.model.state.plans[0].server_id, 4)
  } finally { f.close() }
})

for (const identity of ['revoked', 'reset', 'network', 'account']) test(`真实身份核实${identity}清共享表并丢弃旧响应`, async () => {
  let hold = false, heldSent = false; const old = gate()
  const f = await setup(async () => {
    if (!hold) return result()
    if (!heldSent) { heldSent = true; return old.promise }
    return result(3, [plan(8)]) // 换账号后的新合法GET，与旧响应用不同标记。
  })
  try {
    await f.model.load(3); hold = true
    const pending = f.model.load(); await settle()
    assert.equal(f.model.state.plans, null)
    if (identity === 'revoked') f.setContext({ account: { account_id: 1 }, permissions: { shared: false }, identity_notice: 'membership_revoked' })
    else if (identity === 'account') f.setContext({ account: { account_id: 7 }, permissions: { shared: true } })
    else f.setContext(() => { throw new ApiError('虚构核实失败', identity === 'reset' ? 'SESSION_RESET' : 'NETWORK_UNKNOWN') })
    await f.auth.check(); old.resolve(result()); await pending; await settle()
    if (identity === 'account') {
      assert.equal(f.auth.state.account.account_id, 7)
      assert.deepEqual(f.model.state.plans.map(p => p.account_id), [8])
    } else {
      assert.equal(f.model.state.plans, null); assert.equal(f.model.state.registration, null); assert.equal(f.model.canCreate.value, false)
    }
    if (identity === 'network') assert.equal(f.auth.state.identityNotice, '')
    if (identity === 'reset') assert.equal(f.auth.state.identityNotice, 'session_reset')
  } finally { f.close() }
})

for (const latestFirst of [true, false]) test(`同人同目标双context交错${latestFirst}不泄露共享且可恢复`, async () => {
  const contexts = []; let pending = false
  const f = await setup(async () => result())
  try {
    await f.model.load(3)
    f.setContext(() => { if (!pending) return { account: { account_id: 1 }, permissions: { shared: true } }; const g = gate(); contexts.push(g); return g.promise })
    pending = true; const load = f.model.load(); await settle(); const focus = f.auth.check(); await settle()
    const valid = { account: { account_id: 1 }, permissions: { shared: true } }
    if (latestFirst) { contexts[1].resolve(valid); await focus; contexts[0].resolve(valid); await load; assert.equal(f.model.state.status, 'error') }
    else { contexts[0].resolve(valid); await load; assert.equal(f.model.state.plans, null); pending = false; contexts[1].resolve(valid); await focus; await settle() }
    pending = false; await f.model.load()
    assert.equal(f.model.state.status, 'ready'); assert.equal(f.model.state.plans[0].account_id, 2)
  } finally { f.close() }
})

test('成功创建后重读共享快照；重读失败不重放POST，重试取得当前联系', async () => {
  let posts = 0, saved = false, fail = true
  const own = plan(1)
  const f = await setup(async (_path, options) => {
    if (options) { posts++; saved = true; return { registration: own, server_now: now } }
    if (saved && fail) throw new ApiError('虚构断网', 'NETWORK_UNKNOWN')
    return result(3, saved ? [own, { ...plan(2), email: 'current@example.org' }] : [plan(2)])
  })
  try {
    await f.model.load(3); f.model.state.kind = 'unknown'; await f.model.save()
    assert.equal(posts, 1); assert.equal(f.model.state.status, 'error'); assert.equal(f.model.state.plans, null)
    assert.equal(f.model.canCreate.value, false)
    fail = false; await f.model.load()
    assert.equal(f.model.state.plans.length, 2); assert.equal(f.model.state.plans[1].email, 'current@example.org')
    assert.equal(f.model.state.registration.id, own.id); assert.equal(posts, 1)
  } finally { f.close() }
})

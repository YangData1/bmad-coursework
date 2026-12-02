import { test } from 'node:test'
import assert from 'node:assert/strict'
import { watch } from 'vue'
import { createAuth } from '../src/auth.js'
import { createUsageRegistration } from '../src/usage-registrations.js'
import { ApiError } from '../src/api.js'

const gate = () => { let resolve, reject; const promise = new Promise((a, b) => { resolve = a; reject = b }); return { promise, resolve, reject } }
const settle = () => new Promise(resolve => setImmediate(resolve))
const context = { account: { account_id: 1 }, permissions: { shared: true } }
const detail = { server: { id: 3, enabled: true, name: '虚构重叠核实' }, registration: null, plans: [], server_now: '2026-12-01T00:00:00Z' }

async function fixture() {
  let pending = false, reads = 0, posts = 0
  const contexts = []
  const auth = createAuth(async () => {
    if (!pending) return context
    const request = gate(); contexts.push(request); return request.promise
  }, () => {})
  await auth.check()
  const model = createUsageRegistration(auth, async (_path, options) => {
    if (options) posts++
    else reads++
    return structuredClone(detail)
  })
  await model.load(3)
  // 实际组件相同的watch与同步调度；生命周期另发auth.check，不能用永远true的假auth。
  const stop = watch(() => [auth.state.status, auth.state.account?.account_id, auth.state.permissions?.shared], () => {
    if (!model.state.verifying && !model.state.saving && auth.state.status === 'authenticated' && auth.state.permissions?.shared) void model.load(3)
  }, { flush: 'sync' })
  return { auth, model, contexts, setPending(value) { pending = value }, reads: () => reads, posts: () => posts,
    dispose() { stop(); model.dispose() } }
}

test('R22-01 同目标核实被focus/pageshow新核实取代后，提供明确重试且不放行创建', async () => {
  const f = await fixture()
  try {
    f.model.state.date = '2090-01-02T03:04'; f.setPending(true)
    const load = f.model.load(3); await settle()
    const latest = f.auth.check(); await settle()
    assert.equal(f.contexts.length, 2)
    f.contexts[1].resolve(context); await latest
    f.contexts[0].resolve(context); await load; await settle()
    assert.equal(f.auth.state.status, 'authenticated'); assert.equal(f.model.state.verifying, false)
    assert.equal(f.model.state.status, 'error'); assert.match(f.model.state.error, /重试/)
    assert.equal(f.model.canCreate.value, false); assert.equal(f.model.state.server, null)
    assert.equal(f.reads(), 1); assert.equal(f.posts(), 0)
    assert.equal(f.model.state.date, '2090-01-02T03:04')
    f.setPending(false); assert.equal(await f.model.load(), true)
    assert.equal(f.model.state.status, 'ready'); assert.equal(f.model.state.server.id, 3)
    assert.equal(f.posts(), 0)
  } finally { f.dispose() }
})

test('R22-01 旧核实先返回而最新核实仍在途时，继续隐藏内容；最新完成可恢复', async () => {
  const f = await fixture()
  try {
    f.setPending(true)
    const first = f.model.load(3); await settle()
    const latest = f.auth.check(); await settle()
    f.contexts[0].resolve(context); await first
    assert.equal(f.auth.state.status, 'checking'); assert.equal(f.model.state.server, null)
    assert.equal(f.model.canCreate.value, false)
    f.setPending(false); f.contexts[1].resolve(context); await latest; await settle()
    assert.equal(f.model.state.status, 'ready'); assert.equal(f.model.state.server.id, 3)
    assert.equal(f.posts(), 0)
  } finally { f.dispose() }
})

for (const latestState of ['network', 'revoked', 'reset', 'different_account']) {
  test(`R22-01 最新核实${latestState}时旧active响应不得恢复旧内容`, async () => {
    const f = await fixture()
    try {
      f.setPending(true)
      const first = f.model.load(3); await settle()
      const latest = f.auth.check(); await settle()
      if (latestState === 'network') f.contexts[1].reject(new ApiError('虚构断网', 'NETWORK_UNKNOWN'))
      else if (latestState === 'reset') f.contexts[1].reject(new ApiError('密码已重置', 'SESSION_RESET'))
      else f.contexts[1].resolve(latestState === 'revoked' ? { ...context, permissions: { shared: false }, identity_notice: 'membership_revoked' } : { ...context, account: { account_id: 2 } })
      await latest
      f.contexts[0].resolve(context); await first; await settle()
      assert.equal(f.model.state.server, null); assert.equal(f.model.state.registration, null)
      assert.equal(f.model.canCreate.value, false); assert.equal(f.reads(), 1); assert.equal(f.posts(), 0)
      if (latestState === 'network') { assert.equal(f.auth.state.status, 'error'); assert.equal(f.auth.state.identityNotice, '') }
      if (latestState === 'reset') { assert.equal(f.auth.state.status, 'anonymous'); assert.equal(f.auth.state.identityNotice, 'session_reset') }
      if (latestState === 'different_account') assert.equal(f.auth.state.account.account_id, 2)
    } finally { f.dispose() }
  })
}

test('R22-01 保存前身份核实被取代时，不发送也不自动重放登记POST', async () => {
  const f = await fixture()
  try {
    f.model.state.kind = 'unknown'; f.setPending(true)
    const saving = f.model.save(); await settle()
    const latest = f.auth.check(); await settle()
    f.contexts[1].resolve(context); await latest
    f.contexts[0].resolve(context); await saving
    assert.equal(f.posts(), 0); assert.equal(f.model.state.status, 'error')
    assert.equal(f.model.canCreate.value, false)
    f.setPending(false); await f.model.load()
    assert.equal(f.posts(), 0); assert.equal(f.model.state.status, 'ready')
  } finally { f.dispose() }
})

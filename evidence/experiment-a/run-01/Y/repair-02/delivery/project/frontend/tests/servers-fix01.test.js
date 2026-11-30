import { test } from 'node:test'
import assert from 'node:assert/strict'
import { createAuth } from '../src/auth.js'
import { createServers } from '../src/servers.js'
import { ApiError } from '../src/api.js'
import { watch } from 'vue'

const identity = { account: { account_id: 1 }, permissions: { shared: true, management: true } }
const server = { id: 1, name: '修复核验 原平台 A  B', description: '', enabled: true, version: 1, updated_at: '2026-11-28T23:53:20.000Z' }

for (const action of ['load', 'save']) test(`Y21-F02/Y21-E02：${action}业务请求前重核真实createAuth`, async () => {
  const events = []
  const auth = createAuth(async () => { events.push('context'); return structuredClone(identity) }, () => {})
  await auth.check()
  const model = createServers(auth, async (_path, options) => {
    events.push(options ? 'POST' : 'GET')
    return options ? { server } : { servers: [server] }
  })
  model.state.name = server.name
  events.length = 0
  await model[action]()
  assert.equal(events[0], 'context', `Y21-F02/Y21-E02：实际请求顺序 ${events.join(' → ')}`)
  assert.ok(events.includes(action === 'save' ? 'POST' : 'GET'))
  model.dispose()
})

const gate = () => { let resolve, reject; const promise = new Promise((a, b) => { resolve = a; reject = b }); return { promise, resolve, reject } }
const settle = () => new Promise(resolve => setImmediate(resolve))
async function actual(options = {}) {
  let respond = async () => structuredClone(identity)
  const events = []
  const auth = createAuth(async () => { events.push('context'); return respond() }, () => {})
  await auth.check()
  let request = async (_path, options) => {
    events.push(options ? 'POST' : 'GET')
    return options ? { server } : { servers: [server] }
  }
  const model = createServers(auth, (...args) => request(...args), options)
  return { auth, model, events, context: fn => { respond = fn }, business: fn => { request = fn } }
}

for (const action of ['load', 'save']) test(`Y21-F02：${action}核实期间清旧清单、禁止业务、同一管理者草稿保留`, async () => {
  const x = await actual(), pending = gate()
  await x.model.load()
  x.model.state.name = server.name; x.model.state.description = '未保存说明'
  x.events.length = 0; x.context(() => pending.promise)
  const p = x.model[action]()
  assert.equal(x.auth.state.status, 'checking'); assert.equal(x.model.state.servers.length, 0)
  assert.equal(x.model.state.verifying, true); assert.deepEqual(x.events, ['context'])
  assert.equal(await x.model.save(), false)
  assert.equal(x.model.state.name, server.name)
  if (action === 'save') x.model.state.description = ''
  x.context(async () => structuredClone(identity)); pending.resolve(structuredClone(identity))
  await p
  assert.ok(x.events.includes(action === 'save' ? 'POST' : 'GET'))
  x.model.dispose()
})

for (const action of ['load', 'save']) for (const outcome of ['network', 'revoked', 'demoted', 'reset', 'other-account']) {
  test(`Y21-F02：${action}前重核${outcome}时不发业务，不伪报撤销`, async () => {
    const x = await actual({ managing: outcome === 'demoted' }); await x.model.load()
    x.model.state.name = server.name; x.model.state.description = '应被清理的草稿'
    x.events.length = 0
    x.context(async () => {
      if (outcome === 'network') throw new ApiError('无法核实', 'DATABASE_UNAVAILABLE')
      if (outcome === 'reset') throw new ApiError('用新密码登录', 'SESSION_RESET')
      const result = structuredClone(identity)
      if (outcome === 'revoked') { result.permissions = { shared: false, management: false }; result.identity_notice = 'membership_revoked' }
      if (outcome === 'demoted') { result.permissions.management = false; result.identity_notice = 'management_demoted' }
      if (outcome === 'other-account') result.account.account_id = 2
      return result
    })
    const success = await x.model[action]()
    assert.equal(success, false)
    assert.deepEqual(x.events, ['context']); assert.equal(x.model.state.servers.length, 0)
    assert.equal(x.model.state.name, ''); assert.equal(x.model.state.saving, false)
    if (outcome === 'network') { assert.equal(x.auth.state.status, 'error'); assert.equal(x.auth.state.identityNotice, '') }
    x.model.dispose()
  })
}

test('Y21-F02：普通成员降级后仍可读成员清单，但不能继续管理页读取', async () => {
  const x = await actual()
  const member = structuredClone(identity); member.permissions.management = false
  x.context(async () => member)
  assert.equal(await x.model.load(), true)
  assert.equal(x.model.state.servers[0].id, server.id)
  const management = createServers(x.auth, async () => { throw Error('不得读取管理内容') }, { managing: true })
  assert.equal(await management.load(), false)
  management.dispose(); x.model.dispose()
})

for (const outcome of ['success', 'failure']) test(`Y21-F02：POST在途核实后晚${outcome}不回填、不重放，主动读取核对`, async () => {
  const x = await actual(), pending = gate(); let posts = 0
  x.business(async (_path, options) => { if (options) { posts++; return pending.promise }; return { servers: [server] } })
  x.model.state.name = server.name
  const p = x.model.save(); await settle()
  assert.equal(posts, 1)
  x.auth.suspend(); await x.auth.check()
  if (outcome === 'success') pending.resolve({ server }); else pending.reject(new ApiError('丢失', 'NETWORK_UNKNOWN'))
  assert.equal(await p, false)
  assert.equal(x.model.state.saveStatus, 'unknown'); assert.equal(x.model.state.servers.length, 0)
  assert.equal(await x.model.load(), true); assert.equal(posts, 1)
  assert.equal(x.model.state.servers[0].id, server.id); assert.equal(x.model.state.name, server.name)
  x.model.dispose()
})

test('Y21-F02：操作前context晚到遇到新的挂起则不发POST', async () => {
  const x = await actual(), pending = gate()
  x.context(() => pending.promise); x.model.state.name = server.name; x.events.length = 0
  const p = x.model.save(); x.auth.suspend(); pending.resolve(structuredClone(identity))
  assert.equal(await p, false); assert.deepEqual(x.events, ['context']); assert.equal(x.model.state.servers.length, 0)
  x.model.dispose()
})

test('Y21-F02：同一管理者确定拒绝保留输入/字段；下一次动作仍先核实', async () => {
  const x = await actual()
  x.business(async () => { x.events.push('POST'); throw new ApiError('重名未保存', 'SERVER_NAME_EXISTS', null, { name: '已存在' }) })
  x.model.state.name = server.name
  assert.equal(await x.model.save(), false); assert.equal(x.model.state.name, server.name)
  assert.equal(x.model.state.fields.name, '已存在')
  x.events.length = 0; await x.model.save(); assert.deepEqual(x.events, ['context', 'POST'])
  x.model.dispose()
})

test('Y21-F02：页面同款同步身份监听不在自身重核后重复加载或无限核实', async () => {
  const x = await actual()
  const stop = watch(() => [x.auth.state.status, x.auth.state.account?.account_id, x.auth.state.permissions?.shared,
    x.auth.state.permissions?.management], () => {
    if (!x.model.state.verifying && !x.model.state.saving && x.auth.state.status === 'authenticated' &&
      x.auth.state.account && x.auth.state.permissions?.shared) void x.model.load()
  }, { flush: 'sync' })
  x.events.length = 0; x.model.state.name = server.name
  assert.equal(await x.model.save(), true); await settle()
  assert.deepEqual(x.events, ['context', 'POST', 'context', 'GET'])
  stop(); x.model.dispose()
})

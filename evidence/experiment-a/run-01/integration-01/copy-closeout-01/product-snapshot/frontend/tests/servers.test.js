import { test } from 'node:test'
import assert from 'node:assert/strict'
import { reactive } from 'vue'
import { createServers, serverName } from '../src/servers.js'
import { ApiError } from '../src/api.js'
import { createAuth } from '../src/auth.js'

const identity = { status: 'authenticated', account: { account_id: 1 }, permissions: { shared: true, management: true } }
const gate = () => { let resolve, reject; const promise = new Promise((a, b) => { resolve = a; reject = b }); return { promise, resolve, reject } }
const settle = () => new Promise(resolve => setImmediate(resolve))
const entry = { id: 3, name: '原平台 A  B', description: '识别\n说明' }
function setup(send) {
  const auth = { state: reactive(structuredClone(identity)), async check() { return true } }
  return { auth, model: createServers(auth, send) }
}

test('名称边界与后端strip一致，保留BOM、内部空白和大小写', () => {
  assert.equal(serverName('\u0085\u001c A  B\u3000'), 'A  B')
  assert.equal(serverName('\ufeffA\ufeff'), '\ufeffA\ufeff')
  assert.notEqual(serverName('A'), serverName('a'))
})

test('加载、空清单、读取失败和重试区分；失败不保留旧内容', async () => {
  const pending = gate(); let response = () => pending.promise
  const { model } = setup(() => response())
  const p = model.load()
  assert.equal(model.state.verifying, true)
  await settle()
  assert.equal(model.state.listStatus, 'loading')
  pending.resolve({ servers: [] }); assert.equal(await p, true)
  assert.equal(model.state.listStatus, 'empty')
  response = async () => ({ servers: [entry] }); await model.load()
  assert.deepEqual([...model.state.servers], [entry])
  response = async () => { throw new ApiError('读取失败', 'DATABASE_UNAVAILABLE') }; await model.load()
  assert.equal(model.state.listStatus, 'error'); assert.equal(model.state.servers.length, 0)
  assert.match(model.state.listError, /尚不能判断/)
  response = async () => ({ servers: [] }); await model.load()
  assert.equal(model.state.listStatus, 'empty'); model.dispose()
})

test('空白名称就近报错，保存去掉首尾空白，刷新后显示同一ID', async () => {
  const calls = []
  const { model } = setup(async (path, options) => {
    calls.push([path, options])
    return options ? { server: entry } : { servers: [entry] }
  })
  model.state.name = ' \u3000\u0085'; assert.equal(await model.save(), false)
  assert.ok(model.state.fields.name); assert.equal(calls.length, 0)
  model.state.name = ' \u0085原平台 A  B\u3000'; model.state.description = entry.description
  assert.equal(await model.save(), true)
  assert.deepEqual(calls[0], ['/api/management/servers', { method: 'POST', body: { name: entry.name, description: entry.description } }])
  assert.equal(model.state.saveStatus, 'saved'); assert.match(model.state.saveMessage, /已保存/)
  assert.equal(model.state.name, ''); assert.equal(model.state.servers[0].id, entry.id); model.dispose()
})

test('保存中防重复点击；确认保存但随后读取失败仍报告保存成功', async () => {
  const pending = gate(); let posts = 0
  const { model } = setup(async (_path, options) => {
    if (options) { posts++; return pending.promise }
    throw new ApiError('读取失败', 'DATABASE_UNAVAILABLE')
  })
  model.state.name = entry.name; model.state.description = entry.description
  const p = model.save(); assert.equal(model.state.saving, true); assert.equal(model.state.verifying, true)
  await settle(); assert.equal(model.state.saveStatus, 'saving')
  assert.equal(await model.save(), false); assert.equal(posts, 1)
  pending.resolve({ server: entry }); await p
  assert.equal(model.state.saveStatus, 'saved'); assert.equal(model.state.listStatus, 'error')
  assert.equal(model.state.saving, false); model.dispose()
})

for (const code of ['SERVER_NAME_EXISTS', 'VALIDATION_ERROR', 'CSRF_INVALID', 'DATABASE_BUSY', 'NETWORK_UNKNOWN', 'INVALID_RESPONSE']) {
  test(`保存${code}保留输入、明确结果、不自动重放`, async () => {
    let posts = 0
    const { model } = setup(async () => { posts++; throw new ApiError('本次未新增', code, null, { name: '请核对完整名称' }) })
    model.state.name = entry.name
    assert.equal(await model.save(), false); assert.equal(posts, 1)
    assert.equal(model.state.name, entry.name); assert.equal(model.state.saving, false)
    assert.equal(model.state.saveStatus, ['NETWORK_UNKNOWN', 'INVALID_RESPONSE'].includes(code) ? 'unknown' : 'error')
    if (model.state.saveStatus === 'unknown') assert.match(model.state.saveMessage, /刷新清单核对/)
    else assert.ok(model.state.fields.name)
    model.dispose()
  })
}

for (const scope of ['member', 'revoked', 'anonymous', 'checking']) {
  test(`${scope}不能从表单发出新增请求`, async () => {
    let calls = 0; const { auth, model } = setup(async () => { calls++; return {} })
    if (scope === 'member') auth.state.permissions.management = false
    else if (scope === 'revoked') auth.state.permissions.shared = false
    else auth.state.status = scope
    model.state.name = 'X'; assert.equal(await model.save(), false); assert.equal(calls, 0)
    if (scope !== 'member') { assert.equal(await model.load(), false); assert.equal(calls, 0) }
    model.dispose()
  })
}

for (const change of ['checking', 'error', 'anonymous', 'account', 'revoked', 'dispose']) {
  test(`身份${change}同步清清单，并丢弃读取和保存的晚到响应`, async () => {
    const pending = gate(); const { auth, model } = setup(() => pending.promise)
    model.state.name = entry.name; model.state.description = entry.description
    const read = model.load(); await settle()
    const save = model.save(); await settle()
    if (change === 'account') auth.state.account = { account_id: 2 }
    else if (change === 'revoked') auth.state.permissions.shared = false
    else if (change === 'dispose') model.dispose()
    else auth.state.status = change
    assert.equal(model.state.servers.length, 0)
    pending.resolve({ servers: [entry], server: entry }); await read; await save
    assert.equal(model.state.servers.length, 0); assert.notEqual(model.state.saveStatus, 'saved'); model.dispose()
  })
}

test('较早读取成功或失败均不能覆盖后发读取', async () => {
  for (const failure of [false, true]) {
    const pending = gate(); let count = 0
    const { model } = setup(() => ++count === 1 ? pending.promise : Promise.resolve({ servers: [entry] }))
    const first = model.load(); await settle(); await model.load()
    if (failure) pending.reject(new Error('旧失败')); else pending.resolve({ servers: [] })
    await first; assert.equal(model.state.listStatus, 'ready'); assert.equal(model.state.servers[0].id, entry.id); model.dispose()
  }
})

for (const code of ['LOGIN_REQUIRED', 'SESSION_RESET', 'FORBIDDEN', 'HEAD_INVALID']) {
  test(`接口${code}重新核实身份`, async () => {
    const { auth, model } = setup(async () => { throw new ApiError('拒绝', code) })
    let checks = 0; auth.check = async () => { checks++; auth.state.status = 'anonymous'; return false }
    await model.load(); assert.equal(checks, 1); assert.equal(model.state.servers.length, 0); model.dispose()
  })
}

test('真实身份重核临时空账号不清同一管理者草稿，换账号及核实失败清草稿', async () => {
  let account = 1, broken = false
  const auth = createAuth(async () => {
    if (broken) throw new ApiError('故障', 'DATABASE_UNAVAILABLE')
    return { account: { account_id: account }, permissions: { shared: true, management: true } }
  }, () => {})
  await auth.check()
  const model = createServers(auth, async () => ({ servers: [] }))
  model.state.name = '未保存名称'; model.state.description = '未保存说明'
  await auth.check()
  assert.equal(model.state.name, '未保存名称'); assert.equal(model.state.description, '未保存说明')
  account = 2; await auth.check(); assert.equal(model.state.name, '')
  model.state.name = '另一名管理者草稿'; broken = true; await auth.check()
  assert.equal(model.state.name, ''); assert.equal(model.state.servers.length, 0); model.dispose()
})

import { test } from 'node:test'
import assert from 'node:assert/strict'
import { reactive } from 'vue'
import { ApiError } from '../src/api.js'
import { createAuth } from '../src/auth.js'
import { createServerDisabling } from '../src/server-disabling.js'

const row = (id = 1, enabled = true, version = 1) => ({ id, enabled, version, name: '完整虚构名称' + id,
  description: '不控制真实资源', updated_at: '2026-12-03T00:00:00.000Z' })
const result = (id = 1, enabled = true, version = 1) => ({ server: row(id, enabled, version), open_count: enabled ? 3 : 0 })
const gate = () => { let resolve, reject; const promise = new Promise((a, b) => { resolve = a; reject = b }); return { promise, resolve, reject } }
const tick = () => new Promise(resolve => setImmediate(resolve))
function setup(send) {
  const auth = { state: reactive({ status: 'authenticated', account: { account_id: 1 }, permissions: { management: true } }), async check() { return true } }
  return { auth, model: createServerDisabling(auth, send) }
}
test('目标核实/取消零写入；确认固定原ID/版本，防重复并正确反馈', async () => {
  let writes = 0, body, path; const pending = gate()
  const { model } = setup(async (url, options) => options ? (writes++, body = options.body, path = url, pending.promise) : result())
  assert.equal(model.ask(), false); await model.select(1); assert.equal(model.ask(), true)
  assert.equal(model.state.confirmation.name, row().name); model.cancel(); assert.equal(writes, 0)
  assert.equal(model.ask(), true); const saving = model.confirm(); await tick()
  assert.equal(model.state.busy, true); assert.equal(await model.confirm(), false)
  assert.deepEqual(body, { expected_version: 1 }); assert.equal(path, '/api/management/servers/1/disable')
  pending.resolve(result(1, false, 2)); assert.equal(await saving, true)
  assert.equal(model.state.saved.enabled, false); assert.equal(model.state.openCount, 0); assert.equal(model.state.feedback, 'saved')
  assert.equal(model.ask(), false); assert.equal(writes, 1); model.dispose()
})

for (const code of ['VERSION_CONFLICT', 'DATABASE_BUSY', 'CSRF_INVALID', 'NETWORK_UNKNOWN', 'INVALID_RESPONSE']) {
  test(`停用${code}不重放，必须核对当前结果，再手动决定`, async () => {
    let writes = 0, broken = false, stored = result()
    const { model } = setup(async (_url, options) => {
      if (options) { writes++; throw new ApiError('明确拒绝或未知', code) }
      if (broken) throw new Error('读取失败')
      return stored
    })
    await model.select(1); model.ask(); await model.confirm()
    assert.equal(model.state.feedback, ['NETWORK_UNKNOWN', 'INVALID_RESPONSE'].includes(code) ? 'unknown' : 'error')
    assert.equal(model.ask(), false); assert.equal(writes, 1)
    broken = true; assert.equal(await model.load(), false); assert.equal(model.state.saved, null)
    assert.match(model.state.message, /不能判断/)
    broken = false; stored = result(1, false, 3); await model.load()
    assert.equal(model.state.openCount, 0); assert.equal(model.state.saved.version, 3); assert.equal(writes, 1)
    model.dispose()
  })
}

for (const method of ['POST', 'GET']) for (const failure of [false, true]) for (const back of [false, true]) {
  test(`${method}持续悬挂→换目标${back ? '再返回原ID' : ''}，旧${failure ? '错误' : '成功'}不污染新busy/确认/焦点归属`, async () => {
    const old = gate(), fresh = gate(); let first = true
    const { model } = setup(async (url, options) => {
      const id = Number(url.split('/')[4])
      if (id === 1 && (method === 'GET' && first || method === 'POST' && options && first)) { first = false; return old.promise }
      if (options) return fresh.promise
      return result(id)
    })
    let pending
    if (method === 'GET') pending = model.select(1)
    else { await model.select(1); model.ask(); pending = model.confirm() }
    await tick(); assert.equal(model.state.busy, true)
    const owns = model.captureOperation()
    await model.select(2)
    if (back) await model.select(1)
    const id = back ? 1 : 2
    assert.equal(owns(), false); assert.equal(model.state.busy, false)
    // 返回原ID已经通过GET核对当前事实，才能新建本次确认。
    model.ask(); const newer = model.confirm(); await tick(); assert.equal(model.state.busy, true)
    if (failure) old.reject(new Error('废弃错误')); else old.resolve(result(1, method !== 'POST', method === 'POST' ? 2 : 1))
    await pending
    assert.equal(model.state.targetId, id); assert.equal(model.state.busy, true); assert.notEqual(model.state.feedback, 'saved')
    fresh.resolve(result(id, false, 2)); await newer; assert.equal(model.state.feedback, 'saved')
    model.dispose()
  })
}

for (const change of ['anonymous', 'error', 'account', 'management', 'dispose']) {
  test(`当前失权/离开${change}清空管理内容，旧写响应不可回填`, async () => {
    const pending = gate(); const { auth, model } = setup(async (_url, options) => options ? pending.promise : result())
    await model.select(1); model.ask(); const saving = model.confirm(); await tick()
    if (change === 'account') auth.state.account = { account_id: 9 }
    else if (change === 'management') auth.state.permissions.management = false
    else if (change === 'dispose') model.dispose()
    else auth.state.status = change
    assert.equal(model.state.saved, null); assert.equal(model.state.confirmation, null)
    pending.resolve(result(1, false, 2)); await saving
    assert.equal(model.state.saved, null); assert.notEqual(model.state.feedback, 'saved'); model.dispose()
  })
}

test('真实auth.check核实期间清临时身份，不丢当前操作；外部核实打断后按原ID核对', async () => {
  const auth = createAuth(async () => ({ account: { account_id: 1 }, permissions: { shared: true, management: true } }), () => {})
  await auth.check(); const pending = gate(); let writes = 0
  const model = createServerDisabling(auth, async (_url, options) => options ? (writes++, pending.promise) : result())
  assert.equal(await model.select(1), true); model.ask(); const saving = model.confirm(); await tick()
  assert.equal(writes, 1); await auth.check(); assert.equal(model.state.saved, null)
  pending.resolve(result(1, false, 2)); await saving
  assert.notEqual(model.state.feedback, 'saved'); assert.equal(model.state.needsCheck, true)
  await model.load(); assert.match(model.state.message, /当前已保存事实/); assert.equal(writes, 1); model.dispose()
})

test('切换目标清除尚未确认的S弹窗，不能套到T；无效完整结果不报成功', async () => {
  let writes = 0
  const { model } = setup(async (url, options) => options ? (writes++, { ...result(2, false, 2), open_count: 1 }) : result(Number(url.split('/')[4])))
  await model.select(1); model.ask(); await model.select(2)
  assert.equal(model.state.confirmation, null); assert.equal(await model.confirm(), false); assert.equal(writes, 0)
  model.ask(); await model.confirm(); assert.equal(model.state.feedback, 'unknown'); assert.equal(writes, 1)
  model.dispose()
})

test('未知提交后身份核实网络失败清内容但保留原ID；恢复后核对，不重放', async () => {
  let writes = 0
  const { auth, model } = setup(async (_url, options) => {
    if (options) { writes++; throw new Error('虚构提交丢响应') }
    return writes ? result(1, false, 2) : result()
  })
  await model.select(1); model.ask(); await model.confirm()
  auth.state.status = 'error'
  assert.equal(model.state.saved, null); assert.equal(model.state.targetId, 1)
  auth.state.status = 'authenticated'
  assert.equal(model.ask(), false); assert.equal(await model.load(), true)
  assert.match(model.state.message, /不能据此确定/); assert.equal(writes, 1)
  model.dispose()
})

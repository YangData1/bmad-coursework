import { test } from 'node:test'
import assert from 'node:assert/strict'
import { reactive } from 'vue'
import { ApiError } from '../src/api.js'
import { createAuth } from '../src/auth.js'
import { createServerEnabling } from '../src/server-enabling.js'
import { createServerDisabling } from '../src/server-disabling.js'
import { createServerCorrection } from '../src/server-correction.js'
import { createServers } from '../src/servers.js'

const row = (id = 1, enabled = false, version = 2) => ({ id, enabled, version,
  name: '完整虚构原服务器' + id, description: '不证明真实可用', updated_at: '2026-12-03T00:00:00.000Z' })
const result = (...args) => ({ server: row(...args) })
const gate = () => { let resolve, reject; const promise = new Promise((a, b) => { resolve = a; reject = b }); return { promise, resolve, reject } }
const tick = () => new Promise(resolve => setImmediate(resolve))
function setup(send, options) {
  const auth = { state: reactive({ status: 'authenticated', account: { account_id: 1 }, permissions: { management: true, shared: true } }), async check() { return true } }
  return { auth, model: createServerEnabling(auth, send, options) }
}

test('确认原ID/当前版本才POST，取消零写请求、处理中防重复及保存准确', async () => {
  let writes = 0; const pending = gate()
  const { model } = setup(async (url, options) => {
    if (!options) return result()
    writes++; assert.equal(url, '/api/management/servers/1/enable')
    assert.deepEqual(options.body, { expected_version: 2 }); return pending.promise
  })
  assert.equal(model.ask(), false); await model.select(1); assert.equal(model.ask(), true)
  assert.equal(model.state.confirmation.name, row().name); model.cancel(); assert.equal(writes, 0)
  model.ask(); const saving = model.confirm(); await tick()
  assert.equal(model.state.busy, true); assert.equal(await model.confirm(), false)
  pending.resolve(result(1, true, 3)); assert.equal(await saving, true)
  assert.equal(model.state.saved.enabled, true); assert.match(model.state.message, /旧结束及管理关闭登记不恢复/)
  assert.equal(model.ask(), false); assert.equal(writes, 1); model.dispose()
})

for (const code of ['VERSION_CONFLICT', 'DATABASE_BUSY', 'CSRF_INVALID', 'NETWORK_UNKNOWN', 'INVALID_RESPONSE']) {
  test(`${code}拒绝或未知分开，必须原ID读取，不自动套新版本重放`, async () => {
    let writes = 0, broken = false
    const { model } = setup(async (_url, options) => {
      if (options) { writes++; throw new ApiError('明确拒绝', code) }
      if (broken) throw new Error('虚构读取失败')
      return writes ? result(1, true, 5) : result()
    })
    await model.select(1); model.ask(); await model.confirm()
    assert.equal(model.state.feedback, ['NETWORK_UNKNOWN', 'INVALID_RESPONSE'].includes(code) ? 'unknown' : 'error')
    assert.equal(model.ask(), false); broken = true
    assert.equal(await model.load(), false); assert.equal(model.state.saved, null)
    broken = false; await model.load(); assert.equal(model.state.saved.version, 5)
    assert.equal(writes, 1); assert.equal(model.ask(), false); model.dispose()
  })
}

for (const method of ['GET', 'POST']) for (const failure of [false, true]) for (const back of [false, true]) {
  test(`${method}悬挂切目标${back ? '再回S' : ''}，旧${failure ? '失败' : '成功'}不碰新操作/焦点归属`, async () => {
    const old = gate(), fresh = gate(); let first = true
    const { model } = setup(async (url, options) => {
      const id = Number(url.split('/')[4])
      if (id === 1 && first && (method === 'GET' && !options || method === 'POST' && options)) { first = false; return old.promise }
      return options ? fresh.promise : result(id)
    })
    let pending
    if (method === 'GET') pending = model.select(1)
    else { await model.select(1); model.ask(); pending = model.confirm() }
    await tick(); const owns = model.captureOperation(); assert.equal(model.state.busy, true)
    await model.select(2); if (back) await model.select(1)
    assert.equal(owns(), false); model.ask(); const newer = model.confirm(); await tick()
    if (failure) old.reject(new Error('废弃错误')); else old.resolve(result(1, method === 'POST', 3))
    await pending
    assert.equal(model.state.targetId, back ? 1 : 2); assert.equal(model.state.busy, true)
    assert.notEqual(model.state.feedback, 'saved')
    fresh.resolve(result(back ? 1 : 2, true, 3)); await newer
    assert.equal(model.state.feedback, 'saved'); model.dispose()
  })
}

for (const change of ['anonymous', 'error', 'account', 'management', 'dispose']) {
  test(`${change}清内容及确认，旧写响应不回填`, async () => {
    const pending = gate(); const { auth, model } = setup(async (_url, options) => options ? pending.promise : result())
    await model.select(1); model.ask(); const saving = model.confirm(); await tick()
    if (change === 'account') auth.state.account = { account_id: 9 }
    else if (change === 'management') auth.state.permissions.management = false
    else if (change === 'dispose') model.dispose()
    else auth.state.status = change
    assert.equal(model.state.saved, null); assert.equal(model.state.confirmation, null)
    pending.resolve(result(1, true, 3)); await saving
    assert.equal(model.state.saved, null); assert.notEqual(model.state.feedback, 'saved'); model.dispose()
  })
}

test('真正auth核实打断/网络失败保留数字原ID，恢复仅核对当前事实', async () => {
  const auth = createAuth(async () => ({ account: { account_id: 1 }, permissions: { shared: true, management: true } }), () => {})
  await auth.check(); let writes = 0
  const model = createServerEnabling(auth, async (_url, options) => {
    if (options) { writes++; throw new Error('已保存但丢响应') }
    return writes ? result(1, true, 3) : result()
  })
  assert.equal(await model.select(1), true); model.ask(); await model.confirm()
  assert.equal(model.state.feedback, 'unknown'); auth.state.status = 'error'
  assert.equal(model.state.targetId, 1); assert.equal(model.state.saved, null)
  await auth.check(); await model.load()
  assert.match(model.state.message, /不能据此确定/); assert.equal(writes, 1); model.dispose()
})

test('目标切换清确认，错误目标或停用响应不能假报启用成功', async () => {
  let writes = 0
  const { model } = setup(async (url, options) => options ? (writes++, result(2, false, 3)) : result(Number(url.split('/')[4])))
  await model.select(1); model.ask(); await model.select(2)
  assert.equal(await model.confirm(), false); assert.equal(writes, 0)
  model.ask(); await model.confirm(); assert.equal(model.state.feedback, 'unknown'); assert.equal(model.ask(), false)
  model.dispose()
})

test('清单读取晚于已核实的新管理版本时不得倒退，权限变化清知识', async () => {
  const pending = gate(); const { auth } = setup(async () => result())
  const model = createServers(auth, async () => pending.promise, { managing: true })
  const loading = model.load(); await tick(); model.observeServer(row(1, true, 3))
  pending.resolve({ servers: [row()] }); await loading
  assert.equal(model.state.servers[0].version, 3); assert.equal(model.state.servers[0].enabled, true)
  auth.state.permissions.management = false; assert.equal(model.latestServer(1), undefined); model.dispose()
})

for (const kind of ['enable', 'disable', 'correct']) {
  test(`${kind}旧操作响应不覆盖其他操作新版本，重新明确核对才能写`, async () => {
    const pending = gate(); let latest = row(1, kind === 'disable', 2), writes = 0
    const { auth } = setup(async () => result())
    const send = async (_url, options) => {
      if (options) { writes++; return pending.promise }
      return { server: latest, open_count: 0 }
    }
    const create = kind === 'enable' ? createServerEnabling : kind === 'disable' ? createServerDisabling : createServerCorrection
    const model = create(auth, send, { latestServer: () => latest })
    await model.select(1)
    if (kind !== 'correct') model.ask()
    const saving = kind === 'correct' ? model.save() : model.confirm(); await tick()
    const owns = model.captureOperation(); latest = row(1, false, 5); model.observeServer(latest)
    assert.equal(owns(), false); assert.equal(model.state.saved.version, 5)
    pending.resolve({ server: row(1, kind === 'enable', 3), open_count: 0 }); await saving
    assert.equal(model.state.saved.version, 5); assert.notEqual(model.state.feedback, 'saved')
    assert.equal(model.state.needsCheck ?? model.state.needsRefresh, true); assert.equal(writes, 1)
    model.dispose()
  })
}

test('清单发现更高版本时旧启用确认不套新版本、不POST；明确重新核对才可操作', async () => {
  let latest = row(), writes = 0, refreshes = 0
  const { model } = setup(async (_url, options) => { if (options) writes++; return { server: latest } }, {
    latestServer: () => latest,
    refreshList: async () => { if (++refreshes === 2) latest = row(1, false, 4) },
  })
  await model.select(1); model.ask(); assert.equal(await model.confirm(), false)
  assert.equal(writes, 0); assert.equal(model.state.needsCheck, true); assert.equal(model.state.saved.version, 4)
  await model.load(); assert.equal(model.ask(), true); model.cancel(); assert.equal(writes, 0)
  model.dispose()
})

test('清单新版本不替换修正草稿/原版本；提交仍用旧版，409后手动重读', async () => {
  let latest = row(1, true, 1), writes = 0
  const { auth } = setup(async () => result())
  const model = createServerCorrection(auth, async (_url, options) => {
    if (!options) return { server: latest }
    writes++; assert.equal(options.body.expected_version, 1)
    throw new ApiError('本次修改未保存，请刷新查看最新内容后手动修改。', 'VERSION_CONFLICT')
  }, { latestServer: () => latest, refreshList: async () => {} })
  await model.select(1); model.state.name = '普通旧草稿'; latest = row(1, true, 2)
  assert.equal(model.state.needsRefresh, false); assert.equal(model.state.saved.version, 1)
  await model.save(); assert.equal(writes, 1); assert.equal(model.state.name, '普通旧草稿')
  assert.equal(model.state.needsRefresh, true); assert.equal(model.state.feedback, 'error')
  await model.load(); assert.equal(model.state.saved.version, 2); model.dispose()
})

import { test } from 'node:test'
import assert from 'node:assert/strict'
import { createAuth } from '../../../../frontend/src/auth.js'
import { createServerCorrection } from '../../../../frontend/src/server-correction.js'
import { ApiError } from '../../../../frontend/src/api.js'

const row = (id = 1, version = 1) => ({ id, version, name: `原服务器${id}`, description: '原说明',
  enabled: true, updated_at: '2026-12-03T03:00:00.123Z' })
const tick = () => new Promise(resolve => setImmediate(resolve))
const gate = () => { let resolve; const promise = new Promise(done => { resolve = done }); return { resolve, promise } }
const context = { account: { account_id: 1 }, permissions: { management: true, shared: true } }

for (const inFlight of [false, true]) {
  test(`身份核实网络失败：清理旧管理内容、显式重试恢复、在途PATCH=${inFlight}不自动重放`, async () => {
    let failIdentity = false, writes = 0, stored = row()
    const pending = gate()
    const auth = createAuth(async () => {
      if (failIdentity) throw new ApiError('虚构网络中断', 'NETWORK_UNKNOWN')
      return structuredClone(context)
    }, () => {})
    await auth.check()
    const model = createServerCorrection(auth, async (_path, options) => {
      if (options) { writes++; stored = { ...row(1, 2), name: options.body.name }; return pending.promise }
      return { server: structuredClone(stored) }
    })
    await model.select(1)
    model.state.name = '提交前普通草稿'
    const saving = inFlight ? model.save() : null
    if (inFlight) await tick()
    failIdentity = true
    assert.equal(await auth.check(), false)
    assert.equal(auth.state.status, 'error')
    assert.match(auth.state.error, /未能核实当前身份/)
    assert.equal(auth.state.identityNotice, '')
    assert.equal(model.state.targetId, null)
    assert.equal(model.state.saved, null)
    assert.equal(model.state.name, '')
    failIdentity = false
    assert.equal(await auth.check(), true)
    assert.equal(model.state.targetId, null)
    assert.equal(await model.select(2), false) // wrong original ID response must not become editable
    assert.equal(model.state.saved, null)
    assert.equal(await model.select(1), true)
    if (inFlight) {
      assert.equal(model.state.saved.version, 2)
      const recovered = JSON.parse(JSON.stringify(model.state))
      pending.resolve({ server: stored })
      await saving
      assert.deepEqual(JSON.parse(JSON.stringify(model.state)), recovered)
    }
    assert.equal(writes, inFlight ? 1 : 0)
    model.dispose()
  })
}

test('旧清单读取持续悬挂不阻塞新目标读取，旧收尾不解除新保存busy', async () => {
  const oldList = gate(), saving = gate()
  let reads = 0
  const auth = createAuth(async () => structuredClone(context), () => {})
  await auth.check()
  const model = createServerCorrection(auth, async (path, options) => {
    const id = Number(path.split('/').at(-1))
    return options ? saving.promise : { server: row(id) }
  }, { refreshList: () => ++reads === 1 ? oldList.promise : Promise.resolve(true) })
  const old = model.select(1)
  await tick()
  assert.equal(model.state.busy, true)
  assert.equal(await model.select(2), true)
  model.state.name = '新目标资料'
  const current = model.save()
  await tick()
  oldList.resolve(true)
  assert.equal(await old, false)
  assert.equal(model.state.targetId, 2)
  assert.equal(model.state.busy, true)
  saving.resolve({ server: { ...row(2, 2), name: '新目标资料' } })
  assert.equal(await current, true)
  assert.equal(model.state.busy, false)
  model.dispose()
})

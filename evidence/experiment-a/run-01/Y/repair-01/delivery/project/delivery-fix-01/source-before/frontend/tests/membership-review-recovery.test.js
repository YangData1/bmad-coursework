import { test } from 'node:test'
import assert from 'node:assert/strict'
import { watch } from 'vue'
import { createAuth } from '../src/auth.js'
import { createReview, reviewPath } from '../src/membership-review.js'
import { ApiError } from '../src/api.js'

const identity = (id = 1, management = true) => ({ account: { account_id: id }, permissions: { management } })
const target = (version = 1, status = 'pending') => ({ account: { account_id: 2, membership_status: status === 'approved' ? 'active' : 'none' },
  application: { version, status, reason: status === 'rejected' ? '实际已保存原因' : null }, verified_profile: null })
const reason = '明确虚构：未成功保存的人工核对原因。'
const deferred = () => { let resolve; const promise = new Promise(r => { resolve = r }); return { promise, resolve } }

async function setup(code = 'DATABASE_BUSY') {
  let currentIdentity = identity(), currentTarget = target(), posts = 0, hold = null, readFails = false
  const errors = [], tasks = []
  const auth = createAuth(async () => currentIdentity, () => {})
  await auth.check()
  const model = createReview(auth, async (url, options) => {
    if (options) { posts++; throw new ApiError('确定未保存', code, null, code === 'VALIDATION_ERROR' ? { reason: '请修正原因' } : {}) }
    if (readFails && url !== reviewPath) throw new ApiError('读取暂不可用', 'DATABASE_UNAVAILABLE')
    const snapshot = currentTarget
    if (hold && url !== reviewPath) await hold.promise
    return url === reviewPath ? { applications: [{ account_id: 2 }, { account_id: 3 }] } :
      { ...snapshot, account: { ...snapshot.account, account_id: Number(url.split('/').at(-1)) } }
  })
  const stop = watch(() => [auth.state.status, auth.state.account?.account_id, auth.state.permissions?.management], () => {
    if (auth.state.status === 'authenticated' && auth.state.permissions?.management) {
      if (!model.state.busy) tasks.push(model.load().catch(error => errors.push(error.message)))
    } else model.conceal()
  }, { flush: 'sync' })
  await model.load(); await model.select(2)
  model.state.draft = { decision: 'rejected', reason }
  return { auth, model, errors, tasks, posts: () => posts, identity: value => { currentIdentity = value },
    target: value => { currentTarget = value }, hold: value => { hold = value }, failRead: value => { readFails = value }, close: () => { stop(); model.dispose() } }
}

for (const code of ['DATABASE_BUSY', 'CSRF_INVALID', 'VALIDATION_ERROR']) test(`${code}确定拒绝→真实context同步监听→重核后保留同目标同版本未保存原因；不重放`, async () => {
  const s = await setup(code)
  try {
    assert.equal(await s.model.submit(), false)
    assert.equal(s.model.state.target, null)
    assert.equal(await s.model.retry(), true)
    await Promise.all(s.tasks)
    assert.equal(s.model.state.draft.reason, reason)
    assert.equal(s.model.state.draft.decision, 'rejected')
    assert.equal(s.model.state.target.application.status, 'pending')
    assert.equal(s.model.state.target.application.reason, null)
    assert.match(s.model.state.notice, /尚未保存/)
    assert.equal(s.posts(), 1)
    assert.deepEqual(s.errors, [])
  } finally { s.close() }
})

test('非busy普通身份核实：真实createAuth临时空账号不读取管理数据、不产生未处理异常', async () => {
  const s = await setup()
  try {
    await s.auth.check(); await Promise.all(s.tasks)
    assert.deepEqual(s.errors, [])
    assert.equal(s.model.state.target?.account.account_id, 2)
  } finally { s.close() }
})

for (const [version, status] of [[2, 'pending'], [2, 'approved'], [2, 'rejected']]) test(`重核返回${status}/v${version}，不得把旧审核草稿套在新版本或已处理申请`, async () => {
  const s = await setup()
  try {
    await s.model.submit(); s.target(target(version, status)); await s.model.retry()
    assert.deepEqual(s.model.state.draft, { decision: '', reason: '' })
    assert.equal(s.model.state.target.application.status, status)
    assert.equal(s.model.state.target.application.reason, status === 'rejected' ? '实际已保存原因' : null)
    assert.match(s.model.state.notice, /已变化/)
    assert.equal(s.posts(), 1)
    assert.deepEqual(s.errors, [])
  } finally { s.close() }
})

for (const [id, management] of [[1, false], [99, true]]) test(`主动重核返回账号${id}/管理权${management}，不恢复原账号未保存原因或目标`, async () => {
  const s = await setup()
  try {
    await s.model.submit(); s.identity(identity(id, management)); assert.equal(await s.model.retry(), false)
    assert.equal(s.model.state.target, null)
    assert.equal(s.model.state.draft.reason, '')
    assert.equal(s.posts(), 1)
    assert.deepEqual(s.errors, [])
  } finally { s.close() }
})

test('真正切走/切回先清草稿；晚到重核不能恢复暂停前原因', async () => {
  const s = await setup(), gate = deferred()
  try {
    await s.model.submit(); s.hold(gate)
    const retry = s.model.retry()
    for (let i = 0; i < 12; i++) await Promise.resolve()
    s.auth.suspend(); gate.resolve()
    await retry
    s.hold(null); await s.auth.check(); await Promise.all(s.tasks)
    assert.equal(s.model.state.draft.reason, '')
    assert.equal(s.posts(), 1); assert.deepEqual(s.errors, [])
  } finally { s.close() }
})

test('重核在途换目标，旧原因不回填新目标', async () => {
  const s = await setup(), gate = deferred()
  try {
    await s.model.submit(); s.hold(gate)
    const retry = s.model.retry()
    for (let i = 0; i < 12; i++) await Promise.resolve()
    const selected = s.model.select(3)
    gate.resolve(); await retry; await selected
    assert.equal(s.model.state.target.account.account_id, 3)
    assert.equal(s.model.state.draft.reason, '')
    assert.equal(s.posts(), 1); assert.deepEqual(s.errors, [])
  } finally { s.close() }
})

test('未知提交仍只先读当前结果，不恢复待重新提交的确定拒绝草稿', async () => {
  const s = await setup('NETWORK_UNKNOWN')
  try {
    await s.model.submit(); assert.equal(s.model.state.uncertain, true)
    s.target(target(2, 'approved')); await s.model.retry()
    assert.equal(s.model.state.target.application.status, 'approved')
    assert.match(s.model.state.notice, /暂未确认刚才请求/)
    assert.equal(s.model.state.draft.reason, '')
    assert.equal(s.posts(), 1)
  } finally { s.close() }
})

test('确定拒绝后重核身份成功但目标暂读失败，下一次成功核对仍保留未保存原因', async () => {
  const s = await setup()
  try {
    await s.model.submit(); s.failRead(true)
    assert.equal(await s.model.retry(), false)
    assert.equal(s.model.state.target, null)
    s.failRead(false); assert.equal(await s.model.retry(), true)
    assert.equal(s.model.state.draft.reason, reason)
    assert.equal(s.posts(), 1)
  } finally { s.close() }
})

test('首次身份核实失败后主动重试：没有旧owner也能读取当前有权列表', async () => {
  const auth = createAuth(async () => identity(), () => {})
  const model = createReview(auth, async () => ({ applications: [{ account_id: 2 }] }))
  try {
    assert.equal(model.state.owner, null)
    assert.equal(await model.retry(), true)
    assert.equal(model.state.owner, 1)
    assert.equal(model.state.listStatus, 'ready')
    assert.equal(model.state.applications.length, 1)
  } finally { model.dispose() }
})

for (const recovered of [false, true]) for (const entry of ['select', 'load']) {
  test(`${recovered ? '503后恢复' : '普通编辑'}v1草稿→${entry}读取同账号补正v3，清旧决定/原因并要求重新核对`, async () => {
    const s = await setup()
    try {
      if (recovered) { await s.model.submit(); await s.model.retry() }
      s.target(target(3))
      await (entry === 'select' ? s.model.select(2) : s.model.load())
      assert.equal(s.model.state.target.application.version, 3)
      assert.deepEqual(s.model.state.draft, { decision: '', reason: '' })
      assert.deepEqual(s.model.state.fields, {})
      assert.match(s.model.state.notice, /已变化.*重新核对/)
      const before = s.posts()
      assert.equal(await s.model.submit(), false)
      assert.equal(s.posts(), before)
      assert.ok(s.model.state.fields.decision)
    } finally { s.close() }
  })
}

for (const status of ['approved', 'rejected']) test(`同账号已${status}，列表重选清旧草稿并展示实际结果`, async () => {
  const s = await setup()
  try {
    await s.model.submit(); await s.model.retry()
    s.target(target(2, status)); await s.model.select(2)
    assert.deepEqual(s.model.state.draft, { decision: '', reason: '' })
    assert.match(s.model.state.notice, /已变化/)
    assert.equal(s.model.state.target.application.reason, status === 'rejected' ? '实际已保存原因' : null)
    assert.equal(s.posts(), 1)
  } finally { s.close() }
})

test('恢复后再次选择同版本保留草稿；临时读失败后新版仍不能接续旧草稿', async () => {
  const s = await setup()
  try {
    await s.model.submit(); await s.model.retry(); await s.model.select(2)
    assert.deepEqual(s.model.state.draft, { decision: 'rejected', reason })
    s.failRead(true); assert.equal(await s.model.select(2), false)
    s.failRead(false); s.target(target(3)); await s.model.select(2)
    assert.deepEqual(s.model.state.draft, { decision: '', reason: '' })
    assert.match(s.model.state.notice, /已变化/)
    assert.equal(s.posts(), 1)
  } finally { s.close() }
})

test('重核暂读失败后改用列表选择新版，也清隐藏恢复草稿；再核对不复活旧原因', async () => {
  const s = await setup()
  try {
    await s.model.submit(); s.failRead(true); await s.model.retry()
    s.failRead(false); s.target(target(3)); await s.model.select(2); await s.model.retry()
    assert.deepEqual(s.model.state.draft, { decision: '', reason: '' })
    assert.equal(s.posts(), 1)
  } finally { s.close() }
})

test('普通草稿同版本重读/暂失败再读取均保留本次输入，不产生审核POST', async () => {
  const s = await setup()
  try {
    await s.model.load(); s.failRead(true); await s.model.select(2)
    s.failRead(false); await s.model.select(2)
    assert.deepEqual(s.model.state.draft, { decision: 'rejected', reason })
    assert.equal(s.posts(), 0)
  } finally { s.close() }
})

for (const change of ['status', 'membership']) test(`版本相同但${change}已变化也不能保留旧核对草稿`, async () => {
  const s = await setup()
  try {
    const changed = target(1, change === 'status' ? 'rejected' : 'pending')
    if (change === 'membership') changed.account.membership_status = 'revoked'
    s.target(changed); await s.model.select(2)
    assert.deepEqual(s.model.state.draft, { decision: '', reason: '' })
    assert.match(s.model.state.notice, /已变化/)
    assert.equal(s.posts(), 0)
  } finally { s.close() }
})

test('同账号旧版本读响应晚到，不能覆盖已采纳新版或清掉新版重新填写的草稿', async () => {
  const s = await setup(), gate = deferred()
  try {
    s.hold(gate); const stale = s.model.select(2)
    s.hold(null); s.target(target(3)); await s.model.select(2)
    assert.deepEqual(s.model.state.draft, { decision: '', reason: '' })
    s.model.state.draft = { decision: 'rejected', reason: '针对补正资料重新核对的新原因' }
    gate.resolve(); await stale
    assert.equal(s.model.state.target.application.version, 3)
    assert.equal(s.model.state.draft.reason, '针对补正资料重新核对的新原因')
    assert.equal(s.posts(), 0)
  } finally { s.close() }
})

test('确定拒绝后重核得到pending新版：清旧草稿后重新核对填写，允许手动发送新版审核', async () => {
  const s = await setup()
  try {
    await s.model.submit(); s.target(target(3)); await s.model.retry()
    assert.deepEqual(s.model.state.draft, { decision: '', reason: '' })
    assert.equal(s.posts(), 1)
    s.model.state.draft = { decision: 'rejected', reason: '重新核对新版资料后的新原因' }
    await s.model.submit()
    assert.equal(s.posts(), 2)
    assert.equal(s.model.state.draft.reason, '重新核对新版资料后的新原因')
  } finally { s.close() }
})

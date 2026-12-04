import test from 'node:test'
import assert from 'node:assert/strict'
import { reactive, watch } from 'vue'
import { createAuth } from '../src/auth.js'
import { createAdministration, administratorsPath as path } from '../src/administration.js'
import { ApiError } from '../src/api.js'

const deferred = () => { let resolve, reject; const promise = new Promise((a, b) => { resolve = a; reject = b }); return { promise, resolve, reject } }
const tick = () => new Promise(resolve => setImmediate(resolve))
const target = (id = 2, role = 'member', seq = 0) => ({ account_id: id, login_name: `虚构${id}`, membership_status: 'active',
  management_role: role, role, revocation_seq: seq, demotion_seq: 0, verified_profile: { platform_account: `平台${id}`, research_group: '虚构组' } })
const result = t => ({ target: t, head: { account_id: 1, version: 1 } })
function harness() {
  const account = { account_id: 1, role: 'head' }, permissions = { head: true, management: true, shared: true }
  const auth = { state: reactive({ status: 'authenticated', account, permissions }), async check() {
    auth.state.status = 'checking'; auth.state.account = null; auth.state.permissions = null
    await Promise.resolve()
    auth.state.account = { ...account }; auth.state.permissions = { ...permissions }; auth.state.status = 'authenticated'; return true
  } }
  const calls = [], rows = new Map([[2, target(2)], [3, target(3)]])
  let behavior = null
  const send = async (url, options = {}) => {
    calls.push({ url, ...options })
    if (behavior) { const r = behavior(url, options); if (r !== undefined) return r }
    if (url === path) return { members: [...rows.values()].map(t => ({ ...t })), head: { account_id: 1, version: 1 } }
    const id = Number(url.split('/')[4])
    if (options.method === 'POST') { rows.set(id, target(id, 'admin')); return result(rows.get(id)) }
    return result({ ...rows.get(id) })
  }
  const model = createAdministration(auth, send)
  return { auth, model, calls, rows, behavior(fn) { behavior = fn }, writes: () => calls.filter(c => c.method === 'POST') }
}

test('选择、确认取消无写；原快照精确提交一次，防双击；未知不冒称成功', async () => {
  const h = harness(), m = h.model
  assert.equal(await m.select(2), true); assert.equal(m.ask(), true); m.cancel(); assert.equal(h.writes().length, 0)
  m.ask(); const pending = m.confirm(); assert.equal(await m.confirm(), false); assert.equal(await pending, true)
  assert.deepEqual(h.writes()[0].body, { expected_head_version: 1, expected_revocation_seq: 0, expected_demotion_seq: 0,
    expected_membership_status: 'active', expected_management_role: 'member' })
  assert.equal(m.state.target.role, 'admin'); assert.equal(m.state.feedback, 'saved'); assert.equal(m.ask(), false)
  m.dispose()
})

for (const code of ['TARGET_STATE_CONFLICT','HEAD_VERSION_CONFLICT','DATABASE_BUSY','CSRF_INVALID','MEMBER_NOT_FOUND','APPOINTMENT_CONFLICT','VALIDATION_ERROR']) {
  test(`确定拒绝${code}不自动重放，刷新后须重新确认`, async () => {
    const h = harness(), m = h.model; await m.select(2); m.ask()
    h.behavior((url, options) => { if (options.method === 'POST') throw new ApiError('明确拒绝', code) })
    assert.equal(await m.confirm(), false); assert.equal(m.state.feedback, 'error'); assert.equal(m.state.needsCheck, true)
    assert.equal(m.ask(), false); assert.equal(await m.refresh(), true); assert.equal(h.writes().length, 1)
    m.dispose()
  })
}

for (const code of ['NETWORK_UNKNOWN','INVALID_RESPONSE','INTERNAL_ERROR','STALE_RESPONSE']) {
  test(`提交结果不明${code}按原ID核对当前事实，无写重放`, async () => {
    const h = harness(), m = h.model; await m.select(2); m.ask()
    h.behavior((url, options) => { if (options.method === 'POST') { h.rows.set(2, target(2, 'admin')); throw new ApiError('未知', code) } })
    assert.equal(await m.confirm(), false); assert.equal(m.state.feedback, 'unknown'); assert.equal(m.ask(), false)
    assert.equal(await m.refresh(), true); assert.equal(m.state.target.role, 'admin'); assert.match(m.state.message, /不能据此确定/)
    assert.equal(h.writes().length, 1); m.dispose()
  })
}

test('悬挂写入可主动GET恢复，晚成功/失败均不能覆盖更晚目标', async () => {
  for (const fail of [false, true]) {
    const h = harness(), m = h.model, hold = deferred(); await m.select(2); m.ask()
    h.behavior((url, options) => options.method === 'POST' ? hold.promise : undefined)
    const writing = m.confirm(); await tick(); assert.equal(m.state.busy, true)
    h.rows.set(2, target(2, 'admin')); assert.equal(await m.refresh(), true)
    assert.equal(m.state.busy, false); assert.equal(m.state.target.role, 'admin'); assert.match(m.state.message, /当前保存事实/)
    await m.select(3)
    if (fail) hold.reject(new ApiError('旧失败', 'NETWORK_UNKNOWN')); else hold.resolve(result(target(2, 'admin')))
    assert.equal(await writing, false); assert.equal(m.state.target.account_id, 3); assert.equal(h.writes().length, 1); m.dispose()
  }
})

test('目标切换时旧读取成功/失败不覆盖新目标，列表中更旧角色不倒退目标', async () => {
  for (const fail of [false, true]) {
    const h = harness(), m = h.model, hold = deferred()
    h.behavior(url => url === `${path}/2` ? hold.promise : undefined)
    const loading = m.select(2); await tick(); assert.equal(await m.select(3), true)
    if (fail) hold.reject(new Error('旧错误')); else hold.resolve(result(target(2)))
    assert.equal(await loading, false); assert.equal(m.state.target.account_id, 3); assert.equal(m.state.status, 'ready'); m.dispose()
  }
})

test('已核实admin及更高目标序号后，旧member或旧序号读取拒绝', async () => {
  const h = harness(), m = h.model; h.rows.set(2, target(2, 'admin', 1)); await m.select(2)
  h.rows.set(2, target(2, 'member', 1)); assert.equal(await m.refresh(), false); assert.equal(m.state.target, null)
  h.rows.set(2, target(2, 'member', 0)); assert.equal(await m.refresh(), false)
  // 实际降级的已有计数变化才允许当前member，不自创role版本。
  h.rows.set(2, { ...target(2, 'member', 1), demotion_seq: 1 }); assert.equal(await m.refresh(), true); m.dispose()
})

test('读取失败或目标错配不假报空表，未核实不放行任命', async () => {
  for (const bad of ['list','target','mismatch','head']) {
    const h = harness(), m = h.model
    h.behavior(url => {
      if (bad === 'list' && url === path) throw new Error('读取失败')
      if (url === `${path}/2`) {
        if (bad === 'target') throw new Error('目标失败')
        if (bad === 'mismatch') return result(target(3))
        if (bad === 'head') return { target: target(2), head: { account_id: 7, version: 1 } }
      }
    })
    assert.equal(await m.select(2), false); assert.equal(m.state.status, 'error'); assert.equal(m.ask(), false); assert.equal(h.writes().length, 0); m.dispose()
  }
})

for (const change of ['anonymous','member','other','error']) {
  test(`在途写请求后身份${change}先清内容，晚响应不回填`, async () => {
    const h = harness(), m = h.model, hold = deferred(); await m.select(2); m.ask()
    h.behavior((url, options) => options.method === 'POST' ? hold.promise : undefined)
    const writing = m.confirm(); await tick()
    h.auth.state.status = 'checking'; h.auth.state.account = null; h.auth.state.permissions = null
    if (change === 'anonymous' || change === 'error') h.auth.state.status = change
    else {
      h.auth.state.account = { account_id: change === 'other' ? 9 : 1, role: change === 'member' ? 'member' : 'head' }
      h.auth.state.permissions = { head: change !== 'member' }; h.auth.state.status = 'authenticated'
    }
    assert.equal(m.state.target, null); assert.deepEqual(m.state.members, []); assert.equal(m.state.confirmation, null)
    hold.resolve(result(target(2, 'admin'))); assert.equal(await writing, false); assert.equal(m.state.target, null)
    if (change === 'error') { assert.equal(await m.refresh(), true); assert.equal(h.writes().length, 1) }
    m.dispose()
  })
}

test('外部context核实打断提交前核实，不发送写请求；能再次手动核对', async () => {
  const h = harness(), m = h.model; await m.select(2); m.ask()
  h.auth.check = async () => { h.auth.state.status = 'error'; h.auth.state.account = null; h.auth.state.permissions = null; return false }
  assert.equal(await m.confirm(), false); assert.equal(h.writes().length, 0); assert.equal(m.state.busy, false); m.dispose()
})

test('真实createAuth清账号/权限的过渡不误判失权；页面同步监听不重复核实', async () => {
  let contexts = 0
  const auth = createAuth(async () => { contexts++; return { account: { account_id: 1 }, permissions: { head: true } } }, () => {})
  await auth.check()
  const model = createAdministration(auth, async url => url === path ? { members: [target(2)], head: { account_id: 1, version: 1 } } : result(target(2)))
  const stop = watch(() => [auth.state.status, auth.state.account?.account_id, auth.state.permissions?.head], () => {
    if (auth.state.status === 'authenticated' && auth.state.permissions?.head && !model.state.busy && !model.state.verifying) void model.load()
  }, { flush: 'sync' })
  assert.equal(await model.select(2), true); assert.equal(contexts, 2); assert.equal(model.state.target.account_id, 2)
  stop(); model.dispose()
})

test('列表旧角色不覆盖其他已核实admin目标', async () => {
  const h = harness(), m = h.model
  h.rows.set(2, target(2, 'admin')); await m.select(2)
  h.rows.set(2, target(2)); await m.select(3)
  assert.equal(m.state.members.find(t => t.account_id === 2).role, 'admin'); m.dispose()
})

import { test } from 'node:test'
import assert from 'node:assert/strict'
import { watch } from 'vue'
import { createAuth } from '../src/auth.js'
import { createProfile, profilesPath } from '../src/member-profile.js'
import { ApiError } from '../src/api.js'

const identity = id => ({ account: { account_id: id }, permissions: { shared: true, management: true } })
const member = id => ({ account_id: id, login_name: `虚构成员${id}`, email: `fictional${id}@example.org`,
  verified_profile: { platform_account: `Platform${id}`, research_group: '明确虚构课题组', version: id } })
const gate = () => { let resolve; const promise = new Promise(r => { resolve = r }); return { promise, resolve } }
async function fixture() {
  const events = []
  let context = async () => identity(1)
  const auth = createAuth(async () => { events.push('context'); return context() }, () => {})
  await auth.check()
  const model = createProfile(auth, async path => {
    events.push(path)
    return path === profilesPath ? { members: [member(2), member(3)] } : member(Number(path.split('/').at(-1)))
  })
  await model.load(); await model.select(2); events.length = 0
  return { auth, model, events, context: fn => { context = fn } }
}

test('F01：选择前先context，等待期间同步清内容，核实后恢复列表及新目标版本', async () => {
  const x = await fixture(), pending = gate()
  x.context(() => pending.promise)
  const choosing = x.model.select(3)
  assert.deepEqual(x.events, ['context'])
  assert.equal(x.auth.state.status, 'checking')
  assert.deepEqual([...x.model.state.members], [])
  assert.equal(x.model.state.target, null)
  assert.equal(x.model.state.binding, null)
  assert.equal(x.model.state.draft.platform_account, '')
  pending.resolve(identity(1))
  assert.equal(await choosing, true)
  assert.deepEqual(x.events, ['context', profilesPath, profilesPath + '/3'])
  assert.equal(x.model.state.members.length, 2)
  assert.deepEqual({ ...x.model.state.binding }, { owner: 1, account: 3, version: 3 })
  x.model.dispose()
})

for (const outcome of ['network', 'reset', 'revoked', 'demoted', 'other-account']) {
  test(`F01：选择前核实${outcome}不发任何资料GET且清旧内容`, async () => {
    const x = await fixture()
    x.context(async () => {
      if (outcome === 'network') throw new ApiError('模拟核实故障', 'NETWORK_UNKNOWN')
      if (outcome === 'reset') throw new ApiError('使用新密码登录', 'SESSION_RESET')
      const value = identity(outcome === 'other-account' ? 9 : 1)
      if (outcome === 'revoked') { value.permissions = { shared: false, management: false }; value.identity_notice = 'membership_revoked' }
      if (outcome === 'demoted') { value.permissions.management = false; value.identity_notice = 'management_demoted' }
      return value
    })
    assert.equal(await x.model.select(3), false)
    assert.deepEqual(x.events, ['context'])
    assert.equal(x.model.state.members.length, 0)
    assert.equal(x.model.state.target, null)
    assert.equal(x.model.state.binding, null)
    assert.equal(x.model.state.draft.research_group, '')
    if (outcome === 'network') { assert.equal(x.auth.state.status, 'error'); assert.equal(x.auth.state.identityNotice, '') }
    if (outcome === 'reset') assert.equal(x.auth.state.identityNotice, 'session_reset')
    x.model.dispose()
  })
}

test('F01：核实被新的挂起打断，晚context不恢复资料、不发目标GET', async () => {
  const x = await fixture(), pending = gate()
  x.context(() => pending.promise)
  const choosing = x.model.select(3)
  x.auth.suspend(); pending.resolve(identity(1))
  assert.equal(await choosing, false)
  assert.deepEqual(x.events, ['context'])
  assert.equal(x.model.state.target, null)
  assert.equal(x.model.state.members.length, 0)
  x.model.dispose()
})

test('F01：页面同款同步监听不会因选择重核产生重复加载；仍可继续选择', async () => {
  const x = await fixture()
  const stop = watch(() => [x.auth.state.status, x.auth.state.account?.account_id, x.auth.state.permissions?.management], () => {
    if (x.auth.state.status === 'authenticated' && x.auth.state.permissions?.management && !x.model.state.busy) void x.model.resume()
  }, { flush: 'sync' })
  assert.equal(await x.model.select(3), true)
  assert.deepEqual(x.events, ['context', profilesPath, profilesPath + '/3'])
  x.events.length = 0
  assert.equal(await x.model.select(2), true)
  assert.deepEqual(x.events, ['context', profilesPath, profilesPath + '/2'])
  assert.equal(x.model.state.binding.version, 2)
  stop(); x.model.dispose()
})

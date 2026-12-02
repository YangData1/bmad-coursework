// Independent regression probe; imports current product models, changes no product files.
import assert from 'node:assert/strict'
import { writeFile } from 'node:fs/promises'
import { createAuth } from '../../../../frontend/src/auth.js'
import { createUsageRegistration, createEndRegistration } from '../../../../frontend/src/usage-registrations.js'
import { ApiError } from '../../../../frontend/src/api.js'
const now = '2026-12-02T12:00:00.000Z'
const item = { id: 7, account_id: 1, server_id: 3, estimate_kind: 'unknown', expected_end_at: null,
  updated_at: now, created_at: now, version: 1, ended_at: null, end_kind: null, change_note: '' }
const ended = { ...item, version: 2, ended_at: now, end_kind: 'self', end_reason: '本人结束', ended_by: 1 }
function gate() { let reject; const promise = new Promise((_a,b) => { reject=b }); return {promise,reject} }
const settle = () => new Promise(resolve => setImmediate(resolve))
const results = []
for (const phase of ['POST', 'GET']) {
  const pending = gate(); let posts=0, reads=0
  const auth = createAuth(async () => ({ account: { account_id: 1, login_name: '虚构独立评审' }, permissions: { shared: true } }), () => {})
  const usage = createUsageRegistration(auth, async path => {
    const target=Number(path.split('/').at(-1)); const row=target===3 ? item : null
    return {server: {id:target,name:'虚构目标'+target,enabled:true},registration:row,
      plans: row ? [{...row,platform_account:'虚构平台',research_group:'虚构课题组',email:'fictional@example.org',member_disabled:false}] : [],server_now:now}
  })
  const end = createEndRegistration(auth, usage, async (_path, options) => {
    if (options) { posts++; if (phase==='POST') return pending.promise; throw new ApiError('模拟丢响应','NETWORK_UNKNOWN') }
    reads++; return pending.promise
  })
  await auth.check(); await usage.load(3); await end.ask()
  let operation=end.confirm()
  if (phase==='GET') { await operation; operation=end.checkResult() }
  await settle()
  assert.ok(end.state.busy)
  await usage.load(4); await usage.load(3)
  assert.equal(end.state.context,null)
  pending.reject(new ApiError('模拟晚到网络失败','NETWORK_UNKNOWN'))
  await operation
  const observed = {phase,ready:usage.state.status,target:usage.state.target,registration:usage.state.registration.id,
    busy:end.state.busy,uncertain:end.state.uncertain,context:end.state.context,feedback:end.state.feedback,
    can_end:Boolean(end.canEnd.value),retry_check:await end.checkResult(),retry_ask:await end.ask(),posts,reads}
  assert.equal(observed.ready,'ready'); assert.equal(observed.uncertain,false)
  assert.equal(observed.context,null); assert.equal(observed.retry_check,false); assert.equal(observed.retry_ask,true); assert.equal(observed.can_end,true); assert.equal(observed.posts,1)
  results.push(observed)
  end.dispose(); usage.dispose()
}
await writeFile(new URL('./original-probe-recheck.json',import.meta.url),JSON.stringify({reproduced:false,repair_verified:true,results},null,2)+'\n')
console.log(JSON.stringify({reproduced:false,repair_verified:true,results},null,2))

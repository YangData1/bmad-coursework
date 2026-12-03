import { test } from 'node:test'
import assert from 'node:assert/strict'
import { reactive } from 'vue'
import { ApiError } from '../src/api.js'
import { createAuth } from '../src/auth.js'
import { createUsageRegistration, createEndRegistration, createUpdateRegistration, unknownResult } from '../src/usage-registrations.js'

const now = '2026-12-03T00:00:00.000Z'
const row = { id: 7, account_id: 1, server_id: 3, estimate_kind: 'at', expected_end_at: '2090-01-02T12:00:00.000Z',
  change_note: '', updated_at: now, created_at: now, version: 1, ended_at: null, end_kind: null }
const gate = () => { let resolve, reject; const promise = new Promise((a,b) => { resolve=a;reject=b });return { promise,resolve,reject } }
const settle = () => new Promise(resolve => setImmediate(resolve))
function setup({ suppliedAuth, mutate, readResult } = {}) {
  let stored = { ...row }, original = { ...row }, patches = [], gets = []
  const account = { account_id: 1, login_name: '虚构本人' }
  const auth = suppliedAuth || createAuth(async () => ({ account, permissions: { shared: true } }), () => {})
  const send = async (path, options) => {
    if (options) {
      patches.push({ path, ...options })
      if (mutate) return mutate(path, options)
      stored = { ...stored, ...options.body, version: stored.version + 1, updated_at: '2026-12-03T01:00:00Z' }
      delete stored.expected_version;original = { ...stored }
      return { registration: stored, server_now: now }
    }
    gets.push(path)
    if (path.startsWith('/api/registrations/')) return readResult ? readResult(path) : { registration: original, server_now: now }
    return { server: { id: Number(path.split('/').at(-1)), name: '虚构目标', enabled: true }, registration: stored,
      plans: stored ? [{ ...stored, platform_account: '虚构', research_group: '虚构课题组', email: 'test@example.org', member_disabled: false }] : [], server_now: now }
  }
  const usage = createUsageRegistration(auth, send), end = createEndRegistration(auth, usage, send), update = createUpdateRegistration(auth, usage, end, send)
  return { auth, usage, end, update, patches, gets, start: async () => { await auth.check();await usage.load(3) },
    set: value => { stored=value }, original: value => { original=value },
    dispose: () => { update.dispose();end.dispose();usage.dispose() } }
}

test('同页草稿与摘要分离，真实身份核实不换原版本，成功后重读共享', async () => {
  const s=setup();await s.start();assert.equal(s.update.state.base.id,7)
  s.update.state.date='2090-01-02T21:00';s.update.state.note='延期说明'
  assert.equal(s.update.noteRequired.value,true);assert.equal(s.usage.state.registration.version,1)
  assert.equal(await s.update.save(),true)
  assert.equal(s.patches[0].method,'PATCH');assert.equal(s.patches[0].body.expected_version,1)
  assert.equal(s.update.state.base.version,2);assert.equal(s.usage.state.plans[0].change_note,'延期说明')
  assert.equal(s.update.state.uncertain,false);s.dispose()
})

for (const [kind,date,required] of [['at','2090-01-02T21:00',true],['unknown','',true],['at','2090-01-02T18:00',false],['at','2090-01-02T20:00',false]]) {
  test(`动态说明具体原值→${kind}/${date}：${required}`,async()=>{
    const s=setup();await s.start();s.update.state.kind=kind;s.update.state.date=date
    assert.equal(s.update.noteRequired.value,required);s.dispose()
  })
}
test('unknown原值改具体或保留unknown不强制',async()=>{
  const s=setup();s.set({...row,estimate_kind:'unknown',expected_end_at:null});await s.start()
  s.update.state.date='2090-01-02T21:00';s.update.state.kind='at';assert.equal(s.update.noteRequired.value,false)
  s.update.state.kind='unknown';assert.equal(s.update.noteRequired.value,false);s.dispose()
})

test('背景重读不换草稿version；409后必须明确刷新再手动改',async()=>{
  const s=setup({mutate:async()=>{throw new ApiError('本次未保存，请刷新后再修改','VERSION_CONFLICT')}});await s.start()
  s.update.state.date='2090-01-02T19:00';s.set({...row,version:2,expected_end_at:'2090-01-02T10:00:00Z'})
  await s.usage.load();assert.equal(s.update.state.base.version,1)
  await s.update.save();assert.equal(s.patches[0].body.expected_version,1)
  assert.equal(s.update.state.conflict,true);assert.equal(s.update.state.date,'2090-01-02T19:00')
  assert.equal(await s.update.save(),false);await s.update.refresh()
  assert.equal(s.update.state.base.version,2);assert.equal(s.update.state.date,'2090-01-02T18:00:00.000')
  assert.equal(s.patches.length,1);s.dispose()
})

for (const code of ['VALIDATION_ERROR','CSRF_INVALID','DATABASE_BUSY','SERVER_DISABLED','REGISTRATION_ENDED','FORBIDDEN']) {
  test(`${code}拒绝不写摘要、不自动重放且保留允许输入`,async()=>{
    const s=setup({mutate:async()=>{throw new ApiError('本次未保存',code,null,{change_note:'说明错误'})}});await s.start()
    s.update.state.note='普通输入';await s.update.save()
    assert.equal(s.update.state.result,null);assert.equal(s.update.state.uncertain,false)
    assert.equal(s.patches.length,1);assert.equal(s.update.state.base.version,1)
    assert.equal(s.update.state.note,'普通输入');s.dispose()
  })
}

for (const terminal of [false,true]) test(`结果不明原ID核对terminal=${terminal}；当前新N不能替代R或反推历史`,async()=>{
  const s=setup({mutate:async()=>{throw new ApiError('中断','NETWORK_UNKNOWN')}});await s.start()
  await s.update.save();assert.equal(s.update.state.uncertain,true);assert.equal(s.update.state.feedback,unknownResult)
  assert.equal(s.end.canEnd.value,false);assert.equal(s.usage.canCreate.value,false);assert.equal(await s.update.save(),false)
  s.set({...row,id:8});s.original({...row,version:3,ended_at:terminal?now:null,end_kind:terminal?'self':null})
  await s.usage.load();assert.equal(s.update.state.context.id,7)
  assert.equal(await s.update.checkResult(),true);assert.equal(s.update.state.result.id,7)
  assert.equal(s.update.state.base.id,8);assert.equal(s.usage.state.registration.id,8)
  assert.match(s.update.state.feedback,/无法据此判定/);assert.equal(s.patches.length,1)
  assert.ok(s.gets.includes('/api/registrations/7'));s.dispose()
})

test('重复提交/结束互斥；进行中只有一次PATCH',async()=>{
  const pending=gate();const s=setup({mutate:()=>pending.promise});await s.start()
  const task=s.update.save();await settle()
  assert.equal(s.end.canEnd.value,false);assert.equal(await s.update.save(),false)
  pending.resolve({registration:{...row,version:2},server_now:now});await task
  assert.equal(s.patches.length,1);s.end.state.uncertain=true;assert.equal(s.update.canUpdate.value,false);s.dispose()
})

for (const operation of ['PATCH','GET']) for (const outcome of ['success','error']) for (const change of ['target-return','dispose','account','revoked','anonymous']) {
  test(`${operation}晚${outcome}遇${change}不回填孤立结果或阻塞新条`,async()=>{
    const pending=gate()
    let holding=true
    const auth={state:reactive({status:'authenticated',account:{account_id:1},permissions:{shared:true}}),async check(){return true}}
    const s=setup({suppliedAuth:auth,mutate:()=>operation==='PATCH'?pending.promise:Promise.reject(new ApiError('丢响应','NETWORK_UNKNOWN')),
      readResult:()=>holding?pending.promise:Promise.resolve({registration:{...row,version:2},server_now:now})})
    await s.start();let task=s.update.save();await settle()
    if(operation==='GET'){await task;task=s.update.checkResult();await settle()}
    if(change==='target-return'){
      s.set(null);await s.usage.load(4);s.set({...row,id:8});await s.usage.load(3)
    }else if(change==='dispose')s.dispose()
    else if(change==='account')auth.state.account={account_id:2}
    else if(change==='revoked')auth.state.permissions.shared=false
    else auth.state.status='anonymous'
    if(outcome==='success')pending.resolve({registration:{...row,version:2},server_now:now})
    else pending.reject(new ApiError('晚失败','NETWORK_UNKNOWN'))
    await task
    holding=false
    assert.equal(s.update.state.result,null);assert.equal(s.update.state.busy,false)
    if(change==='target-return'){
      // 回到原目标时须保留原R的未确认信息；切走不等于原PATCH取消或已知结果。
      assert.equal(s.update.state.context.id,7);assert.equal(s.update.state.uncertain,true)
      assert.equal(s.usage.state.registration.id,8)
      assert.equal(await s.update.checkResult(),true)
      assert.equal(s.update.state.result.id,7);assert.equal(s.update.state.base.id,8)
      assert.equal(s.update.canUpdate.value,true);assert.equal(s.end.canEnd.value,true)
    }else{assert.equal(s.update.state.context,null);assert.equal(s.update.state.uncertain,false)}
    s.dispose()
  })
}

test('生命周期身份核实打断PATCH，保留原ID未知与可核对入口',async()=>{
  const pending=gate();const s=setup({mutate:()=>pending.promise});await s.start();const task=s.update.save();await settle()
  await s.auth.check();pending.resolve({registration:{...row,version:2},server_now:now});await task
  assert.equal(s.update.state.uncertain,true);assert.equal(s.update.state.context.id,7);assert.equal(s.update.state.result,null)
  assert.equal(await s.update.checkResult(),true);assert.equal(s.patches.length,1);s.dispose()
})

for (const malformed of [{...row,id:99},{...row,version:0},{...row,ended_at:undefined},{...row,expected_end_at:'bad'},{...row,change_note:null}]) {
  test(`核对畸形响应不假成功 ${JSON.stringify(malformed)}`,async()=>{
    const s=setup({mutate:async()=>{throw new ApiError('丢响应','NETWORK_UNKNOWN')},readResult:async()=>({registration:malformed,server_now:now})});await s.start()
    await s.update.save();await s.update.checkResult();assert.equal(s.update.state.uncertain,true);assert.equal(s.update.state.result,null);s.dispose()
  })
}

test('身份核实网络失败不冒称撤销，失败后草稿和原版本保留',async()=>{
  let fail=false;const auth=createAuth(async()=>{if(fail)throw new ApiError('网络','NETWORK_UNKNOWN');return{account:{account_id:1},permissions:{shared:true}}},()=>{})
  const s=setup({suppliedAuth:auth});await s.start();s.update.state.note='草稿';fail=true
  assert.equal(await s.update.save(),false);assert.equal(s.patches.length,0);assert.equal(auth.state.status,'error')
  assert.equal(s.update.state.note,'草稿');assert.equal(s.update.state.base.version,1);s.dispose()
})

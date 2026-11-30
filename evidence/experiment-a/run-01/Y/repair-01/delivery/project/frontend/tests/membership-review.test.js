import { test } from 'node:test'
import assert from 'node:assert/strict'
import { createReview, reviewPath, validateReview } from '../src/membership-review.js'
import { ApiError } from '../src/api.js'
import { reactive, watch } from 'vue'

const target = (id=2,status='pending',version=1) => ({ account:{account_id:id,membership_status:status==='approved'?'active':'none'}, application:{status,version,reason:status==='rejected'?'虚构原因':null},verified_profile:status==='approved'?{platform_account:'真实核对X'}:null })
const deferred = () => { let resolve; const promise = new Promise(r=>{resolve=r}); return {promise,resolve} }
const failure = code => Promise.reject(new ApiError('受控失败',code))
function setup(send) {
  const auth = {state:{status:'authenticated',account:{account_id:1},permissions:{management:true}},async check(){return true}}
  return {auth,model:createReview(auth,send)}
}
const listing = {applications:[{account_id:2},{account_id:3}]}

test('审核必选，未通过原因不可全空白；长原因与用户文本不截断',()=>{
  assert.deepEqual(validateReview({decision:'',reason:''}),{decision:'请选择通过或未通过。'})
  assert.ok(validateReview({decision:'rejected',reason:'\u3000 \n'}).reason)
  assert.deepEqual(validateReview({decision:'approved',reason:''}),{})
  assert.deepEqual(validateReview({decision:'rejected',reason:'<script>'+ '长'.repeat(10000)}),{})
})

test('列表加载、失败与空分开；手动重试恢复',async()=>{
  const gate=deferred(); let broken=false
  const {model}=setup(()=>broken?failure('DATABASE_UNAVAILABLE'):gate.promise)
  const pending=model.load(); assert.equal(model.state.listStatus,'loading')
  gate.resolve({applications:[]}); await pending
  assert.equal(model.state.listStatus,'ready'); assert.deepEqual(model.state.applications,[])
  broken=true; await model.load(); assert.equal(model.state.listStatus,'error')
  broken=false; await model.retry(); assert.equal(model.state.listStatus,'ready'); assert.equal(model.state.listError,'')
})

for(const decision of ['approved','rejected']) test(`当前目标${decision}：提交前核实、版本不变、只一次POST和明确结果`,async()=>{
  const gate=deferred(), calls=[]
  const {auth,model}=setup((url,o)=>{calls.push([url,o]);return o?gate.promise:Promise.resolve(url===reviewPath?listing:target())})
  await model.load(); await model.select(2)
  model.state.draft={decision,reason:decision==='rejected'?'原因':''}
  auth.check=async()=>{auth.state.status='checking';model.conceal();auth.state.status='authenticated';return true}
  const pending=model.submit(); await Promise.resolve()
  assert.equal(await model.submit(),false)
  gate.resolve(target(2,decision,2)); assert.equal(await pending,true)
  const writes=calls.filter(([,o])=>o)
  assert.equal(writes.length,1); assert.equal(writes[0][0],reviewPath+'/2/review')
  assert.deepEqual(writes[0][1].body,{decision,reason:decision==='rejected'?'原因':'',expected_version:1})
  assert.equal(model.state.target.application.status,decision); assert.ok(model.state.notice.includes('已保存'))
})

for(const code of ['VALIDATION_ERROR','CSRF_INVALID','APPLICATION_VERSION_CONFLICT','APPLICATION_STATE_CONFLICT','PLATFORM_ACCOUNT_LINKED','DATABASE_BUSY','REVIEW_CONFLICT']) {
  test(`拒绝${code}保持普通输入，核对前不能重提`,async()=>{
    let writes=0
    const {model}=setup((url,o)=>{if(o){writes++;return failure(code)}return Promise.resolve(url===reviewPath?listing:target())})
    await model.load();await model.select(2);model.state.draft={decision:'rejected',reason:'保留供核对'}
    await model.submit();assert.equal(writes,1);assert.equal(model.state.uncertain,false)
    assert.equal(model.state.target,null);assert.equal(model.state.draft.reason,'保留供核对')
    assert.equal(await model.submit(),false);assert.equal(writes,1)
    await model.retry();assert.equal(model.state.target.application.status,'pending')
  })
}

test('结果不明先GET目标申请/资格/profile，不自动重放或把当前状态认定本次成功',async()=>{
  let writes=0,current=target()
  const {model}=setup((url,o)=>{if(o){writes++;current=target(2,'approved',2);return failure('NETWORK_UNKNOWN')}return Promise.resolve(url===reviewPath?listing:current)})
  await model.load();await model.select(2);model.state.draft={decision:'approved',reason:''}
  assert.equal(await model.submit(),false);assert.equal(model.state.uncertain,true);assert.equal(model.state.target,null)
  assert.equal(await model.submit(),false);await model.retry()
  assert.equal(writes,1);assert.equal(model.state.target.account.membership_status,'active')
  assert.ok(model.state.target.verified_profile);assert.ok(model.state.notice.includes('暂未确认刚才请求'))
})

test('目标A晚响应不覆盖B；清空前一目标原因/选择',async()=>{
  const old=deferred()
  const {model}=setup(url=>url===reviewPath?Promise.resolve(listing):url.endsWith('/2')?old.promise:Promise.resolve(target(3)))
  await model.load();const a=model.select(2)
  model.state.draft={decision:'rejected',reason:'A私有原因'}
  await model.select(3);old.resolve(target(2,'rejected'));await a
  assert.equal(model.state.target.account.account_id,3);assert.equal(model.state.draft.reason,'')
})

for(const change of ['demotion','account','anonymous','error','dispose']) test(`失权/身份变化${change}后旧列表、详情和审核响应不得回填`,async()=>{
  const old=deferred();let late=false
  const {auth,model}=setup((url,o)=>o||late?old.promise:Promise.resolve(url===reviewPath?listing:target()))
  await model.load();await model.select(2);model.state.draft={decision:'approved',reason:''}
  const write=model.submit();await Promise.resolve();late=true
  if(change==='demotion')auth.state.permissions.management=false
  else if(change==='account')auth.state.account.account_id=99
  else if(change==='dispose')model.dispose()
  else auth.state.status=change==='anonymous'?'anonymous':'error'
  model.conceal();old.resolve(target(2,'approved',2));await write
  assert.equal(model.state.target,null);assert.deepEqual(model.state.applications,[]);assert.equal(model.state.notice,'')
})

test('读取失败保留可重试入口，无详情不开放提交；普通成员不发管理读取',async()=>{
  let calls=0
  const {auth,model}=setup(url=>{calls++;return url===reviewPath?Promise.resolve(listing):failure('DATABASE_BUSY')})
  await model.load();await model.select(2);assert.equal(model.state.status,'error');assert.equal(model.state.target,null)
  assert.equal(await model.submit(),false)
  auth.state.permissions.management=false;model.conceal();const before=calls
  await model.load();await model.select(2);assert.equal(calls,before)
})

test('真实响应式身份清空顺序：审核前context核实不丢目标，仍只提交原版本一次',async()=>{
  let writes=0
  const auth={state:reactive({status:'authenticated',account:{account_id:1},permissions:{management:true}}),async check(){
    auth.state.account=null;auth.state.permissions=null;auth.state.status='checking'
    await Promise.resolve()
    auth.state.account={account_id:1};auth.state.permissions={management:true};auth.state.status='authenticated'
    return true
  }}
  const model=createReview(auth,async(url,options)=>{
    if(options){writes++;assert.equal(options.body.expected_version,1);return target(2,'approved',2)}
    return url===reviewPath?listing:target()
  })
  await model.load();await model.select(2)
  const stop=watch(()=>[auth.state.status,auth.state.account?.account_id,auth.state.permissions?.management],()=>{
    if(auth.state.status==='authenticated'&&auth.state.permissions?.management){if(!model.state.busy)void model.load()}
    else model.conceal()
  },{flush:'sync'})
  model.state.draft={decision:'approved',reason:''}
  try{assert.equal(await model.submit(),true);assert.equal(writes,1);assert.equal(model.state.selected,2);assert.equal(model.state.target.application.status,'approved')}
  finally{stop();model.dispose()}
})

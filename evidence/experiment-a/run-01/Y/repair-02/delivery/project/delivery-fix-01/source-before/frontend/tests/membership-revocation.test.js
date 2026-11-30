import { test } from 'node:test'
import assert from 'node:assert/strict'
import { reactive } from 'vue'
import { createRevocation, membersPath } from '../src/membership-revocation.js'
import { createAuth } from '../src/auth.js'
import { ApiError } from '../src/api.js'

const identity = { account: { account_id: 1 }, permissions: { management: true, shared: true } }
const member = (id=2,status='active',role='member') => ({ account_id:id,login_name:'虚构成员'+id,email:'fictional@example.org',membership_status:status,role,verified_profile:{platform_account:'P'+id,research_group:'虚构组'} })
const gate = () => { let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b});return {promise,resolve,reject} }
async function setup(handler, actualAuth=false) {
  let current=member();const calls=[]
  const auth=actualAuth ? createAuth(async()=>structuredClone(identity),()=>{}) : {state:reactive({status:'authenticated',...structuredClone(identity)}),async check(){return true}}
  if(actualAuth)await auth.check()
  const send=async(path,options={})=>{
    calls.push({path,...options})
    if(handler)return handler(path,options)
    if(options.method==='POST'){current=member(2,'revoked');return current}
    return path===membersPath?{members:[current,member(3)]}:current
  }
  const model=createRevocation(auth,send);await model.load();await model.select(2)
  return {auth,model,calls}
}

test('同页选人/确认/取消；无强制原因，只有确认发POST',async()=>{
  const {model,calls}=await setup()
  assert.equal(model.state.target.account_id,2)
  assert.equal(await model.ask(),true);assert.equal(model.state.confirmation.account_id,2)
  model.cancel();assert.equal(model.state.confirmation,null);assert.equal(calls.filter(c=>c.method==='POST').length,0)
  await model.ask();assert.equal(await model.confirm(),true)
  assert.deepEqual(calls.find(c=>c.method==='POST'),{path:membersPath+'/2/revoke',method:'POST',body:{}})
  assert.equal(model.state.target.membership_status,'revoked');assert.match(model.state.notice,/原账号/)
  assert.equal(await model.ask(),false);model.dispose()
})

test('真实createAuth核实先清空资料，恢复后仍绑定原目标完成确认',async()=>{
  const {model}=await setup(null,true)
  assert.equal(await model.ask(),true);assert.equal(model.state.confirmation.account_id,2)
  assert.ok(model.state.members.length>0, '身份核实后重新读取可选成员，取消后仍能换目标')
  assert.equal(await model.confirm(),true);assert.equal(model.state.target.membership_status,'revoked');model.dispose()
})

test('旧列表晚失败不覆盖新目标及成功状态',async()=>{
  let hold=false;const old=gate()
  const {model}=await setup(path=>path===membersPath?(hold?old.promise:{members:[member(),member(3)]}):member(Number(path.split('/').at(-1))))
  hold=true;const loading=model.load();await model.select(3)
  old.reject(new ApiError('旧列表失败','NETWORK_UNKNOWN'));await loading
  assert.equal(model.state.target.account_id,3);assert.equal(model.state.status,'ready');model.dispose()
})

for(const [status,role] of [['revoked','member'],['active','admin'],['active','head'],['none','member']])test(`当前${status}/${role}不弹撤销确认`,async()=>{
  const {model,calls}=await setup(path=>path===membersPath?{members:[member(2,status,role)]}:member(2,status,role))
  assert.equal(await model.ask(),false);assert.equal(await model.confirm(),false);assert.equal(calls.filter(c=>c.method==='POST').length,0);model.dispose()
})

test('打开确认后重新选人清确认，不能将旧确认提交到新对象',async()=>{
  const {model,calls}=await setup(path=>path===membersPath?{members:[member(),member(3)]}:member(Number(path.split('/').at(-1))))
  await model.ask();await model.select(3);assert.equal(model.state.confirmation,null)
  assert.equal(await model.confirm(),false);assert.equal(calls.filter(c=>c.method==='POST').length,0);model.dispose()
})

test('处理中防双提交；失权/核实失败先清内容，不产生撤销假提醒',async()=>{
  const {auth,model,calls}=await setup();const pending=gate()
  auth.check=async()=>{auth.state.status='checking';return pending.promise}
  const ask=model.ask();assert.equal(model.state.target,null);assert.equal(model.state.members.length,0)
  assert.equal(await model.ask(),false);assert.equal(await model.confirm(),false)
  auth.state.status='error';pending.resolve(false);await ask
  assert.equal(model.state.confirmation,null);assert.equal(calls.filter(c=>c.method==='POST').length,0);model.dispose()
})

for(const change of ['checking','anonymous','lost','account','dispose'])test(`身份${change}清当前目标与晚响应`,async()=>{
  let pending=null
  const {auth,model}=await setup(path=>path===membersPath?{members:[member()]}:pending?pending.promise:member())
  pending=gate();const old=model.select(3)
  if(change==='lost')auth.state.permissions.management=false
  else if(change==='account')auth.state.account={account_id:8}
  else if(change==='dispose')model.dispose()
  else auth.state.status=change
  assert.equal(model.state.target,null);assert.equal(model.state.confirmation,null)
  pending.resolve(member(3));await old;assert.equal(model.state.target,null);model.dispose()
})

test('晚到的旧成员详情不覆盖新目标，旧错误亦不覆盖',async()=>{
  for(const fail of [false,true]){
    let pending=null
    const {model}=await setup(path=>path===membersPath?{members:[member(),member(3)]}:path.endsWith('/2')&&pending?pending.promise:member(Number(path.split('/').at(-1))))
    pending=gate();const old=model.select(2);await model.select(3)
    if(fail)pending.reject(new ApiError('旧错误','NETWORK_UNKNOWN'));else pending.resolve(member(2))
    await old;assert.equal(model.state.target.account_id,3);assert.equal(model.state.error,'');model.dispose()
  }
})

test('响应丢失先核对现状，不重放；GET恢复后当前revoked不可再次弹确认',async()=>{
  let saved=false
  const {model,calls}=await setup((path,options)=>{
    if(options.method==='POST'){saved=true;throw new ApiError('丢响应','NETWORK_UNKNOWN')}
    return path===membersPath?{members:[member(2,saved?'revoked':'active')]}:member(2,saved?'revoked':'active')
  })
  await model.ask();assert.equal(await model.confirm(),false);assert.equal(model.state.uncertain,true)
  assert.equal(await model.confirm(),false);assert.equal(await model.ask(),false)
  assert.equal(await model.refresh(),true);assert.equal(model.state.uncertain,false)
  assert.equal(model.state.target.membership_status,'revoked');assert.match(model.state.notice,/不会自动重放/)
  assert.equal(calls.filter(c=>c.method==='POST').length,1);model.dispose()
})

for(const code of ['DATABASE_BUSY','MANAGEMENT_TARGET_PROTECTED','MEMBERSHIP_STATE_CONFLICT'])test(`确定拒绝${code}可主动核对后重新决定，不自动提交`,async()=>{
  const {model,calls}=await setup((path,options)=>{
    if(options.method==='POST')throw new ApiError('本次未保存，请核对',''+code)
    return path===membersPath?{members:[member()]}:member()
  })
  await model.ask();await model.confirm();assert.equal(model.state.uncertain,false);assert.match(model.state.error,/未保存/)
  await model.refresh();assert.equal(calls.filter(c=>c.method==='POST').length,1);assert.equal(model.state.target.account_id,2);model.dispose()
})

test('有权空列表与读取失败区分，目标角色在打开确认前变化则不提交',async()=>{
  let mode='normal'
  const {model,calls}=await setup(path=>{
    if(mode==='failure')throw new ApiError('故障','DATABASE_UNAVAILABLE')
    if(path===membersPath)return {members:mode==='empty'?[]:[member()]}
    return member(2,'active',mode==='admin'?'admin':'member')
  })
  mode='admin';assert.equal(await model.ask(),false);assert.equal(model.state.target.role,'admin')
  mode='failure';assert.equal(await model.refresh(),false);assert.equal(model.state.listStatus,'error')
  mode='empty';await model.select(999);model.state.selected=null;await model.refresh()
  assert.equal(model.state.listStatus,'ready');assert.deepEqual(model.state.members,[])
  assert.equal(calls.filter(c=>c.method==='POST').length,0);model.dispose()
})

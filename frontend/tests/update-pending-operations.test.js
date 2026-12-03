import { test } from 'node:test'
import assert from 'node:assert/strict'
import { reactive } from 'vue'
import { ApiError } from '../src/api.js'
import { createUsageRegistration, createEndRegistration, createUpdateRegistration } from '../src/usage-registrations.js'

const now='2026-12-03T01:00:00.000Z'
const row=(id,sid)=>({id,account_id:1,server_id:sid,estimate_kind:'unknown',expected_end_at:null,change_note:'',version:1,created_at:now,updated_at:now,ended_at:null,end_kind:null})
const gate=()=>{let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b});return{promise,resolve,reject}}
const settle=()=>new Promise(resolve=>setImmediate(resolve))
function setup(phase,destination='existing') {
  const old=gate(),next=gate(),checks=gate();let holdNext=false,holdCheck=false,patches=0
  const records=new Map([[3,row(7,3)],[4,destination==='existing'?row(8,4):null]])
  const auth={state:reactive({status:'authenticated',account:{account_id:1},permissions:{shared:true}}),async check(){return true}}
  const calls=[]
  const send=async(path,options)=>{
    calls.push({path,method:options?.method||'GET'})
    if(options?.method==='PATCH'){
      patches++
      if(path==='/api/registrations/7'){
        if(phase==='GET')throw new ApiError('原PATCH丢响应','NETWORK_UNKNOWN')
        return old.promise
      }
      if(holdNext)return next.promise
      return{registration:{...row(8,4),version:2},server_now:now}
    }
    if(path==='/api/registrations/7')return holdCheck?checks.promise:old.promise
    const sid=Number(path.split('/').at(-1)),registration=records.get(sid)||null
    return{server:{id:sid,name:'虚构目标',enabled:true},registration,server_now:now,
      plans:registration?[{...registration,platform_account:'虚构',research_group:'虚构组',email:'fictional@example.org',member_disabled:false}]:[]}
  }
  const usage=createUsageRegistration(auth,send),end=createEndRegistration(auth,usage,send),update=createUpdateRegistration(auth,usage,end,send)
  return{auth,usage,end,update,old,next,checks,records,calls,holdNext:()=>{holdNext=true},holdCheck:()=>{holdCheck=true},patches:()=>patches,
    async start(){await usage.load(3);let task=update.save();await settle();if(phase==='GET'){await task;task=update.checkResult();await settle()}return{task}},
    dispose(){update.dispose();end.dispose();usage.dispose()}}
}

for(const phase of ['PATCH','GET'])for(const destination of ['existing','empty'])test(`R25-01 ${phase}持续悬挂，${destination}新目标独立可操作/核对`,async()=>{
  const s=setup(phase,destination);const{task}=await s.start();await s.usage.load(4)
  assert.equal(s.update.state.busy,false);assert.equal(s.usage.state.updating,false)
  if(destination==='existing'){assert.equal(Boolean(s.update.canUpdate.value),true);assert.equal(Boolean(s.end.canEnd.value),true)}
  else assert.equal(s.usage.canCreate.value,true)
  assert.equal(await s.update.refresh(),true,'原请求仍悬挂，新目标能核对')
  s.old.resolve({registration:{...row(7,3),version:2},server_now:now});await task
  assert.equal(s.update.state.context,null);assert.equal(s.update.state.uncertain,false);s.dispose()
})

for(const phase of ['PATCH','GET'])for(const outcome of ['success','error'])test(`R25-01 ${phase}旧${outcome}/finally不解除T新PATCH忙碌`,async()=>{
  const s=setup(phase);const{task}=await s.start();await s.usage.load(4);s.holdNext()
  const nextTask=s.update.save();await settle();assert.equal(s.update.state.busy,true);assert.equal(s.update.state.context.id,8)
  if(outcome==='success')s.old.resolve({registration:{...row(7,3),version:2},server_now:now})
  else s.old.reject(new ApiError('旧异常','NETWORK_UNKNOWN'))
  await task
  assert.equal(s.update.state.busy,true);assert.equal(s.usage.state.updating,true);assert.equal(s.update.state.context.id,8)
  assert.equal(s.update.state.feedback,'暂未确认提交结果，请先核对已保存结果，再决定是否重试')
  assert.equal(await s.update.save(),false);assert.equal(s.patches(),2)
  s.records.set(4,{...row(8,4),version:2});s.next.resolve({registration:{...row(8,4),version:2},server_now:now});await nextTask
  assert.equal(s.update.state.busy,false);assert.equal(s.update.state.result.id,8);s.dispose()
})

for(const phase of ['PATCH','GET'])for(const outcome of ['success','error'])test(`R25-01 ${phase}切回S记原R；新原IDGET仍悬挂时旧${outcome}不得清busy`,async()=>{
  const s=setup(phase);const{task}=await s.start();await s.usage.load(4)
  // 原R可能已被真实结束，新N已出现：不能用N代替原R核对。
  s.records.set(3,row(9,3));await s.usage.load(3)
  assert.equal(s.update.state.uncertain,true);assert.equal(s.update.state.context.id,7)
  assert.equal(s.update.state.busy,false);assert.equal(await s.update.save(),false)
  s.holdCheck();const checking=s.update.checkResult();await settle();assert.equal(s.update.state.busy,true)
  if(outcome==='success')s.old.resolve({registration:{...row(7,3),version:2},server_now:now})
  else s.old.reject(new ApiError('旧异常','NETWORK_UNKNOWN'))
  await task;assert.equal(s.update.state.busy,true);assert.equal(s.update.state.uncertain,true)
  s.checks.resolve({registration:{...row(7,3),version:3,ended_at:now,end_kind:'self'},server_now:now});await checking
  assert.equal(s.update.state.result.id,7);assert.equal(s.update.state.base.id,9);assert.equal(s.update.state.busy,false)
  assert.equal(Boolean(s.update.canUpdate.value),true);assert.match(s.update.state.feedback,/无法据此判定/)
  assert.equal(s.patches(),1);s.dispose()
})

for(const phase of ['PATCH','GET'])test(`R25-01 ${phase}可切走返回多次；失权清除内存未确认ID`,async()=>{
  const s=setup(phase);const{task}=await s.start()
  for(let i=0;i<2;i++){
    await s.usage.load(4);assert.equal(s.update.state.busy,false);assert.equal(Boolean(s.end.canEnd.value),true)
    await s.usage.load(3);assert.equal(s.update.state.context.id,7);assert.equal(s.update.state.uncertain,true)
  }
  s.auth.state.permissions.shared=false
  assert.equal(s.update.state.context,null);assert.equal(s.update.state.base,null);assert.equal(s.update.state.busy,false)
  s.auth.state.permissions.shared=true;await s.usage.load(4);await s.usage.load(3)
  assert.equal(s.update.state.uncertain,false);assert.equal(s.update.state.context,null)
  s.old.reject(new ApiError('晚失败','NETWORK_UNKNOWN'));await task
  assert.equal(s.update.state.context,null);s.dispose()
})

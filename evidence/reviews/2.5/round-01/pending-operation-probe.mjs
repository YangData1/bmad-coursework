import { test } from 'node:test'
import assert from 'node:assert/strict'
import { reactive } from '../../../../frontend/node_modules/vue/index.mjs'
import { ApiError } from '../../../../frontend/src/api.js'
import { createUsageRegistration, createEndRegistration, createUpdateRegistration } from '../../../../frontend/src/usage-registrations.js'

const now='2026-12-03T01:00:00.000Z'
const row=(id,sid)=>({id,account_id:1,server_id:sid,estimate_kind:'unknown',expected_end_at:null,change_note:'',version:1,created_at:now,updated_at:now,ended_at:null,end_kind:null})
const settle=()=>new Promise(resolve=>setImmediate(resolve))

for(const phase of ['PATCH','GET'])for(const destination of ['existing','empty']){
  test(`${phase}尚未返回时切换目标：${destination}应可独立操作`,async()=>{
    let release,held=false
    const pending=new Promise(resolve=>release=resolve)
    const auth={state:reactive({status:'authenticated',account:{account_id:1},permissions:{shared:true}}),async check(){return true}}
    const send=async(path,options)=>{
      if(options?.method==='PATCH'){
        if(phase==='GET')throw new ApiError('模拟丢失PATCH响应','NETWORK_UNKNOWN')
        held=true;return pending
      }
      if(path==='/api/registrations/7'){held=true;return pending}
      const sid=Number(path.split('/').at(-1)),registration=sid===3?row(7,3):destination==='existing'?row(8,sid):null
      return {server:{id:sid,name:'明确虚构目标',enabled:true},registration,server_now:now,
        plans:registration?[{...registration,platform_account:'虚构',research_group:'虚构组',email:'fictional@example.org',member_disabled:false}]:[]}
    }
    const usage=createUsageRegistration(auth,send),ending=createEndRegistration(auth,usage,send),update=createUpdateRegistration(auth,usage,ending,send)
    await usage.load(3)
    let task=update.save();await settle()
    if(phase==='GET'){await task;task=update.checkResult();await settle()}
    assert.equal(held,true)
    await usage.load(4)
    const snapshot={phase,destination,target:usage.state.target,status:usage.state.status,context:update.state.context,
      busy:update.state.busy,updating:usage.state.updating,base:update.state.base,registration:usage.state.registration?.id,
      canCreate:usage.canCreate.value,canEnd:Boolean(ending.canEnd.value),canUpdate:Boolean(update.canUpdate.value)}
    console.log('PENDING_TARGET '+JSON.stringify(snapshot))
    const usable=destination==='empty'?snapshot.canCreate:snapshot.canEnd&&snapshot.canUpdate
    // Settle only after observing the independent target. Existing tests settle before asserting usability.
    release({registration:{...row(7,3),version:2},server_now:now});await task
    const recovered=destination==='empty'?usage.canCreate.value:ending.canEnd.value&&update.canUpdate.value
    console.log('AFTER_OLD_RESPONSE '+JSON.stringify({phase,destination,recovered:Boolean(recovered)}))
    update.dispose();ending.dispose();usage.dispose()
    assert.equal(usable,true,'旧目标请求尚未返回，新目标已ready，却被旧busy禁用')
  })
}

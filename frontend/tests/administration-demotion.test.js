import test from 'node:test'
import assert from 'node:assert/strict'
import { createAuth } from '../src/auth.js'
import { createAdministration,administratorsPath as path } from '../src/administration.js'
import { ApiError } from '../src/api.js'
const deferred=()=>{let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b});return {resolve,reject,promise}}
const tick=()=>new Promise(r=>setImmediate(r))
const target=(id=2,role='admin',seq=0)=>({account_id:id,login_name:`虚构${id}`,role,management_role:role,membership_status:'active',revocation_seq:0,demotion_seq:seq})
const result=t=>({target:t,head:{account_id:1,version:1}})
function harness(){
  let role='head',behavior;const calls=[],rows=new Map([[2,target()],[3,target(3)]])
  const auth=createAuth(async()=>({account:{account_id:1,role},permissions:{head:role==='head',management:role==='head',shared:true}}),()=>{})
  const send=async(url,o={})=>{calls.push([url,o]);if(behavior){const r=behavior(url,o);if(r!==undefined)return r}
    if(url===path)return {members:[...rows.values()],head:{account_id:1,version:1}}
    const id=Number(url.split('/')[4]);if(o.method==='POST')rows.set(id,target(id,'member',rows.get(id).demotion_seq+1));return result({...rows.get(id)})}
  const model=createAdministration(auth,send)
  return {model,auth,rows,calls,async start(){await auth.check();await model.select(2)},behavior(f){behavior=f},role(r){role=r},writes:()=>calls.filter(([,o])=>o.method==='POST')}
}
test('真实auth模型下确认/取消、五字段旧快照、只提交一次降级',async()=>{
  const h=harness();await h.start();assert.equal(h.model.demotable(),true)
  assert.equal(h.model.ask('demote'),true);h.model.cancel();assert.equal(h.writes().length,0)
  h.model.ask('demote');const writing=h.model.confirm();assert.equal(await h.model.confirm(),false);assert.equal(await writing,true)
  assert.equal(h.writes()[0][0],path+'/2/demote')
  assert.deepEqual(h.writes()[0][1].body,{expected_head_version:1,expected_revocation_seq:0,expected_demotion_seq:0,expected_membership_status:'active',expected_management_role:'admin'})
  assert.equal(h.model.state.target.demotion_seq,1);assert.equal(h.model.state.target.role,'member');assert.match(h.model.state.message,/原登录/);h.model.dispose()
})
for(const code of ['TARGET_STATE_CONFLICT','DEMOTION_CONFLICT','DATABASE_BUSY','NETWORK_UNKNOWN'])test(`降级${code}须原ID核对后重新确认，不自动重放`,async()=>{
  const h=harness();await h.start();h.model.ask('demote');h.behavior((url,o)=>{if(o.method==='POST')throw new ApiError('明确或未知',code)})
  assert.equal(await h.model.confirm(),false);assert.equal(h.model.state.feedback,code==='NETWORK_UNKNOWN'?'unknown':'error')
  assert.equal(h.model.ask('demote'),false);await h.model.refresh();assert.equal(h.writes().length,1);h.model.dispose()
})
for(const fail of [false,true])test(`悬挂降级晚${fail?'失败':'成功'}不覆盖新目标/不结束新读取`,async()=>{
  const h=harness(),hold=deferred();await h.start();h.model.ask('demote');h.behavior((url,o)=>o.method==='POST'?hold.promise:undefined)
  const writing=h.model.confirm();await tick();h.rows.set(2,target(2,'member',1));await h.model.refresh();await h.model.select(3)
  if(fail)hold.reject(new ApiError('晚失败','NETWORK_UNKNOWN'));else hold.resolve(result(target(2,'member',1)))
  assert.equal(await writing,false);assert.equal(h.model.state.target.account_id,3);assert.equal(h.model.state.busy,false);assert.equal(h.writes().length,1);h.model.dispose()
})
test('新核实失head时清管理内容，旧降级结果不可恢复；网络失败不假报降级',async()=>{
  const h=harness(),hold=deferred();await h.start();h.model.ask('demote');h.behavior((url,o)=>o.method==='POST'?hold.promise:undefined)
  const writing=h.model.confirm();await tick();h.role('member');await h.auth.check();assert.equal(h.model.state.target,null)
  hold.resolve(result(target(2,'member',1)));assert.equal(await writing,false);assert.equal(h.model.state.members.length,0);h.model.dispose()
})

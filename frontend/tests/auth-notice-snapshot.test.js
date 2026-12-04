import test from 'node:test'
import assert from 'node:assert/strict'
import { createAuth } from '../src/auth.js'
import { ApiError } from '../src/api.js'
const deferred=()=>{let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b});return {resolve,reject,promise}}
const identity=(role='member',notice='',snapshot='')=>({account:{account_id:2,role},permissions:{shared:true,management:role==='admin'},identity_notice:notice,identity_notice_snapshot:snapshot})

test('只确认所见快照，晚ack不清掉新context观察到的第二次提醒',async()=>{
  const hold=deferred(),calls=[];let current=identity('member','management_demoted','signed-1')
  const a=createAuth(async(url,o)=>{calls.push([url,o]);return o?hold.promise:current},()=>{})
  await a.check();const ack=a.acknowledge();assert.equal(await a.acknowledge(),false)
  current=identity('member','management_demoted','signed-2');await a.check()
  hold.resolve(identity());assert.equal(await ack,false)
  assert.equal(a.state.noticeSnapshot,'signed-2');assert.equal(a.state.identityNotice,'management_demoted')
  assert.deepEqual(calls.find(([,o])=>o)[1].body,{notice_snapshot:'signed-1'})
})
for(const outcome of ['admin','revoked','reset','network'])test(`ack后再核对当前${outcome}，不采纳过时ack身份`,async()=>{
  let current=identity('member','management_demoted','signed-1'),writes=0
  const a=createAuth(async(url,o)=>{
    if(o){writes++;if(outcome==='admin')current=identity('admin');else if(outcome==='revoked')current=identity('member','membership_revoked','revocation-1');else current=outcome;return identity()}
    if(typeof current==='string')throw new ApiError('核实异常',current==='reset'?'SESSION_RESET':'NETWORK_UNKNOWN')
    return current
  },()=>{})
  await a.check();const ok=await a.acknowledge();assert.equal(ok,outcome==='admin');assert.equal(writes,1)
  if(outcome==='admin'){assert.equal(a.state.account.role,'admin');assert.equal(a.state.identityNotice,'')}
  if(outcome==='revoked')assert.equal(a.state.identityNotice,'membership_revoked')
  if(outcome==='reset')assert.equal(a.state.identityNotice,'session_reset')
  if(outcome==='network')assert.equal(a.state.status,'error')
})
test('缺实际展示快照不能空ack吞掉当前事件',async()=>{
  let writes=0;const a=createAuth(async(url,o)=>{if(o)writes++;return identity('member','management_demoted')},()=>{})
  await a.check();assert.equal(await a.acknowledge(),false);assert.equal(writes,0)
})

test('提醒收尾只属于本次ack核实；后续同身份核实也使旧焦点许可失效',async()=>{
  const hold=deferred();let acknowledged=false
  const a=createAuth(async(url,o)=>{if(o){await hold.promise;acknowledged=true;return {}}return acknowledged?identity():identity('member','management_demoted','signed-1')},()=>{})
  await a.check();const pending=a.acknowledge(),current=a.captureNoticeAction()
  hold.resolve();assert.equal(await pending,true);assert.equal(current(),true)
  await a.check();assert.equal(current(),false)
})

test('身份核实失败不能清除已见但未确认提醒或发空ack',async()=>{
  let broken=false,writes=0
  const a=createAuth(async(url,o)=>{if(o)writes++;if(broken)throw new ApiError('网络未明','NETWORK_UNKNOWN');return identity('member','management_demoted','signed-1')},()=>{})
  await a.check();broken=true;await a.check();assert.equal(await a.acknowledge(),false)
  assert.equal(a.state.identityNotice,'management_demoted');assert.equal(writes,0)
})

test('密码重置提醒退出清旧Cookie后允许当前安全焦点，后续核实使其失效',async()=>{
  let stale=true
  const a=createAuth(async(url,o)=>{if(o){stale=false;return {}}throw new ApiError('登录状态',stale?'SESSION_RESET':'LOGIN_REQUIRED')},()=>{})
  await a.check();const current=a.captureNoticeAction(),pending=a.acknowledge()
  assert.equal(await pending,true);assert.equal(a.state.status,'anonymous');assert.equal(current(),true)
  await a.check();assert.equal(current(),false)
})


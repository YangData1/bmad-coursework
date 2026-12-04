import test from 'node:test'
import assert from 'node:assert/strict'
import { createAuth } from '../src/auth.js'
import { ApiError } from '../src/api.js'
const deferred=()=>{let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b});return {resolve,reject,promise}}
const identity=(snapshot='signed-1',kind='management_demoted')=>({account:{account_id:2,role:'member'},permissions:{own_account:true,shared:kind!=='membership_revoked',management:false},identity_notice:snapshot?kind:'',identity_notice_snapshot:snapshot})
function harness(){
  const old=deferred(),fresh=deferred(),writes=[];let current=identity()
  const auth=createAuth(async(url,o)=>{if(!o)return current;writes.push(o.body.notice_snapshot);return writes.length===1?old.promise:fresh.promise},()=>{})
  return {auth,old,fresh,writes,set(value){current=value}}
}

for(const outcome of ['success','failure'])for(const order of ['old-first','fresh-first'])for(const kind of ['management_demoted','membership_revoked']){
  test(`R32-01 ${kind}旧ack晚${outcome}/${order}：悬挂时新核实可确认，同次防重复且旧finally不解新忙碌`,async()=>{
    const h=harness();h.set(identity('signed-1',kind));await h.auth.check()
    const old=h.auth.acknowledge(),oldFocus=h.auth.captureNoticeAction()
    assert.equal(await h.auth.acknowledge(),false);assert.deepEqual(h.writes,['signed-1'])
    h.set(identity('signed-2',kind));h.auth.suspend();await h.auth.check()
    assert.deepEqual(h.writes,['signed-1'],'新核实不能自动重放ack')
    const fresh=h.auth.acknowledge(),freshFocus=h.auth.captureNoticeAction()
    assert.deepEqual(h.writes,['signed-1','signed-2'],'旧Promise仍悬挂时已发送新快照')
    const settleOld=async()=>{
      if(outcome==='success')h.old.resolve(identity('',kind));else h.old.reject(new ApiError('旧结果未明','NETWORK_UNKNOWN'))
      assert.equal(await old,false);assert.equal(oldFocus(),false)
    }
    if(order==='old-first'){
      await settleOld();assert.equal(h.auth.state.noticeSnapshot,'signed-2')
      assert.equal(await h.auth.acknowledge(),false,'旧finally不得解除新ack防重复')
      assert.equal(h.writes.length,2)
    }
    h.set(identity('',kind));h.fresh.resolve(identity('',kind));assert.equal(await fresh,true)
    assert.equal(freshFocus(),true);assert.equal(h.auth.state.identityNotice,'');assert.equal(h.auth.state.error,'')
    if(order==='fresh-first')await settleOld()
    assert.equal(freshFocus(),true);assert.equal(h.auth.state.identityNotice,'');assert.equal(h.auth.state.status,'authenticated')
    assert.equal(h.auth.state.error,'');assert.equal(h.writes.length,2)
  })
}

test('R32-01同一提醒快照重新核实也可手动确认，旧请求不依赖网络结束',async()=>{
  const h=harness();await h.auth.check();const old=h.auth.acknowledge()
  await h.auth.check();const fresh=h.auth.acknowledge();assert.deepEqual(h.writes,['signed-1','signed-1'])
  h.set(identity(''));h.fresh.resolve(identity(''));assert.equal(await fresh,true)
  h.old.resolve(identity(''));assert.equal(await old,false)
})

test('R32-01旧ack跨身份核实失败与恢复不阻塞；新失败只解除自己的标记可人工再试',async()=>{
  const old=deferred(),calls=[];let current=identity(),network=false,fail=true
  const a=createAuth(async(url,o)=>{
    if(!o){if(network)throw new ApiError('核实失败','NETWORK_UNKNOWN');return current}
    calls.push(o.body.notice_snapshot);if(calls.length===1)return old.promise
    if(fail)throw new ApiError('新确认失败','NETWORK_UNKNOWN');current=identity('');return current
  },()=>{})
  await a.check();const original=a.acknowledge();network=true;await a.check()
  assert.equal(await a.acknowledge(),false);assert.equal(calls.length,1)
  network=false;current=identity('signed-2');await a.check();assert.equal(await a.acknowledge(),false)
  assert.deepEqual(calls,['signed-1','signed-2']);fail=false;assert.equal(await a.acknowledge(),true)
  old.reject(new ApiError('旧确认晚失败','NETWORK_UNKNOWN'));assert.equal(await original,false);assert.equal(a.state.error,'')
})

test('R32-01本次ack自己的补核实仍防重复，不把双击写成身份错误',async()=>{
  const context=deferred();let reads=0,writes=0
  const a=createAuth(async(url,o)=>{if(o){writes++;return identity('')};return ++reads===1?identity():context.promise},()=>{})
  await a.check();const ack=a.acknowledge();await new Promise(r=>setImmediate(r))
  assert.equal(a.state.status,'checking');assert.equal(await a.acknowledge(),false)
  assert.equal(a.state.error,'');assert.equal(writes,1)
  context.resolve(identity(''));assert.equal(await ack,true);assert.equal(a.state.error,'')
})

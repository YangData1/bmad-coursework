import test from 'node:test'
import assert from 'node:assert/strict'
import { createAuth } from '../../../../frontend/src/auth.js'
import { ApiError } from '../../../../frontend/src/api.js'
const deferred=()=>{let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b});return {promise,resolve,reject}}
const member=(kind='management_demoted',snapshot='first')=>({account:{account_id:2,role:'member'},permissions:{own_account:true,management:false,shared:kind!=='membership_revoked'},identity_notice:kind,identity_notice_snapshot:snapshot})
for(const change of ['session_reset','membership_revoked','admin','other_account'])for(const late of ['success','failure']){
  test(`independent old demotion ack -> ${change}, late ${late} preserves new identity`,async()=>{
    const held=deferred(),calls=[];let current=member()
    const auth=createAuth(async(url,o)=>{
      calls.push({url,body:o?.body})
      if(o){
        if(url.endsWith('/logout')){current='LOGIN_REQUIRED';return {}}
        if(calls.filter(c=>c.body?.notice_snapshot).length===1)return held.promise
        current=member('','');current.permissions.shared=false;return current
      }
      if(typeof current==='string')throw new ApiError('Observed current login',current)
      return current
    },()=>{})
    await auth.check();const oldFocus=auth.captureNoticeAction(),old=auth.acknowledge()
    if(change==='session_reset')current='SESSION_RESET'
    else if(change==='membership_revoked')current=member('membership_revoked','second-revocation')
    else current={account:{account_id:change==='admin'?2:3,role:change==='admin'?'admin':'member'},permissions:{own_account:true,shared:true,management:change==='admin'}}
    auth.suspend();await auth.check()
    assert.equal(calls.filter(c=>c.body?.notice_snapshot).length,1,'new check cannot replay old ack')
    if(change==='session_reset'){
      assert.equal(auth.state.identityNotice,'session_reset');assert.equal(auth.state.status,'anonymous');assert.equal(auth.state.permissions,null)
      assert.equal(await auth.acknowledge(),true,'reset cleanup must work while old ack hangs')
      assert.equal(auth.state.status,'anonymous');assert.equal(auth.state.permissions,null)
      assert.equal(calls.filter(c=>c.url.endsWith('/logout')).length,1)
      assert.equal(calls.filter(c=>c.body?.notice_snapshot).length,1,'reset never confirms an old demotion snapshot')
    }else if(change==='membership_revoked'){
      assert.equal(auth.state.permissions.shared,false)
      assert.equal(await auth.acknowledge(),true,'current revocation confirmation independent of old ack')
      assert.deepEqual(calls.filter(c=>c.body?.notice_snapshot).map(c=>c.body.notice_snapshot),['first','second-revocation'])
      assert.equal(auth.state.permissions.shared,false)
    }
    const settled=JSON.stringify(auth.state)
    if(late==='success')held.resolve(member('',''));else held.reject(new ApiError('Old late rejection','NETWORK_UNKNOWN'))
    assert.equal(await old,false);assert.equal(oldFocus(),false)
    assert.equal(JSON.stringify(auth.state),settled,'old response/finally cannot replace newly verified identity')
  })
}

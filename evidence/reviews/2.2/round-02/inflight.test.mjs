// Independent review probes: real createAuth and the P07 synchronous watcher.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { watch } from '../../../../frontend/node_modules/vue/dist/vue.runtime.esm-bundler.js'
import { createAuth } from '../../../../frontend/src/auth.js'
import { createUsageRegistration } from '../../../../frontend/src/usage-registrations.js'
import { ApiError } from '../../../../frontend/src/api.js'

const gate=()=>{let resolve;const promise=new Promise(r=>{resolve=r});return {promise,resolve}}
const settle=()=>new Promise(resolve=>setImmediate(resolve))
const now='2026-12-01T00:00:00Z'
const registration=id=>({id,account_id:1,server_id:3,estimate_kind:'unknown',expected_end_at:null,version:1,created_at:now,updated_at:now,ended_at:null})
const detail=row=>({server:{id:3,enabled:true,name:'fictional'},registration:row,server_now:now})
async function fixture(){
  let authority='active', stored=null, get=()=>detail(stored), post=()=>({registration:stored,server_now:now}), posts=0
  const auth=createAuth(async()=>{
    if(authority==='reset') throw new ApiError('fictional reset','SESSION_RESET')
    return {account:{account_id:1},permissions:{shared:authority==='active'},identity_notice:authority==='revoked'?'membership_revoked':''}
  },()=>{})
  await auth.check()
  const model=createUsageRegistration(auth,async(_path,options)=>{
    if(options){posts++;return post()}
    return get()
  })
  await model.load(3)
  const stop=watch(()=>[auth.state.status,auth.state.account?.account_id,auth.state.permissions?.shared],()=>{
    if(!model.state.verifying&&!model.state.saving&&auth.state.status==='authenticated'&&auth.state.permissions?.shared) void model.load(3)
  },{flush:'sync'})
  return {auth,model,authority:v=>{authority=v},get:v=>{get=v},post:v=>{post=v},stored:v=>{stored=v},posts:()=>posts,
    dispose(){stop();model.dispose()}}
}

test('GET late response cannot overwrite a newer same-target verified read',async()=>{
  const f=await fixture(), held=gate()
  try{
    f.get(()=>held.promise)
    const old=f.model.load();await settle()
    f.get(()=>detail(registration(42)))
    await f.auth.check();await settle()
    assert.equal(f.model.state.registration.id,42)
    held.resolve(detail(registration(7)));await old;await settle()
    assert.equal(f.model.state.status,'ready');assert.equal(f.model.state.registration.id,42);assert.equal(f.posts(),0)
  }finally{f.dispose()}
})

for(const change of ['revoked','reset']) test(`GET in flight: ${change} prevents old content restoration`,async()=>{
  const f=await fixture(),held=gate()
  try{
    f.get(()=>held.promise);const old=f.model.load();await settle()
    f.authority(change);await f.auth.check()
    held.resolve(detail(registration(7)));await old
    assert.equal(f.model.state.server,null);assert.equal(f.model.state.registration,null)
    assert.equal(f.model.canCreate.value,false);assert.equal(f.posts(),0)
    assert.equal(f.auth.state.identityNotice,change==='reset'?'session_reset':'membership_revoked')
  }finally{f.dispose()}
})

test('POST in flight: focus verification discards stale response and reconciles by GET once',async()=>{
  const f=await fixture(),held=gate()
  try{
    f.post(()=>held.promise);f.model.state.kind='unknown'
    const saving=f.model.save();await settle();assert.equal(f.posts(),1)
    await f.auth.check();f.stored(registration(42))
    held.resolve({registration:registration(42),server_now:now});await saving;await settle()
    assert.equal(f.posts(),1);assert.equal(f.model.state.status,'ready')
    assert.equal(f.model.state.registration.id,42);assert.equal(f.model.state.outcome,'saved')
    assert.match(f.model.state.feedback,/已核对/)
  }finally{f.dispose()}
})

for(const change of ['revoked','reset']) test(`POST in flight: ${change} clears content without replay`,async()=>{
  const f=await fixture(),held=gate()
  try{
    f.post(()=>held.promise);f.model.state.kind='unknown'
    const saving=f.model.save();await settle();assert.equal(f.posts(),1)
    f.authority(change);await f.auth.check()
    held.resolve({registration:registration(42),server_now:now});await saving;await settle()
    assert.equal(f.posts(),1);assert.equal(f.model.state.registration,null);assert.equal(f.model.state.server,null)
    assert.equal(f.model.canCreate.value,false);assert.equal(f.model.state.saving,false)
  }finally{f.dispose()}
})

test('Disposed pending GET cannot create a retry state or restore content',async()=>{
  const f=await fixture(),held=gate()
  f.get(()=>held.promise);const old=f.model.load();await settle();f.dispose()
  held.resolve(detail(registration(7)));await old
  assert.equal(f.model.state.server,null);assert.equal(f.model.state.status,'idle');assert.equal(f.posts(),0)
})

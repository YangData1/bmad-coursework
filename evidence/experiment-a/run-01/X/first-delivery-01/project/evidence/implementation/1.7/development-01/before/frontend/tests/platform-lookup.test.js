import { test } from 'node:test'
import assert from 'node:assert/strict'
import { reactive } from 'vue'
import { createLookup } from '../src/platform-lookup.js'
import { createAuth } from '../src/auth.js'
import { ApiError } from '../src/api.js'

const identity = { account: { account_id: 1, membership_status: 'active' }, permissions: { shared: true } }
const result = query => ({ query, contact: { platform_account: query, research_group: '虚构组'+query, email: query+'@example.org', member_disabled: false } })
const gate = () => { let resolve, reject; const promise = new Promise((a,b) => { resolve=a; reject=b }); return {promise,resolve,reject} }
function setup(send) {
  const auth = { state: reactive({status:'authenticated',...structuredClone(identity)}), async check(){return true} }
  return { auth, model: createLookup(auth, send) }
}

for (const [input, key] of [['\u0085A\u0085','A'],['\u001cA\u001f','A'],['\ufeffA\ufeff','\ufeffA\ufeff']]) {
  test(`平台键与后端Unicode空白一致：${JSON.stringify(input)}`,async()=>{
    let actual
    const {model}=setup(async path=>{actual=new URL('http://localhost'+path).searchParams.get('platform_account');return result(key)})
    model.state.input=input;assert.equal(await model.search(),true);assert.equal(actual,key);model.dispose()
  })
}

test('空白就近错误；首尾trim、内部字符/大小写与URL编码保持',async()=>{
  const calls=[];const {model}=setup(async path=>{calls.push(path);return result('A B<>&')})
  model.state.input=' \u3000';assert.equal(await model.search(),false);assert.ok(model.state.fields.platform_account);assert.equal(calls.length,0)
  model.state.input='  A B<>&\u3000';assert.equal(await model.search(),true)
  assert.equal(calls[0],'/api/platform-accounts/lookup?platform_account=A%20B%3C%3E%26')
  assert.equal(model.state.contact.email,'A B<>&@example.org');model.dispose()
})

test('加载不先报空，防重复，失败清旧结果，手动重试及真空区分',async()=>{
  const pending=gate();let response=()=>pending.promise;let count=0
  const {model}=setup(()=>{count++;return response()});model.state.input='A'
  const p=model.search();await Promise.resolve();assert.equal(model.state.status,'loading');assert.equal(await model.search(),false);assert.equal(count,1)
  pending.resolve(result('A'));await p
  response=()=>Promise.reject(new ApiError('失败','DATABASE_UNAVAILABLE'));await model.search()
  assert.equal(model.state.contact,null);assert.equal(model.state.status,'error');assert.match(model.state.error,/重试/)
  response=async()=>({query:'A',contact:null});await model.search();assert.equal(model.state.status,'empty');assert.equal(model.state.error,'');model.dispose()
})

for(const oldFailure of [false,true]) test(`A晚${oldFailure?'失败':'成功'}不覆盖B；编辑立即去旧结果`,async()=>{
  const a=gate();const {model}=setup(path=>path.endsWith('A')?a.promise:Promise.resolve(result('B')))
  model.state.input='A';const p=model.search();await Promise.resolve()
  model.state.input='B';model.edit();assert.equal(model.state.contact,null);await model.search()
  if(oldFailure)a.reject(new ApiError('旧失败','NETWORK_UNKNOWN'));else a.resolve(result('A'))
  await p;assert.equal(model.state.query,'B');assert.equal(model.state.contact.email,'B@example.org');assert.equal(model.state.status,'found');model.dispose()
})

for(const change of ['checking','error','anonymous','revoked','account','dispose']) test(`身份${change}清内容且丢弃在途返回`,async()=>{
  const pending=gate();const {auth,model}=setup(()=>pending.promise)
  model.state.input='A';const p=model.search();await Promise.resolve()
  if(change==='revoked')auth.state.permissions.shared=false
  else if(change==='account')auth.state.account={account_id:2}
  else if(change==='dispose')model.dispose()
  else auth.state.status=change
  assert.equal(model.state.contact,null)
  pending.resolve(result('A'));await p;assert.equal(model.state.contact,null);assert.notEqual(model.state.status,'found');model.dispose()
})

test('真实createAuth临时空账号不抛异常；核实失败不报撤销、恢复后须手动查',async()=>{
  let broken=false
  const auth=createAuth(async()=>{if(broken)throw new ApiError('故障','DATABASE_UNAVAILABLE');return structuredClone(identity)},()=>{})
  await auth.check();let calls=0
  const model=createLookup(auth,async()=>{calls++;return result('A')});model.state.input='A'
  assert.equal(await model.search(),true);assert.equal(calls,1)
  broken=true;assert.equal(await model.search(),false);assert.equal(model.state.contact,null);assert.equal(auth.state.identityNotice,'');assert.equal(auth.state.status,'error')
  broken=false;await model.retryIdentity();assert.equal(calls,1);model.state.input='A';await model.search();assert.equal(calls,2);model.dispose()
})

test('被查目标停用仍显示完整联系信息；响应对象不一致拒绝',async()=>{
  const {model}=setup(async()=>({...result('A'),contact:{...result('A').contact,member_disabled:true}}))
  model.state.input='A';await model.search();assert.equal(model.state.contact.member_disabled,true)
  model.state.input='B';model.edit();await model.search();assert.equal(model.state.status,'error');assert.equal(model.state.contact,null);model.dispose()
})

for(const code of ['LOGIN_REQUIRED','SESSION_RESET','FORBIDDEN']) test(`直接查询${code}重新核实本人身份`,async()=>{
  const {auth,model}=setup(()=>Promise.reject(new ApiError('无权',code)));let checks=0
  auth.check=async()=>{checks++;if(checks===2){auth.state.status='anonymous';return false}return true}
  model.state.input='A';await model.search();assert.equal(checks,2);assert.equal(model.state.contact,null);model.dispose()
})

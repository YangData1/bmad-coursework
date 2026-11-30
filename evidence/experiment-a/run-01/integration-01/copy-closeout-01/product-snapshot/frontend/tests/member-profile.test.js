import { test } from 'node:test'
import assert from 'node:assert/strict'
import { createAuth } from '../src/auth.js'
import { createProfile, profilesPath } from '../src/member-profile.js'
import { ApiError } from '../src/api.js'

const clone = value => JSON.parse(JSON.stringify(value))
const identity = id => ({ account: { account_id:id }, permissions: { management:true, shared:true } })
const member = (id=2, version=1) => ({ account_id:id, login_name:`虚构成员${id}`, email:`fictional${id}@example.org`,
  membership_status:'active', role:'member', verified_profile:{platform_account:`Platform${id}`,research_group:`课题组${id}`,
    version, verified_by:1, verified_at:'2026-11-29T00:00:00.000Z'} })
const gate = () => { let resolve, reject; const promise=new Promise((a,b)=>{resolve=a;reject=b});return {promise,resolve,reject} }

async function setup(handler) {
  let current=member(), authIdentity=identity(1)
  const calls=[]
  const auth=createAuth(async()=>clone(authIdentity),()=>{})
  await auth.check()
  const send=async(path,options={})=>{
    calls.push({path,...clone(options)})
    if(handler)return handler(path,options)
    if(options.method==='POST') {
      current={...current,verified_profile:{...current.verified_profile,platform_account:options.body.platform_account.trim(),
        research_group:options.body.research_group.trim(),version:options.body.expected_version+1}}
      return clone(current)
    }
    return path===profilesPath?{members:[clone(current),member(3)]}:clone(current)
  }
  const model=createProfile(auth,send)
  await model.load();await model.select(2)
  return {model,auth,calls,setIdentity(value){authIdentity=value}}
}

test('真实身份核实后同页只改原资料，保存后绑定新版且列表仍可选',async()=>{
  const {model,calls}=await setup()
  model.state.draft.platform_account=' New17 ';model.state.draft.research_group=' 新课题组 '
  assert.equal(await model.submit(),true)
  assert.deepEqual(calls.find(c=>c.method==='POST'),{path:profilesPath+'/2',method:'POST',
    body:{platform_account:' New17 ',research_group:' 新课题组 ',expected_version:1}})
  assert.equal(model.state.target.verified_profile.platform_account,'New17')
  assert.deepEqual({...model.state.binding},{owner:1,account:2,version:2})
  assert.equal(model.state.listStatus,'ready');assert.equal(model.state.members[0].verified_profile.version,2)
  assert.match(model.state.notice,/已保存/);model.dispose()
})

test('未保存输入不改已保存资料；取消恢复原值，不发送POST',async()=>{
  const {model,calls}=await setup()
  model.state.draft.platform_account='未保存';model.state.draft.research_group='草稿'
  assert.equal(model.state.target.verified_profile.platform_account,'Platform2')
  assert.equal(model.cancel(),true)
  assert.equal(model.state.draft.platform_account,'Platform2')
  assert.equal(calls.filter(c=>c.method==='POST').length,0);model.dispose()
})

for(const [value,valid] of [['\u0085',false],['\u001c\u001f',false],['\ufeff',true]])test(`空白集合与Python一致：${JSON.stringify(value)}`,async()=>{
  const {model,calls}=await setup()
  model.state.draft.platform_account=value
  assert.equal(await model.submit(),valid)
  assert.equal(calls.filter(c=>c.method==='POST').length,valid?1:0)
  model.dispose()
})

for(const key of ['platform_account','research_group'])test(`空白${key}就近纠错且不提交`,async()=>{
  const {model,calls}=await setup();model.state.draft[key]=' \t\u3000'
  assert.equal(await model.submit(),false);assert.ok(model.state.fields[key])
  assert.equal(calls.filter(c=>c.method==='POST').length,0);model.dispose()
})

for(const code of ['VALIDATION_ERROR','PLATFORM_ACCOUNT_LINKED','DATABASE_BUSY','CSRF_INVALID','PROFILE_CONFLICT'])test(`确定拒绝${code}保留原保存值和对应版本草稿`,async()=>{
  const {model,calls}=await setup((path,options)=>{
    if(options.method==='POST')throw new ApiError('本次未保存，请核对',code,null,{platform_account:'字段反馈'})
    return path===profilesPath?{members:[member()]}:member()
  })
  model.state.draft.platform_account='待修正17'
  assert.equal(await model.submit(),false)
  assert.equal(model.state.target.verified_profile.platform_account,'Platform2')
  assert.equal(model.state.draft.platform_account,'待修正17');assert.equal(model.state.binding.version,1)
  assert.equal(model.state.fields.platform_account,'字段反馈');assert.equal(model.state.uncertain,false)
  assert.equal(calls.filter(c=>c.method==='POST').length,1);model.dispose()
})

test('旧版本拒绝后须主动重核；新版本不自动沿用旧草稿或自动提交',async()=>{
  let current=member()
  const {model,calls}=await setup((path,options)=>{
    if(options.method==='POST'){current=member(2,2);current.verified_profile.research_group='他人先保存';throw new ApiError('本次未保存；核对最新资料','PROFILE_VERSION_CONFLICT')}
    return path===profilesPath?{members:[clone(current)]}:clone(current)
  })
  model.state.draft.research_group='旧草稿17';await model.submit()
  assert.equal(model.state.needsRefresh,true);assert.equal(await model.submit(),false)
  await model.refresh();assert.equal(model.state.binding.version,2)
  assert.equal(model.state.draft.research_group,'他人先保存')
  assert.equal(calls.filter(c=>c.method==='POST').length,1);model.dispose()
})

test('提交响应丢失先查当前结果，核对失败不解锁，也不重放',async()=>{
  let saved=false, failRead=false
  const {model,calls}=await setup((path,options)=>{
    if(options.method==='POST'){saved=true;throw new ApiError('响应丢失','NETWORK_UNKNOWN')}
    if(failRead)throw new ApiError('读取失败','DATABASE_UNAVAILABLE')
    const current=member(2,saved?2:1)
    return path===profilesPath?{members:[current]}:current
  })
  await model.submit();assert.equal(model.state.uncertain,true);assert.equal(model.state.target,null)
  assert.equal(await model.submit(),false);assert.equal(model.cancel(),false)
  failRead=true;assert.equal(await model.refresh(),false);assert.equal(model.state.uncertain,true)
  failRead=false;assert.equal(await model.refresh(),true);assert.equal(model.state.uncertain,false)
  assert.equal(model.state.target.verified_profile.version,2);assert.match(model.state.notice,/不会自动重放/)
  assert.equal(calls.filter(c=>c.method==='POST').length,1);model.dispose()
})

test('切换目标放弃旧草稿，保存仍使用当前目标版本',async()=>{
  const {model,calls}=await setup((path,options)=>{
    if(options.method==='POST')return member(Number(path.split('/').at(-1)),options.body.expected_version+1)
    return path===profilesPath?{members:[member(),member(3,8)]}:member(Number(path.split('/').at(-1)),path.endsWith('/3')?8:1)
  })
  model.state.draft.research_group='旧成员草稿';await model.select(3)
  assert.equal(model.state.draft.research_group,'课题组3');assert.equal(model.state.binding.version,8)
  assert.equal(await model.submit(),true)
  const posted=calls.find(c=>c.method==='POST');assert.equal(posted.path,profilesPath+'/3');assert.equal(posted.body.expected_version,8)
  model.dispose()
})

for(const lateError of [false,true])test(`旧目标晚${lateError?'失败':'成功'}不覆盖新目标`,async()=>{
  let delayed=null
  const reached=gate()
  const {model}=await setup(path=>path===profilesPath?{members:[member(),member(3)]}:
    path.endsWith('/2')&&delayed?(reached.resolve(),delayed.promise):member(Number(path.split('/').at(-1))))
  delayed=gate();const old=model.select(2);await reached.promise;await model.select(3)
  if(lateError)delayed.reject(new ApiError('旧错误','NETWORK_UNKNOWN'));else delayed.resolve(member(2))
  await old;assert.equal(model.state.target.account_id,3);assert.equal(model.state.error,'');model.dispose()
})

for(const change of ['checking','anonymous','lost','account','dispose'])test(`身份${change}清理资料/草稿且晚响应不回填`,async()=>{
  let delayed=null
  const reached=gate()
  const {model,auth}=await setup(path=>path===profilesPath?{members:[member()]}:delayed?(reached.resolve(),delayed.promise):member())
  model.state.draft.research_group='敏感草稿17'
  delayed=gate();const reading=model.select(2);await reached.promise
  if(change==='lost')auth.state.permissions.management=false
  else if(change==='account')auth.state.account={account_id:9}
  else if(change==='dispose')model.dispose()
  else auth.state.status=change
  assert.equal(model.state.target,null);assert.equal(model.state.members.length,0);assert.equal(model.state.draft.research_group,'')
  delayed.resolve(member());await reading;assert.equal(model.state.target,null);model.dispose()
})

test('实际createAuth在操作前发现换账号，不提交原成员草稿',async()=>{
  const {model,calls,setIdentity}=await setup();model.state.draft.research_group='原操作者草稿'
  setIdentity(identity(9));assert.equal(await model.submit(),false)
  assert.equal(model.state.target,null);assert.equal(model.state.binding,null)
  assert.equal(calls.filter(c=>c.method==='POST').length,0);model.dispose()
})

test('双提交受阻；提交中再次核实后晚响应不展示为确定保存',{timeout:5000},async()=>{
  const submitted=gate(), reached=gate()
  const {model,auth,calls}=await setup((path,options)=>{
    if(options.method==='POST'){reached.resolve();return submitted.promise}
    return path===profilesPath?{members:[member()]}:member()
  })
  const saving=model.submit();await reached.promise
  assert.equal(await model.submit(),false)
  auth.suspend();await auth.check()
  submitted.resolve(member(2,2));assert.equal(await saving,false)
  assert.equal(model.state.target,null);assert.equal(model.state.uncertain,true)
  assert.equal(calls.filter(c=>c.method==='POST').length,1);model.dispose()
})

test('空列表与读失败不同，长特殊文本完整传递且不新增字段',async()=>{
  let empty=false, fail=false
  const {model,calls}=await setup((path,options)=>{
    if(fail)throw new ApiError('暂不可读','DATABASE_UNAVAILABLE')
    if(options.method==='POST')return member(2,2)
    return path===profilesPath?{members:empty?[]:[member()]}:member()
  })
  const text="<script>window.test17=1</script> ' OR 1=1 " + '长文本'.repeat(300)
  model.state.draft.platform_account=text;model.state.draft.research_group=text
  assert.equal(await model.submit(),true);assert.equal(calls.find(c=>c.method==='POST').body.platform_account,text)
  assert.deepEqual(Object.keys(calls.find(c=>c.method==='POST').body).sort(),['expected_version','platform_account','research_group'])
  empty=true;await model.load();assert.equal(model.state.listStatus,'ready');assert.deepEqual([...model.state.members],[])
  fail=true;await model.load();assert.equal(model.state.listStatus,'error');assert.match(model.state.listError,/不能据此判断/)
  model.dispose()
})

test('保存前重新读列表失败有终态反馈，不误称已提交且不发送POST',async()=>{
  let fail=false
  const {model,calls}=await setup(path=>{
    if(fail&&path===profilesPath)throw new ApiError('数据库忙，本次未保存','DATABASE_BUSY')
    return path===profilesPath?{members:[member()]}:member()
  })
  model.state.draft.research_group='保留纠正草稿17';fail=true
  assert.equal(await model.submit(),false);assert.equal(model.state.uncertain,false)
  assert.equal(model.state.listStatus,'error');assert.equal(model.state.binding.version,1)
  assert.equal(model.state.draft.research_group,'保留纠正草稿17')
  assert.equal(calls.filter(c=>c.method==='POST').length,0);model.dispose()
})

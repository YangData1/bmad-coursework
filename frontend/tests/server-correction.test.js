import { test } from 'node:test'
import assert from 'node:assert/strict'
import { reactive } from 'vue'
import { createServerCorrection } from '../src/server-correction.js'
import { createAuth } from '../src/auth.js'
import { ApiError } from '../src/api.js'

const identity = { status: 'authenticated', account: { account_id: 1 }, permissions: { shared: true, management: true } }
const row = (id = 1, version = 1, name = `原S${id}`) => ({ id, name, description: '原说明', enabled: true, version, updated_at: '2026-12-03T03:00:00.123Z' })
const gate = () => { let resolve, reject; const promise = new Promise((a,b) => { resolve=a;reject=b });return {promise,resolve,reject} }
const tick = () => new Promise(resolve => setImmediate(resolve))
function setup(send) {
  const auth = { state: reactive(structuredClone(identity)), async check() { return true } }
  return {auth,model:createServerCorrection(auth,send)}
}

test('先核实原ID/版本，规范名称，只有明确PATCH响应才更新保存摘要', async () => {
  const calls=[];const {model}=setup(async(path,options)=>{calls.push([path,options]);return {server:options?row(1,2,options.body.name):row()} })
  assert.equal(await model.save(),false);assert.equal(calls.length,0)
  assert.equal(await model.select(1),true)
  model.state.name=' \u0085修正 A  B\u3000';assert.equal(await model.save(),true)
  assert.deepEqual(calls[1],['/api/management/servers/1',{method:'PATCH',body:{name:'修正 A  B',description:'原说明',expected_version:1}}])
  assert.equal(model.state.saved.version,2);assert.equal(model.state.feedback,'saved');assert.equal(model.state.targetId,1)
  model.dispose()
})

test('空名字段旁错误并保留草稿；同项原名可以清空说明',async()=>{
  let writes=0;const {model}=setup(async(_path,options)=>({server:options?(writes++,{...row(1,2),description:options.body.description}):row()}))
  await model.select(1);model.state.name=' \u0085';assert.equal(await model.save(),false)
  assert.ok(model.state.fields['correction-name']);assert.equal(model.state.name,' \u0085');assert.equal(writes,0)
  model.state.name=row().name;model.state.description='';assert.equal(await model.save(),true);assert.equal(model.state.saved.description,'')
  model.dispose()
})

for(const code of ['VERSION_CONFLICT','SERVER_NAME_EXISTS','VALIDATION_ERROR','CSRF_INVALID','DATABASE_BUSY','NETWORK_UNKNOWN','INVALID_RESPONSE']) {
  test(`${code}不假报成功，普通草稿保留，冲突/未知先刷新核对不自动重放`,async()=>{
    let writes=0;const {model}=setup(async(_path,options)=>{if(options){writes++;throw new ApiError('未保存',code,null,{name:'就近纠错'})}return {server:row()}})
    await model.select(1);model.state.name='未保存';assert.equal(await model.save(),false)
    assert.equal(writes,1);assert.equal(model.state.saved.version,1);assert.equal(model.state.name,'未保存')
    if(['NETWORK_UNKNOWN','INVALID_RESPONSE'].includes(code)){assert.equal(model.state.feedback,'unknown');assert.match(model.state.message,/暂未确认提交结果/)}
    else {assert.equal(model.state.feedback,'error');assert.equal(model.state.fields['correction-name'],'就近纠错')}
    if(['VERSION_CONFLICT','NETWORK_UNKNOWN','INVALID_RESPONSE'].includes(code)){
      assert.equal(await model.save(),false);assert.equal(writes,1);assert.equal(await model.load(),true)
      assert.equal(model.state.needsRefresh,false);assert.equal(model.state.name,row().name)
      if(code!=='VERSION_CONFLICT')assert.match(model.state.message,/不能确定此前未知请求/)
    }
    model.dispose()
  })
}

test('读取错误有明确重试，核对失败不当空对象，提交中禁止重复',async()=>{
  let broken=true,writes=0;const pending=gate()
  const {model}=setup(async(_path,options)=>{if(options){writes++;return pending.promise}if(broken)throw new Error('读取中断');return {server:row()}})
  assert.equal(await model.select(1),false);assert.equal(model.state.status,'error');assert.match(model.state.message,/重试读取/)
  broken=false;await model.load();model.state.name='新资料';const saving=model.save();await tick()
  assert.equal(model.state.busy,true);assert.equal(await model.save(),false);assert.equal(writes,1);assert.equal(model.state.saved.version,1)
  pending.reject(new Error('提交丢响应'));await saving;broken=true;assert.equal(await model.load(),false)
  assert.equal(model.state.saved,null);assert.equal(model.state.status,'error');assert.equal(model.state.needsRefresh,true);assert.equal(writes,1)
  model.dispose()
})

for(const method of ['PATCH','GET']) for(const failure of [false,true]) {
  test(`旧${method}持续悬挂→T可读取/保存；旧${failure?'失败':'成功'}及finally不污染T新请求busy`,async()=>{
    const old=gate(),fresh=gate();let first=true,writes=0
    const {model}=setup(async(path,options)=>{
      const id=Number(path.split('/').at(-1))
      if(id===1&&((method==='GET'&&first)||options)){first=false;return old.promise}
      if(options){writes++;return fresh.promise}return {server:row(id)}
    })
    let pending
    if(method==='GET'){pending=model.select(1);await tick()}
    else{await model.select(1);model.state.name='S旧草稿';pending=model.save();await tick()}
    assert.equal(model.state.busy,true)
    assert.equal(await model.select(2),true);assert.equal(model.state.busy,false);assert.equal(model.state.saved.id,2)
    model.state.name='T新保存';const newer=model.save();await tick();assert.equal(writes,1);assert.equal(model.state.busy,true)
    if(failure)old.reject(new Error('旧错误'));else old.resolve({server:row(1,method==='PATCH'?2:1,'S旧草稿')})
    await pending;assert.equal(model.state.targetId,2);assert.equal(model.state.saved.id,2);assert.equal(model.state.name,'T新保存');assert.equal(model.state.busy,true)
    fresh.resolve({server:row(2,2,'T新保存')});await newer;assert.equal(model.state.feedback,'saved');assert.equal(model.state.busy,false)
    model.dispose()
  })
}

for(const change of ['anonymous','error','account','management','dispose']) {
  test(`失权/离开${change}同步清目标与草稿，旧PATCH不能回填`,async()=>{
    const pending=gate();const {auth,model}=setup(async(_path,options)=>options?pending.promise:{server:row()})
    await model.select(1);const saving=model.save();await tick()
    if(change==='account')auth.state.account={account_id:2}
    else if(change==='management')auth.state.permissions.management=false
    else if(change==='dispose')model.dispose()
    else auth.state.status=change
    assert.equal(model.state.saved,null);assert.equal(model.state.targetId,null);assert.equal(model.state.name,'')
    pending.resolve({server:row(1,2)});await saving;assert.equal(model.state.saved,null);assert.notEqual(model.state.feedback,'saved')
    model.dispose()
  })
}

test('真实createAuth临时空账号不误判失权；外部核实打断PATCH后必须原ID核对',async()=>{
  const auth=createAuth(async()=>({account:{account_id:1},permissions:{shared:true,management:true}}),()=>{})
  await auth.check();const pending=gate();let writes=0
  const model=createServerCorrection(auth,async(_path,options)=>options?(writes++,pending.promise):{server:row()})
  await model.select(1);model.state.name='真实核实后修正';const saving=model.save();await tick()
  assert.equal(model.state.feedback,'saving');assert.equal(writes,1)
  await auth.check();assert.equal(model.state.saved,null);assert.equal(model.state.feedback,'unknown');assert.equal(model.state.needsRefresh,true)
  pending.resolve({server:row(1,2,'真实核实后修正')});await saving;assert.notEqual(model.state.feedback,'saved')
  await model.load();assert.equal(model.state.saved.id,1);assert.equal(writes,1);assert.match(model.state.message,/不能确定此前未知请求/)
  model.dispose()
})

test('切回S原ID核对时旧PATCH收尾不得解除新GET busy',async()=>{
  const old=gate(),current=gate();let gets=0
  const {model}=setup(async(path,options)=>{
    if(options)return old.promise
    const id=Number(path.split('/').at(-1));if(id===1&&++gets===2)return current.promise
    return {server:row(id)}
  })
  await model.select(1);const saving=model.save();await tick();await model.select(2)
  const checking=model.select(1);await tick();assert.equal(model.state.busy,true)
  old.resolve({server:row(1,2)});await saving;assert.equal(model.state.busy,true);assert.equal(model.state.saved,null)
  current.resolve({server:row(1,3,'后来资料')});await checking
  assert.equal(model.state.saved.version,3);assert.match(model.state.message,/不能确定此前未知请求/);assert.equal(model.state.busy,false)
  model.dispose()
})

test('同一管理员切回旧页核实后保留原版本/普通草稿，旧提交得到409而不自动套新版',async()=>{
  const auth=createAuth(async()=>({account:{account_id:1},permissions:{shared:true,management:true}}),()=>{})
  await auth.check();const bodies=[]
  const model=createServerCorrection(auth,async(_path,options)=>{
    if(options){bodies.push(options.body);throw new ApiError('本次修改未保存，请刷新查看最新内容后手动修改。','VERSION_CONFLICT')}
    return {server:row()}
  })
  await model.select(1);model.state.name='旧管理页普通草稿';model.state.description='未保存说明'
  await auth.check()
  assert.equal(model.state.saved?.version,1);assert.equal(model.state.name,'旧管理页普通草稿');assert.equal(model.state.needsRefresh,false)
  assert.equal(await model.save(),false);assert.equal(bodies.length,1);assert.equal(bodies[0].expected_version,1)
  assert.equal(model.state.needsRefresh,true);assert.equal(model.state.feedback,'error');model.dispose()
})

test('真实createAuth核实返回另一管理账号，临时checking也不能继承原目标和草稿',async()=>{
  let account=1
  const auth=createAuth(async()=>({account:{account_id:account},permissions:{shared:true,management:true}}),()=>{})
  await auth.check();const model=createServerCorrection(auth,async()=>({server:row()}))
  await model.select(1);model.state.name='原管理者普通草稿'
  account=2;await auth.check()
  assert.equal(model.state.targetId,null);assert.equal(model.state.saved,null);assert.equal(model.state.name,'');model.dispose()
})

test('页面焦点归属沿模型操作代次，同人当前完成有效；切走返回同ID/后续操作/失权均失效',async()=>{
  const {auth,model}=setup(async(path,options)=>({server:options?row(Number(path.split('/').at(-1)),2,options.body.name):row(Number(path.split('/').at(-1)))}))
  const reading=model.select(1),first=model.captureOperation()
  assert.equal(first(),true);await reading;assert.equal(first(),true)
  const saving=model.save(),saved=model.captureOperation();await saving
  assert.equal(first(),false);assert.equal(saved(),true)
  await model.select(2);await model.select(1);assert.equal(saved(),false)
  const current=model.captureOperation();auth.state.permissions.management=false
  assert.equal(current(),false);model.dispose()
})

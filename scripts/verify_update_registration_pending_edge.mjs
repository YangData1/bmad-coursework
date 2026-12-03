// R25-01：旧请求持续悬挂时实际操作新目标，并验证旧finally不解锁新请求。
import path from 'node:path'
import {readFile,writeFile} from 'node:fs/promises'
import {open,until,expect,pause} from './usage_registration_edge_helpers.mjs'
const[base,output,workspace]=process.argv.slice(2)
if(!path.resolve(workspace).startsWith(path.resolve('.analysis/review-isolated-'))||!process.env.UPDATE_TEST_PASSWORD)throw new Error('仅允许本机虚构副本')
const targets=JSON.parse(await readFile(path.join(workspace,'update-targets.json'),'utf8')),sid=targets[0].id,tid=targets[1].id
const checks=[],browsers=[];let version
const ready=b=>until(()=>b.evaluate("!!document.querySelector('.shared-plans')&&!document.documentElement.classList.contains('identity-unverified')"))
const push=async(b,id)=>{await b.evaluate(`document.getElementById('app').__vue_app__.config.globalProperties.$router.push('/servers/${id}')`);await until(()=>b.evaluate(`location.pathname==='/servers/${id}'`));await ready(b)}
const get=async(b,id)=>(await b.api(`/api/registrations/${id}`)).body.data.registration
const create=async(b,id)=>{const r=await b.api(`/api/servers/${id}/registrations`,{estimate_kind:'unknown',expected_end_at:null});expect(r.status===201,'实际API创建原条');return r.body.data.registration}
const end=async(b,id)=>{const r=await b.api(`/api/registrations/${id}/end`,{});expect(r.status===200,'实际API结束原条')}
async function holdOld(b,rid,phase){
 await b.evaluate(`window.pendingRaw=window.fetch;window.oldHeld=false;window.oldFinished=false;window.oldWrites=0;
 window.fetch=async(...args)=>{const response=await window.pendingRaw(...args);const patch=String(args[0])==='/api/registrations/${rid}'&&args[1]?.method==='PATCH';
 const get=String(args[0])==='/api/registrations/${rid}'&&(!args[1]?.method||args[1].method==='GET');
 if(patch){window.oldWrites++;${phase==='GET'?"throw new TypeError('虚构丢失PATCH响应')":''}}
 if(${phase==='PATCH'?'patch':'get'}){window.oldHeld=true;try{await new Promise((resolve,reject)=>window.releaseOld=ok=>ok?resolve():reject(new TypeError('虚构旧失败')))}finally{window.oldFinished=true}}return response}`)
 await b.clickText('保存本人计划更新')
 if(phase==='GET'){
  await until(()=>b.evaluate("!![...document.querySelectorAll('button')].find(b=>b.textContent==='按原登记编号核对更新结果'&&!b.disabled)"))
  await b.clickText('按原登记编号核对更新结果')
 }
 await until(()=>b.evaluate('window.oldHeld'))
}
async function releaseOld(b,outcome){await b.evaluate(`window.releaseOld(${outcome==='success'})`);await until(()=>b.evaluate('window.oldFinished'));await pause(100)}
async function confirmCancel(b){
 await b.clickText('结束本人登记');await until(()=>b.evaluate("!!document.querySelector('dialog[open]')"))
 await b.clickText('取消');await until(()=>b.evaluate("!document.querySelector('dialog[open]')"))
}
try{
 const owner=await open(base,path.join(output,'owner')),other=await open(base,path.join(output,'other'));browsers.push(owner,other)
 version=await owner.call('Browser.getVersion');await owner.login('Review_甲',process.env.UPDATE_TEST_PASSWORD);await other.login('Review_甲',process.env.UPDATE_TEST_PASSWORD)
 for(const phase of ['PATCH','GET'])for(const destination of ['existing','empty'])for(const outcome of ['success','error']){
  const r=await create(other,sid);let t=destination==='existing'?await create(other,tid):null
  await owner.navigate(`/servers/${sid}`);await ready(owner);await holdOld(owner,r.id,phase)
  await push(owner,tid)
  expect(await owner.evaluate("!document.getElementById('update-feedback').innerText.includes('正在核对或保存')"),'旧busy不跟到T')
  if(t)expect(await owner.evaluate("!!document.getElementById('save-update')&&!document.getElementById('save-update').disabled&&!document.getElementById('ask-end').disabled"),'旧响应仍悬挂，新目标更新/结束立即可用')
  else expect(await owner.evaluate("!document.querySelector('form fieldset').disabled"),'旧响应仍悬挂，新目标创建可用')
  await owner.clickText('核对已保存结果');await ready(owner)
  expect(await owner.evaluate('window.oldHeld&&!window.oldFinished'),'核对T期间旧请求依然未返回')
  if(!t){
   await owner.evaluate("document.querySelector('input[value=unknown]').click()")
   await owner.clickText('保存本人使用登记');await until(()=>owner.evaluate("!!document.getElementById('save-update')&&!document.getElementById('save-update').disabled"))
   t=(await other.api(`/api/servers/${tid}`)).body.data.registration
  }
  await confirmCancel(owner)
  // 旧S仍未返回时，T也能真正确认结束，再通过页面创建不同ID的新条。
  await owner.clickText('结束本人登记');await until(()=>owner.evaluate("!!document.querySelector('dialog[open]')"))
  await owner.clickText('确认结束本人登记')
  await until(()=>owner.evaluate("document.getElementById('end-feedback').innerText.includes('原记录保留')&&!!document.querySelector('.shared-plans')&&!document.getElementById('ask-end')"))
  const retiredTarget=await get(other,t.id)
  expect(retiredTarget.end_kind==='self'&&await owner.evaluate('!window.oldFinished'),'旧S仍悬挂，T实际self结束')
  await owner.evaluate("document.querySelector('input[value=unknown]').click()")
  await owner.clickText('保存本人使用登记')
  await until(()=>owner.evaluate("!!document.getElementById('save-update')&&!document.getElementById('save-update').disabled"))
  t=(await other.api(`/api/servers/${tid}`)).body.data.registration
  expect(t.id!==retiredTarget.id,'当前目标重新创建保持新旧ID隔离')
  // T的新更新也保持在途；释放旧S后，T必须仍然忙碌且原ID/提示不被改写。
  await owner.evaluate(`window.newRaw=window.fetch;window.newHeld=false;window.newFinished=false;window.newWrites=0;
   window.fetch=async(...args)=>{const response=await window.newRaw(...args);if(String(args[0])==='/api/registrations/${t.id}'&&args[1]?.method==='PATCH'){
    window.newWrites++;window.newHeld=true;await new Promise(resolve=>window.releaseNew=resolve);window.newFinished=true}return response}`)
  await owner.clickText('保存本人计划更新');await until(()=>owner.evaluate('window.newHeld'))
  await releaseOld(owner,outcome)
  expect(await owner.evaluate("!window.newFinished&&document.getElementById('update-feedback').innerText.includes('正在核对或保存')&&document.getElementById('ask-end')?.disabled!==false&&document.querySelector('form fieldset')?.disabled!==false"),'旧成功/异常/finally不解锁新T操作')
  await owner.screenshot(`${phase}-${destination}-${outcome}-new-busy`)
  await owner.evaluate('window.fetch=window.pendingRaw;window.releaseNew()')
  await until(()=>owner.evaluate("document.getElementById('update-feedback').innerText.includes('本人计划已更新并保存')&&!document.getElementById('save-update').disabled"))
  expect(await owner.evaluate('window.oldWrites===1&&window.newWrites===1'),'不自动重放原R或新T')
  const original=await get(other,r.id),saved=await get(other,t.id)
  expect(original.version===2&&saved.version===2,'旧R和新T各只保存一次')
  await push(owner,sid)
  expect(await owner.evaluate("![...document.querySelectorAll('p')].some(n=>n.textContent==='正在核对或保存本人计划，请勿重复提交…')&&!![...document.querySelectorAll('button')].find(b=>b.textContent==='按原登记编号核对更新结果'&&!b.disabled)"),'回S保留未确认原ID但不假busy')
  await owner.clickText('按原登记编号核对更新结果');await until(()=>owner.evaluate("document.getElementById('update-feedback').innerText.includes('无法据此判定')&&!document.getElementById('save-update').disabled"))
  expect(JSON.stringify(await get(other,r.id))===JSON.stringify(original),'原ID核对零写入')
  checks.push({phase,destination,outcome,path:'new-target-operation',rid:r.id,tid:t.id,retiredTarget,original,saved,passed:true})
  await end(other,r.id);await end(other,t.id)
 }
 // 切回S时旧请求仍悬挂，新原IDGET也悬挂；旧finally不得解锁新GET。
 for(const phase of ['PATCH','GET'])for(const outcome of ['success','error']){
  const r=await create(other,sid);await owner.navigate(`/servers/${sid}`);await ready(owner);await holdOld(owner,r.id,phase)
  await push(owner,tid);await end(other,r.id);const n=await create(other,sid);await push(owner,sid)
  expect(await owner.evaluate("!![...document.querySelectorAll('button')].find(b=>b.textContent==='按原登记编号核对更新结果'&&!b.disabled)"),'返回先核对R，不用N推断旧请求')
  await owner.evaluate(`window.checkRaw=window.fetch;window.checkHeld=false;window.checkFinished=false;
   window.fetch=async(...args)=>{const response=await window.pendingRaw(...args);if(String(args[0])==='/api/registrations/${r.id}'&&(!args[1]?.method||args[1].method==='GET')){
    window.checkHeld=true;await new Promise(resolve=>window.releaseCheck=resolve);window.checkFinished=true}return response}`)
  await owner.clickText('按原登记编号核对更新结果');await until(()=>owner.evaluate('window.checkHeld'))
  const terminal=await get(other,r.id),newBefore=await get(other,n.id)
  await releaseOld(owner,outcome)
  expect(await owner.evaluate("!window.checkFinished&&document.getElementById('update-feedback').innerText.includes('正在核对或保存')"),'旧finally不解锁S新原ID核对')
  await owner.evaluate('window.fetch=window.pendingRaw;window.releaseCheck()')
  await until(()=>owner.evaluate(`document.getElementById('update-feedback').innerText.includes('原登记 ${r.id} ')&&document.getElementById('update-feedback').innerText.includes('无法据此判定')&&!document.getElementById('save-update').disabled`))
  expect(JSON.stringify(await get(other,r.id))===JSON.stringify(terminal)&&JSON.stringify(await get(other,n.id))===JSON.stringify(newBefore),'终态R和新N逐字段保持')
  expect(await owner.evaluate('window.oldWrites===1'),'返回核对不重放PATCH')
  await owner.screenshot(`${phase}-${outcome}-return-original-id`)
  checks.push({phase,outcome,path:'return-before-old-settles',rid:r.id,nid:n.id,terminal,newBefore,passed:true})
  await end(other,n.id)
 }
 await writeFile(path.join(output,'result.json'),JSON.stringify({passed:true,version,checks,human_acceptance:null,review_issue_closed:false,real_mail_attempts:0,autodl_operations:0},null,2)+'\n')
}catch(error){await writeFile(path.join(output,'result.json'),JSON.stringify({passed:false,version,checks,error:error.message,human_acceptance:null,review_issue_closed:false},null,2)+'\n');for(const b of browsers)try{await b.screenshot('failure')}catch{};throw error}
finally{for(const b of browsers.reverse())await b.close()}

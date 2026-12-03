// 2.5：PATCH/原IDGET成功及异常晚到，真实参数路由/历史后退/卸载/当前未知，旧R不伤新N。
import path from 'node:path'
import { readFile,writeFile } from 'node:fs/promises'
import {open,until,expect} from './usage_registration_edge_helpers.mjs'
const [base,output,workspace]=process.argv.slice(2)
if(!path.resolve(workspace).startsWith(path.resolve('.analysis/review-isolated-')) || !process.env.UPDATE_TEST_PASSWORD)throw new Error('只允许虚构隔离副本')
const targets=JSON.parse(await readFile(path.join(workspace,'update-targets.json'),'utf8')),sid=targets[1].id,tid=targets[0].id
const browsers=[],checks=[];let version
const save=value=>writeFile(path.join(output,'result.json'),JSON.stringify(value,null,2)+'\n')
async function ready(b){await until(()=>b.evaluate("!!document.querySelector('.shared-plans') && !document.documentElement.classList.contains('identity-unverified')"))}
async function push(b,route){await b.evaluate(`document.getElementById('app').__vue_app__.config.globalProperties.$router.push(${JSON.stringify(route)})`);await until(()=>b.evaluate(`location.pathname===${JSON.stringify(route)}`));if(route.startsWith('/servers/'))await ready(b)}
try{
 const owner=await open(base,path.join(output,'owner')),second=await open(base,path.join(output,'second'));browsers.push(owner,second)
 version=await owner.call('Browser.getVersion');await owner.login('Review_甲',process.env.UPDATE_TEST_PASSWORD);await second.login('Review_甲',process.env.UPDATE_TEST_PASSWORD)
 for(const phase of ['PATCH','GET'])for(const outcome of ['success','error'])for(const navigation of ['params','history','unmount','stay','current']){
  const created=await second.api(`/api/servers/${sid}/registrations`,{estimate_kind:'unknown',expected_end_at:null});expect(created.status===201,'真实创建R')
  const rid=created.body.data.registration.id;await owner.navigate(`/servers/${sid}`);await ready(owner)
  await owner.evaluate(`window.originalFetch25=window.fetch;window.sent25=0;window.held25=false;window.finished25=false;
   window.fetch=async(...args)=>{const response=await window.originalFetch25(...args);
    const patch=String(args[0])==='/api/registrations/${rid}'&&args[1]?.method==='PATCH';
    const get=String(args[0])==='/api/registrations/${rid}'&&(!args[1]?.method||args[1].method==='GET');
    if(patch){window.sent25++;${phase==='GET'?"throw new TypeError('虚构首次响应丢失')":''}}
    if(${phase==='PATCH'?'patch':'get'}){window.held25=true;try{await new Promise((resolve,reject)=>window.release25=()=>${outcome==='success'?'resolve()':"reject(new TypeError('虚构晚失败'))"})}finally{window.finished25=true}}
    return response}`)
  await owner.clickText('保存本人计划更新')
  if(phase==='GET'){
   await until(()=>owner.evaluate("document.body.innerText.includes('暂未确认提交结果') && !document.body.innerText.includes('正在核对或保存本人计划')"))
   await owner.clickText('按原登记编号核对更新结果')
  }
  await until(()=>owner.evaluate('window.held25'))
  expect((await second.api(`/api/registrations/${rid}/end`,{})).status===200,'真实结束原R')
  const original=(await second.api(`/api/registrations/${rid}`)).body.data.registration
  const next=(await second.api(`/api/servers/${sid}/registrations`,{estimate_kind:'unknown',expected_end_at:null})).body.data.registration
  if(navigation!=='current'){
   await push(owner,navigation==='unmount'?'/servers':`/servers/${tid}`)
   if(navigation==='history'){await owner.evaluate("document.getElementById('app').__vue_app__.config.globalProperties.$router.back()");await until(()=>owner.evaluate(`location.pathname==='/servers/${sid}'`));await ready(owner)}
   else if(navigation!=='stay')await push(owner,`/servers/${sid}`)
  }
  await owner.evaluate('window.fetch=window.originalFetch25;window.release25()')
  await until(()=>owner.evaluate("window.finished25 && !document.body.innerText.includes('正在核对或保存本人计划')"))
  if(navigation==='current'){
   if(outcome==='error'){
    await until(()=>owner.evaluate("document.body.innerText.includes('暂未确认提交结果') && [...document.querySelectorAll('button')].some(b=>b.textContent==='按原登记编号核对更新结果' && !b.disabled)"),'当前异常保留原ID核对')
    await owner.clickText('按原登记编号核对更新结果');await until(()=>owner.evaluate("document.getElementById('update-feedback').innerText.includes('无法据此判定')"))
   }else{
    await ready(owner)
    expect(await owner.evaluate("!document.body.innerText.includes('暂未确认提交结果')"),'当前明确响应不误报未知')
   }
  }else{
   if(navigation==='stay'||navigation==='unmount') expect(await owner.evaluate("!document.body.innerText.includes('暂未确认提交结果') && ![...document.querySelectorAll('button')].some(b=>b.textContent==='按原登记编号核对更新结果')"),'其他目标不回填孤立未知')
   if(navigation==='stay')await push(owner,`/servers/${sid}`)
  }
  await ready(owner)
  if(['params','history','stay'].includes(navigation)){
   // 同组件返回原目标必须保留原ID未确认信息；切走不表示服务端取消。
   await until(()=>owner.evaluate("[...document.querySelectorAll('button')].some(b=>b.textContent==='按原登记编号核对更新结果'&&!b.disabled)"))
   await owner.clickText('按原登记编号核对更新结果')
   await until(()=>owner.evaluate(`document.getElementById('update-feedback').innerText.includes('原登记 ${rid} ')&&document.getElementById('update-feedback').innerText.includes('无法据此判定')`))
  }
  await until(()=>owner.evaluate("!!document.getElementById('save-update') && !document.getElementById('save-update').disabled && !document.getElementById('ask-end').disabled"),'新N正常可操作')
  expect(JSON.stringify((await second.api(`/api/registrations/${rid}`)).body.data.registration)===JSON.stringify(original),'原终态不变')
  expect(JSON.stringify((await second.api(`/api/registrations/${next.id}`)).body.data.registration)===JSON.stringify(next),'新N完整保持')
  expect(await owner.evaluate('window.sent25===1'),'只一次旧R更新无自动重放')
  await owner.clickText('结束本人登记');await until(()=>owner.evaluate("!!document.querySelector('dialog[open]')"));await owner.clickText('取消')
  expect((await second.api(`/api/registrations/${next.id}`)).body.data.registration.ended_at===null,'新N可取消结束')
  await owner.clickText('结束本人登记');await until(()=>owner.evaluate("!!document.querySelector('dialog[open]')"));await owner.clickText('确认结束本人登记')
  await until(()=>owner.evaluate(`document.getElementById('end-feedback')?.innerText.includes('原登记 ${next.id} 已本人结束') && !!document.querySelector('.shared-plans')`))
  checks.push({phase,outcome,navigation,rid,nid:next.id,original,new_before:next,passed:true})
  if(navigation==='params'||navigation==='current')await owner.screenshot(`${phase}-${outcome}-${navigation}`)
 }
 await save({passed:true,version,checks,real_mail_attempts:0,autodl_operations:0,human_acceptance:null})
}catch(error){await save({passed:false,version,checks,error:error.message,human_acceptance:null});for(const b of browsers)try{await b.screenshot('failure')}catch{};throw error}
finally{for(const b of browsers.reverse())await b.close()}

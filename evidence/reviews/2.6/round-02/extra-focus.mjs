// Independent checks of user activity, stale unmounts and selection completion.
import { readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { open, until, expect, pause } from '../../../../scripts/usage_registration_edge_helpers.mjs'
const [base,output,workspace]=process.argv.slice(2)
const credentials=JSON.parse(await readFile(path.join(workspace,'private-login.json'),'utf8'))
const b=await open(base,output),checks=[]
const save=(name,data)=>writeFile(path.join(output,name+'.json'),JSON.stringify(data,null,2)+'\n')
async function page(){await b.navigate('/management/servers');await until(()=>b.evaluate("!!document.querySelector('[data-correct-server]')"))}
async function select(id){
  await b.evaluate(`document.querySelector('[data-correct-server="${id}"]').focus()`);await b.key('Enter','Enter',13)
  await until(()=>b.evaluate(`document.body.innerText.includes('当前原服务器 ID：${id}') && !!document.getElementById('correction-name') && !document.getElementById('correction-name').closest('fieldset').disabled`))
}
async function gate(method='PATCH'){
  await b.evaluate(`window.extraRaw=window.fetch;window.extraStarted=false;window.extraReleased=false;window.fetch=async(...args)=>{
    const response=await window.extraRaw(...args);
    if(String(args[0])==='/api/management/servers/1'&&(args[1]?.method||'GET')===${JSON.stringify(method)}){
      window.extraStarted=true;await new Promise(resolve=>window.extraRelease=resolve);window.extraReleased=true;
    }return response}`)
}
async function record(){
  await b.evaluate("window.extraActive=document.activeElement;window.extraEvents=[];window.extraFocusLog=e=>window.extraEvents.push({id:e.target.id,tag:e.target.tagName});document.addEventListener('focusin',window.extraFocusLog,true)")
  return b.evaluate("({id:document.activeElement.id,tag:document.activeElement.tagName,html:document.activeElement.outerHTML.slice(0,240),draft:document.getElementById('correction-name')?.value,target:document.body.innerText.match(/当前原服务器 ID：\\d+/)?.[0]})")
}
async function releaseAndObserve(){
  await b.evaluate('window.extraRelease()');await until(()=>b.evaluate('window.extraReleased'));await pause(300)
  const result=await b.evaluate("({sameElement:document.activeElement===window.extraActive,id:document.activeElement.id,tag:document.activeElement.tagName,events:window.extraEvents,draft:document.getElementById('correction-name')?.value,target:document.body.innerText.match(/当前原服务器 ID：\\d+/)?.[0]})")
  await b.evaluate("document.removeEventListener('focusin',window.extraFocusLog,true);window.fetch=window.extraRaw")
  return result
}
try{
  await b.login('Review_主管',credentials.password)
  // Each input class is isolated; Shift does not move focus, pointer targets a heading.
  for(const activity of ['keydown','pointerdown','input','focus-away-and-back']){
    await page();await select(1);await gate()
    await b.fill('correction-name','评审同目标活动-'+activity);await b.clickText('保存原服务器修正')
    await until(()=>b.evaluate('window.extraStarted'))
    if(activity==='keydown')await b.key('Shift','ShiftLeft',16)
    if(activity==='pointerdown'){
      const point=await b.evaluate("(()=>{const el=document.querySelector('#correction-heading');el.scrollIntoView({block:'center'});const r=el.getBoundingClientRect();return{x:r.x+5,y:r.y+5}})()")
      await b.call('Input.dispatchMouseEvent',{type:'mousePressed',button:'left',clickCount:1,...point})
      await b.call('Input.dispatchMouseEvent',{type:'mouseReleased',button:'left',clickCount:1,...point})
    }
    if(activity==='input')await b.fill('name','用户后来在新增区输入')
    if(activity==='focus-away-and-back')await b.evaluate("document.getElementById('name').focus();document.getElementById('description').focus();document.getElementById('name').focus()")
    const before=await record(),after=await releaseAndObserve()
    await save('same-target-'+activity,{before,after})
    expect(after.sameElement&&after.events.length===0,'Same target user activity must supersede completion focus: '+activity)
    expect(after.target===before.target,'Same original target remains')
    if(['input','focus-away-and-back'].includes(activity)){
      await b.call('Input.insertText',{text:'后续键盘'})
      expect(await b.evaluate("document.getElementById('name').value.endsWith('后续键盘')"),'Subsequent typing stays in user-selected input')
    }
    checks.push({activity,same_target:true,passed:true})
  }
  // A delayed selection read must also respect subsequent activity.
  await page();await gate('GET')
  await b.evaluate("document.querySelector('[data-correct-server=\"1\"]').focus()");await b.key('Enter','Enter',13)
  await until(()=>b.evaluate('window.extraStarted'))
  await b.fill('name','选择读取等待期间的新输入')
  let before=await record(),after=await releaseAndObserve()
  await save('selection-after-activity',{before,after})
  expect(after.sameElement&&after.events.length===0,'Selection completion must not pull focus back from user input')
  expect(await b.evaluate("!!document.getElementById('correction-name')"),'Selection still loads successfully')
  checks.push({selection_completed_after_activity:true,passed:true})
  // SPA unmount leaves a live old Promise; its completion must not touch the new view.
  await page();await select(1);await gate()
  await b.fill('correction-name','离开前的原S修正');await b.clickText('保存原服务器修正')
  await until(()=>b.evaluate('window.extraStarted'))
  await b.evaluate("document.querySelector('a[href=\"/management\"]').focus()");await b.key('Enter','Enter',13)
  await until(()=>b.evaluate("location.pathname==='/management' && !!document.querySelector('a[href=\"/management/servers\"]')"))
  await b.evaluate("document.querySelector('a[href=\"/management/servers\"]').focus()")
  before=await record();after=await releaseAndObserve()
  await save('unmount-old-save',{before,after})
  expect(after.sameElement&&after.events.length===0,'Unmounted old save must not affect next view focus')
  checks.push({unmounted_old_save:true,passed:true})
  await b.screenshot('extra-finished')
  await save('result',{passed:true,checks,actual_dom_focus:true,version:await b.call('Browser.getVersion'),human_acceptance:null})
}catch(error){await save('failure',{error:error.message,checks,active:await b.evaluate('document.activeElement.outerHTML.slice(0,240)')});await b.screenshot('failure');throw error}
finally{await b.close()}

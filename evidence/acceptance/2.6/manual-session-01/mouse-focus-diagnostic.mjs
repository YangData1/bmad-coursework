// 人工反例诊断：独立临时Edge，仅登录/读/普通草稿，不保存或改变本人窗口。
import {readFile,writeFile} from 'node:fs/promises'
import {pathToFileURL} from 'node:url'
import path from 'node:path'
const root=process.cwd(),out=path.dirname(new URL(import.meta.url).pathname.replace(/^\/(\w:)/,'$1'))
const {open,until,pause}=await import(pathToFileURL(path.join(root,'scripts/usage_registration_edge_helpers.mjs')))
const location=JSON.parse(await readFile(path.join(root,'.analysis/server-correction-manual-location.json'),'utf8'))
const login=JSON.parse(await readFile(path.join(location.workspace,'private-login.json'),'utf8'))
const b=await open('http://127.0.0.1:8026',path.join(out,'mouse-diagnostic-edge')),checks=[]
try {
 await b.login('Review_主管',login.password)
 await b.navigate('/management/servers')
 await until(()=>b.evaluate('!!document.querySelector("[data-correct-server]")'))
 await b.evaluate(`window.mouseFocusTrace=[];for(const event of ['pointerdown','pointerup','mousedown','mouseup','click','focusin','focusout','keydown','input'])document.addEventListener(event,e=>mouseFocusTrace.push({event,id:e.target.id,tag:e.target.tagName,target:e.target.dataset?.correctServer,active:document.activeElement?.id,time:performance.now()}),true)`)
 async function select(id,mouse){
  await b.evaluate(`document.querySelector('[data-correct-server="${id}"]').scrollIntoView({block:'center'})`)
  if(mouse){
   const r=await b.evaluate(`(()=>{const r=document.querySelector('[data-correct-server="${id}"]').getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()`)
   await b.call('Input.dispatchMouseEvent',{type:'mouseMoved',...r})
   await b.call('Input.dispatchMouseEvent',{type:'mousePressed',button:'left',clickCount:1,...r})
   await b.call('Input.dispatchMouseEvent',{type:'mouseReleased',button:'left',clickCount:1,...r})
  }else{
   await b.evaluate(`document.querySelector('[data-correct-server="${id}"]').focus()`)
   await b.key('Enter','Enter',13)
  }
  await until(()=>b.evaluate(`document.body.innerText.includes('当前原服务器 ID：${id}')&&!!document.getElementById('correction-name')&&!document.getElementById('correction-name').closest('fieldset').disabled`))
  await pause(300)
  return b.evaluate(`({active:document.activeElement.id,tag:document.activeElement.tagName,name:document.getElementById('correction-name').value,trace:window.mouseFocusTrace.slice(-35)})`)
 }
 for(const mouse of [true,false]){
  const first=await select(1,mouse)
  await b.fill('correction-description','这段草稿不要保存')
  const second=await select(2,mouse)
  await b.call('Input.insertText',{text:'焦点检查'})
  const afterInput=await b.evaluate(`({active:document.activeElement.id,tag:document.activeElement.tagName,name:document.getElementById('correction-name').value,trace:window.mouseFocusTrace.slice(-35)})`)
  checks.push({mouse,first,second,afterInput,focusCorrect:second.active==='correction-name',keyboardContinues:afterInput.name.includes('焦点检查')})
 }
 await writeFile(path.join(out,'mouse-focus-diagnostic-result.json'),JSON.stringify({checks,version:await b.call('Browser.getVersion'),businessSaves:0,humanAcceptance:null},null,2)+'\n')
 console.log(JSON.stringify(checks.map(({mouse,first,second,afterInput,focusCorrect,keyboardContinues})=>({mouse,firstActive:first.active,secondActive:second.active,secondTag:second.tag,afterInputName:afterInput.name,focusCorrect,keyboardContinues}))))
}finally{await b.close()}

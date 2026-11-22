// 独立无界面Edge验证验收工具，不写A的尺寸记录、不发送邮件。
import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import { mkdtemp, readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'

const output = path.resolve(process.argv[2])
const geometryModel = process.argv.includes('--geometry-model')
if (existsSync(output)) throw new Error('拒绝覆盖已有验证结果')
const executable = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe'].find(existsSync)
const profile = await mkdtemp(path.resolve('.analysis/s11-viewport-tool-edge-'))
const browser = spawn(executable, ['--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check', '--force-device-scale-factor=1.25', '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank'], { windowsHide:true, stdio:'ignore' })
let socket, nextId = 0
const pending = new Map()
const result = { kind:'验收工具独立Edge自动自检，不是A操作', started_at:new Date().toISOString(), real_mail_sent:false }
result.geometry_source = geometryModel ? '模拟外框固定2px报告偏差，仅验证校准逻辑' : '无界面Edge真实弹窗'
const pause = ms => new Promise(resolve => setTimeout(resolve,ms))
async function until(operation) {
 const end=Date.now()+15000
 while(Date.now()<end){try{const value=await operation();if(value)return value}catch{}await pause(100)}
 throw new Error('独立工具浏览器自检超时')
}
function call(method,params={}){
 return new Promise((resolve,reject)=>{
  const id=++nextId
  const timeout=setTimeout(()=>{pending.delete(id);reject(new Error(method+'超时'))},12000)
  pending.set(id,{resolve:value=>{clearTimeout(timeout);resolve(value)},reject:error=>{clearTimeout(timeout);reject(error)}})
  socket.send(JSON.stringify({id,method,params}))
 })
}
async function evaluate(expression,userGesture=false){
 const value=await call('Runtime.evaluate',{expression,userGesture,awaitPromise:true,returnByValue:true})
 if(value.exceptionDetails)throw new Error('独立工具浏览器表达式失败')
 return value.result.value
}
try{
 const port=await until(()=>readFile(path.join(profile,'DevToolsActivePort'),'utf8'))
 const target=await(await fetch(`http://127.0.0.1:${port.split('\n')[0]}/json/new?about:blank`,{method:'PUT'})).json()
 socket=new WebSocket(target.webSocketDebuggerUrl)
 await new Promise((resolve,reject)=>{socket.onopen=resolve;socket.onerror=reject})
 socket.onmessage=event=>{
  const message=JSON.parse(event.data), operation=pending.get(message.id)
  if(!operation)return
  pending.delete(message.id)
  if(message.error)operation.reject(new Error(message.error.message));else operation.resolve(message.result)
 }
 result.version=await call('Browser.getVersion')
 await call('Page.enable')
 await call('Page.addScriptToEvaluateOnNewDocument',{source:`
  const originalFetch=window.fetch.bind(window);
  window.fetch=(url,options)=>String(url)==='/__manual/measurement'
   ?Promise.resolve(new Response('{"ok":true}',{status:200,headers:{'Content-Type':'application/json'}}))
   :originalFetch(url,options);
 `})
 await call('Page.navigate',{url:'http://127.0.0.1:8001/assets/__s11_manual_panel_v2.html'})
 await until(()=>evaluate('typeof isolated!=="undefined"&&isolated'))
 if(geometryModel){
  await evaluate(`
   globalThis.geometryAdapter={innerWidth:1282,innerHeight:720,outerWidth:1300,outerHeight:760,
    devicePixelRatio:1.25,visualViewport:{scale:1},closed:false,location:{pathname:'/register',href:'http://127.0.0.1:8001/register'},focus(){},
    resizeTo(w,h){this.innerWidth=w-16;this.innerHeight=h-40;this.outerWidth=this.innerWidth+18;this.outerHeight=this.innerHeight+40;}};
   for(let i=0;i<2;i++)geometryAdapter.resizeTo(1280+geometryAdapter.outerWidth-geometryAdapter.innerWidth,720+geometryAdapter.outerHeight-geometryAdapter.innerHeight);
   globalThis.oldCalibrationResult=[geometryAdapter.innerWidth,geometryAdapter.innerHeight];
   window.open=()=>geometryAdapter;
   registrationWindow=geometryAdapter;
  `)
  result.old_two_adjustment_result=await evaluate('oldCalibrationResult')
 }
 result.dimensions=[]
 for(const [width,height] of [[1280,720],[1440,720],[640,720]]){
  await evaluate(`resizeRegistration(${width},${height})`,true)
  const actual=await evaluate('({width:registrationWindow.innerWidth,height:registrationWindow.innerHeight,dpr:registrationWindow.devicePixelRatio,path:registrationWindow.location.pathname,trace:document.getElementById("calibration").textContent})')
  result.dimensions.push({requested:[width,height],...actual})
  if(actual.width!==width||actual.height!==height)throw new Error('独立Edge的实际工具校准尺寸未匹配')
 }
 // 相同命名窗口重新连接，不能再导航到/register并清空原页面内存。
 await evaluate('registrationWindow.__s11ToolSentinel=42;registrationWindow=null;resizeRegistration(1280,720)',true)
 result.reconnected_without_reload=await evaluate('registrationWindow.__s11ToolSentinel===42')
 if(!result.reconnected_without_reload)throw new Error('重新连接窗口发生重载')
 result.outcome='passed'
}catch(error){result.outcome='failed';result.failure=error.message;process.exitCode=1}
finally{
 result.finished_at=new Date().toISOString()
 result.scope='只GET原页面；阻断自动探针的测量POST；不填写/提交注册表，不把脚本结果当A人工操作。geometry_source是模拟时只验证校准逻辑，不声称A窗口或真实弹窗尺寸通过。强制DPR1.25是本独立浏览器测试参数，不是A的Windows缩放结论。'
 await writeFile(output,JSON.stringify(result,null,2),{flag:'wx'})
 console.log(JSON.stringify(result,null,2))
 if(socket?.readyState===WebSocket.OPEN){try{await call('Browser.close')}catch{}socket.close()}
 if(browser.exitCode===null)browser.kill()
}

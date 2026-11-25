const originalPassword=globalThis.process.env.REVIEW_TEST_PASSWORD;const newPassword=globalThis.process.env.PASSWORD_RESET_TEST_NEW_PASSWORD;
// 实际稳定Edge、独立浏览器配置、真实键盘和HTTP。只连接隔离工具。
import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import { mkdir, mkdtemp, readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
const [base, output, mode] = process.argv.slice(2)
const executable = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe'].find(existsSync)
if (!executable) throw new Error('未找到稳定Edge')
await mkdir(output, { recursive: true })
const pause = ms => new Promise(r => setTimeout(r, ms))
async function until(fn) {
  const deadline = Date.now() + 15000
  while (Date.now() < deadline) { try { if (await fn()) return } catch {} await pause(100) }
  throw new Error('等待页面状态超时')
}
function expect(value, message) { if (!value) throw new Error(message) }
async function open() {
  const profile = await mkdtemp(path.resolve('.analysis/edge-review19-public-'))
  const process = spawn(executable, ['--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check','--remote-debugging-port=0',`--user-data-dir=${profile}`,'about:blank'], { windowsHide: true, stdio: 'ignore' })
  let port
  await until(async () => { try { port = (await readFile(path.join(profile,'DevToolsActivePort'),'utf8')).split('\n')[0]; return !!port } catch { return false } })
  const target = await (await fetch(`http://127.0.0.1:${port}/json/new?${encodeURIComponent(base+'/login')}`, { method:'PUT' })).json()
  const socket = new WebSocket(target.webSocketDebuggerUrl)
  await new Promise((r,j) => { socket.onopen=r;socket.onerror=j })
  let next=0; const pending = new Map()
  socket.onmessage = event => {
    const result = JSON.parse(event.data), entry = pending.get(result.id)
    if (!entry) return
    pending.delete(result.id); clearTimeout(entry.timer)
    if (result.error) entry.reject(new Error(result.error.message)); else entry.resolve(result.result)
  }
  function call(method, params={}) {
    return new Promise((resolve,reject) => {
      const id=++next, timer=setTimeout(() => { pending.delete(id);reject(new Error(method+'超时')) },15000)
      pending.set(id,{resolve,reject,timer}); socket.send(JSON.stringify({id,method,params}))
    })
  }
  async function evaluate(expression) {
    const result=await call('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true})
    if (result.exceptionDetails) throw new Error('浏览器检查表达式失败')
    return result.result.value
  }
  async function key(key, code, windowsVirtualKeyCode, modifiers=0) {
    await call('Input.dispatchKeyEvent',{type:'keyDown',key,code,windowsVirtualKeyCode,modifiers,...(key==='Enter'?{text:'\r'}:{})})
    await call('Input.dispatchKeyEvent',{type:'keyUp',key,code,windowsVirtualKeyCode,modifiers})
  }
  async function fill(id,value) {
    await evaluate(`document.getElementById(${JSON.stringify(id)}).focus()`)
    await key('a','KeyA',65,2)
    await call('Input.insertText',{text:value})
  }
  async function readyLogin() { await until(() => evaluate("!!document.getElementById('identifier') && !document.querySelector('fieldset').disabled")) }
  async function login(identifier) {
    await readyLogin()
    await fill('identifier',identifier)
    await key('Tab','Tab',9)
    expect(await evaluate("document.activeElement.id==='password'"),'Tab未到密码')
    await call('Input.insertText',{text:originalPassword})
    await key('Tab','Tab',9)
    expect(await evaluate("document.activeElement.type==='submit'"),'Tab未到登录按钮')
    await key('Enter','Enter',13)
    await until(() => evaluate("location.pathname==='/account' && !!document.querySelector('[data-account=email]')"))
  }
  async function logout() {
    await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='退出登录').focus()")
    await key('Enter','Enter',13)
    await readyLogin()
  }
  async function screenshot(name) {
    await writeFile(path.join(output,name+'.png'),Buffer.from((await call('Page.captureScreenshot',{format:'png'})).data,'base64'))
  }
  await call('Page.enable'); await call('Network.enable')
  await call('Emulation.setDeviceMetricsOverride',{width:1280,height:720,deviceScaleFactor:1,mobile:false})
  return {call,evaluate,key,fill,readyLogin,login,logout,screenshot, async close() {
    try { await call('Browser.close') } catch {} socket.close(); if (process.exitCode===null) process.kill()
  }}
}


const workspace = globalThis.process.argv[4]
let old, resetter
try {
  old = await open(); resetter = await open()
  const version = await old.call('Browser.getVersion')
  await old.login('Review_甲')
  await resetter.call('Page.navigate', {url: base+'/password-reset'})
  await until(()=>resetter.evaluate("!!document.getElementById('reset-email')"))
  await resetter.fill('reset-email', 'review-fictional-1@example.org')
  await resetter.key('Tab','Tab',9); await resetter.key('Enter','Enter',13)
  await until(()=>resetter.evaluate("!!document.getElementById('reset-code')&&!document.querySelector('fieldset').disabled"))
  const inbox=JSON.parse(await readFile(path.join(workspace,'private-password-reset-inbox.json'),'utf8'))
  await resetter.fill('reset-code', inbox.findLast(x=>x.recipient==='review-fictional-1@example.org').code)
  await resetter.key('Tab','Tab',9); await resetter.key('Enter','Enter',13)
  await until(()=>resetter.evaluate("!!document.getElementById('reset-password')&&!document.querySelector('fieldset').disabled"))
  await resetter.fill('reset-password',newPassword)
  await resetter.key('Tab','Tab',9); await resetter.key('Enter','Enter',13)
  await resetter.readyLogin()
  await old.evaluate("window.dispatchEvent(new Event('focus'))")
  await until(()=>old.evaluate("location.pathname==='/login'&&document.querySelector('dialog')?.open"))
  await old.evaluate("[...document.querySelectorAll('button')].find(x=>x.textContent.trim()==='关闭提醒').click()")
  await until(()=>old.evaluate("!document.querySelector('dialog')?.open"))
  await old.evaluate("document.querySelector('a[href=\"/password-reset\"]').click()")
  await pause(800)
  const clicked=await old.evaluate("({path:location.pathname,reset_form:!!document.getElementById('reset-email'),modal:!!document.querySelector('dialog')?.open,text:document.querySelector('main').innerText})")
  await old.screenshot('old-cookie-recovery-click')
  await old.fill('reset-email','review-fictional-1@example.org')
  await old.evaluate("window.dispatchEvent(new Event('focus'))")
  await pause(800)
  const focused=await old.evaluate("({path:location.pathname,reset_form:!!document.getElementById('reset-email'),modal:!!document.querySelector('dialog')?.open,text:document.querySelector('main').innerText})")
  await old.screenshot('old-cookie-recovery-focus')
  await old.call('Page.navigate',{url:base+'/password-reset'})
  await pause(800)
  const direct=await old.evaluate("({path:location.pathname,reset_form:!!document.getElementById('reset-email'),modal:!!document.querySelector('dialog')?.open,text:document.querySelector('main').innerText})")
  await old.screenshot('old-cookie-recovery-direct')
  const api=await old.evaluate("fetch('/api/auth/context').then(async r=>({status:r.status,code:(await r.json()).code}))")
  // 同一浏览器只清理当前Cookie后恢复找回，定位为旧Cookie/页面路由互动。
  await old.evaluate("(async()=>{const t=(await(await fetch('/api/auth/csrf')).json()).data.csrf_token;await fetch('/api/auth/logout',{method:'POST',headers:{'Content-Type':'application/json','X-CSRFToken':t},body:'{}'})})()")
  await old.call('Page.navigate',{url:base+'/password-reset'})
  await until(()=>old.evaluate("!!document.getElementById('reset-email')"))
  const cleared=await old.evaluate("({path:location.pathname,reset_form:!!document.getElementById('reset-email')})")
  const result={version,expected:'失效旧Cookie不应阻止公共P03，关闭提醒后可重新办理邮箱找回',clicked,focused,direct,api,after_explicit_logout:cleared,real_mail_attempts:0,human_acceptance:null}
  await writeFile(path.join(output,'results.json'),JSON.stringify(result,null,2)+'\n')
  console.log(JSON.stringify({clicked:{path:clicked.path,reset_form:clicked.reset_form,modal:clicked.modal},focused:{path:focused.path,reset_form:focused.reset_form,modal:focused.modal},direct:{path:direct.path,reset_form:direct.reset_form,modal:direct.modal},api,after_explicit_logout:cleared},null,2))
  expect(clicked.reset_form&&focused.reset_form&&direct.reset_form,'公共P03在切回或重新打开时被失效旧Cookie重置提醒阻断')
} finally {if(old)await old.close();if(resetter)await resetter.close()}

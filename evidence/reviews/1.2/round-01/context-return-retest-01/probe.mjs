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
  const profile = await mkdtemp(path.resolve('.analysis/edge-auth-'))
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
    await call('Input.insertText',{text:'FictionalAuth_甲'})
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

let a
try {
  a = await open()
  const version = await a.call('Browser.getVersion')
  await a.readyLogin()
  await a.evaluate(`window.nativeFetch=window.fetch;window.afterLogin=false;window.contextHeld=false;window.contextDelivered=false;window.loginPosts=0;
    window.fetch=async (...args)=>{
      const r=await window.nativeFetch(...args);
      if(args[0]==='/api/auth/login'){window.loginPosts++;window.afterLogin=true}
      else if(args[0]==='/api/auth/context'&&window.afterLogin){
        window.afterLogin=false;window.contextHeld=true;
        await new Promise(resolve=>window.releaseContext=resolve);window.contextDelivered=true
      }
      return r
    }`)
  await a.fill('identifier','Login_甲')
  await a.fill('password','FictionalAuth_甲')
  await a.key('Enter','Enter',13)
  await until(()=>a.evaluate('window.contextHeld'))
  // 明确模拟pagehide/pageshow生命周期；HTTP、Cookie、页面、键盘均为真实Edge执行。
  await a.evaluate("window.dispatchEvent(new Event('pagehide'));window.dispatchEvent(new Event('pageshow'))")
  await a.evaluate('window.releaseContext()')
  await until(()=>a.evaluate('window.contextDelivered'))
  await pause(700)
  const page = await a.evaluate(`({path:location.pathname,text:document.querySelector('main').innerText,
    disabled:document.querySelector('fieldset')?.disabled,
    retry:[...document.querySelectorAll('button')].some(b=>b.textContent.includes('核对当前登录状态')),
    personal:!!document.querySelector('[data-account=email]'),password:document.getElementById('password')?.value,
    mask:document.documentElement.classList.contains('identity-unverified'),loginPosts:window.loginPosts})`)
  const server = await a.evaluate("(async()=>{const r=await window.nativeFetch('/api/auth/context');return {status:r.status,cache:r.headers.get('Cache-Control')}})()")
  const reproduced = page.path==='/login' && page.disabled && !page.retry && !page.personal && server.status===200 && page.loginPosts===1
  await a.screenshot('stuck-login')
  expect(reproduced,'未复现预期时序，不能据此记录产品缺陷')
  await writeFile(path.join(output,'result.json'),JSON.stringify({version,reproduced,page,server,
    interpretation:'登录POST和context成功；context返回应用前pagehide/pageshow；busy结束但checking未退出，表单禁用且无重试入口。',
    isolation:'verify_auth_runtime --worker：真实注册API准备两个虚构none/member账号；临时库/MockSMTP/CSRF。',
    simulation:'仅延迟context交给应用并派发生命周期事件；不是A人工切换标签验收。',humanAcceptance:null},null,2))
  console.log(JSON.stringify({reproduced,page,server},null,2))
} finally { if(a) await a.close() }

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
  a=await open()
  await a.readyLogin()
  await a.call('Page.navigate',{url:base+'/'})
  await until(()=>a.evaluate("document.body.innerText.includes('应用基础已连接')"))
  const page=await a.evaluate("({path:location.pathname,text:document.querySelector('main').innerText,loginLink:!!document.querySelector('a[href=\"/login\"]')})")
  expect(page.text.includes('密码登录尚未交付')&&page.loginLink,'未观察到待核对的文案')
  await a.screenshot('home')
  await writeFile(path.join(output,'result.json'),JSON.stringify({page,version:await a.call('Browser.getVersion'),
    interpretation:'本次已交付登录且导航提供登录入口，首页仍无条件宣称密码登录尚未交付。',humanAcceptance:null},null,2))
  console.log(JSON.stringify(page,null,2))
} finally {if(a)await a.close()}

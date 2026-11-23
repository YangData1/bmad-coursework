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
let a,b
const checks=[]
try {
  a=await open()
  const version=await a.call('Browser.getVersion')
  await a.readyLogin()
  await a.fill('identifier','')
  await a.key('Enter','Enter',13)
  await until(() => a.evaluate("document.activeElement.id==='identifier' && document.getElementById('identifier').getAttribute('aria-invalid')==='true'"))
  expect(await a.evaluate("document.getElementById('identifier').getAttribute('aria-describedby').includes('identifier-error')"),'字段错误未关联')
  await a.fill('identifier','Login_甲'); await a.fill('password','WrongPassword_甲'); await a.key('Enter','Enter',13)
  await until(() => a.evaluate("document.body.innerText.includes('不匹配') && document.getElementById('password').value===''") )
  await a.screenshot('login-error-1280')
  for (const [width,height] of [[1280,720],[1440,900],[640,720]]) {
    await a.call('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false})
    expect(await a.evaluate(`innerWidth===${width} && devicePixelRatio===1 && document.documentElement.scrollWidth<=innerWidth && [...document.querySelectorAll('input')].every(i=>i.getBoundingClientRect().height>=44)`),'登录输入布局不符合')
    await a.screenshot('login-'+width)
  }
  await a.call('Emulation.setDeviceMetricsOverride',{width:1280,height:720,deviceScaleFactor:1,mobile:false})
  if (mode !== '--smoke') {
    await a.evaluate(`window.nativeFetch=window.fetch;window.loginHeld=false;
      window.fetch=async (...args)=>{const r=await window.nativeFetch(...args);if(args[0]==='/api/auth/login'){window.loginHeld=true;await new Promise(resolve=>window.releaseLogin=resolve)}return r}`)
    await a.fill('identifier','Login_甲');await a.fill('password','FictionalAuth_甲');await a.key('Enter','Enter',13)
    await until(() => a.evaluate('window.loginHeld'))
    await a.evaluate("window.dispatchEvent(new Event('pagehide'));window.dispatchEvent(new Event('pageshow'));window.releaseLogin();window.fetch=window.nativeFetch")
    await until(() => a.evaluate("location.pathname==='/account' && !!document.querySelector('[data-account=email]') && !document.documentElement.classList.contains('identity-unverified')"))
    checks.push('登录响应在途时切走/切回，完成后重新核实，解除旧页遮挡并显示本人；未重放密码')
    await a.logout()
  }
  await a.login('  A.B+X@EXAMPLE.ORG  ')
  expect(await a.evaluate("document.querySelector('[data-account=login]').textContent==='Login_甲'"),'邮箱串号')
  expect(await a.evaluate("!document.body.innerText.includes('服务器列表') && !document.body.innerText.includes('管理入口')"),'none导航越界')
  checks.push('键盘Tab/Enter、空字段关联及焦点、错误密码拒绝清密码、邮箱域规范化登录本人none/member')
  if (mode !== '--smoke') {
    b=await open(); await b.login('login_乙')
    expect(await b.evaluate("document.querySelector('[data-account=login]').textContent==='Login_乙'"),'独立会话串号')
    for (const [width,height] of [[1280,720],[1440,900],[640,720]]) {
      await b.call('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false})
      const measure=await b.evaluate('({width:innerWidth,height:innerHeight,ratio:devicePixelRatio,overflow:document.documentElement.scrollWidth>innerWidth,button:document.querySelector("button").getBoundingClientRect().height,email:document.querySelector("[data-account=email]").textContent})')
      expect(measure.width===width && measure.ratio===1 && !measure.overflow && measure.button>=44 && measure.email==='long.'+'x'.repeat(50)+'@example.org','窗口/完整邮箱/控件不符合')
      await b.screenshot('account-'+width)
    }
    await a.call('Page.reload')
    await until(() => a.evaluate("!!document.querySelector('[data-account=email]')"))
    await a.evaluate("window.dispatchEvent(new Event('pagehide'))")
    expect(await a.evaluate("document.documentElement.classList.contains('identity-unverified')"),'pagehide未同步隐藏')
    await a.evaluate("window.dispatchEvent(new Event('pageshow'))")
    await until(() => a.evaluate("!!document.querySelector('[data-account=email]') && !document.documentElement.classList.contains('identity-unverified')"))
    checks.push('独立Edge配置各见本人；1280/1440/640、100%、长邮箱及44px按钮；刷新/pagehide/pageshow恢复')
    // 在真实响应到达浏览器后，向应用模拟丢失响应；Cookie由浏览器真实处理。
    await a.evaluate(`window.nativeFetch=window.fetch; window.authWrites=0;
      window.fetch=async (...args)=>{const r=await window.nativeFetch(...args);if(args[0]==='/api/auth/logout'){window.authWrites++;throw new TypeError('fixture withheld response')}return r}`)
    await a.logout()
    expect(await a.evaluate('window.authWrites===1'),'退出被自动重放')
    expect(await b.evaluate("document.querySelector('[data-account=login]').textContent==='Login_乙'"),'他人被注销')
    await a.evaluate('window.fetch=window.nativeFetch')
    await a.evaluate(`window.fetch=async (...args)=>{const r=await window.nativeFetch(...args);if(args[0]==='/api/auth/login'){window.authWrites++;throw new TypeError('fixture withheld response')}return r}`)
    await a.login('login_甲')
    expect(await a.evaluate('window.authWrites===2'),'密码被自动重放')
    await a.evaluate('window.fetch=window.nativeFetch')
    checks.push('真实登录/退出后模拟向应用丢响应，context核对实际Cookie；各只POST一次；乙仍登录')
    await a.evaluate("window.fetch=async (...args)=>{if(args[0]==='/api/auth/context')throw new TypeError('fixture network failure');return window.nativeFetch(...args)};window.dispatchEvent(new Event('focus'))")
    await until(() => a.evaluate("document.body.innerText.includes('未能核实') && !document.querySelector('[data-account=email]')"))
    expect(await a.evaluate("!document.body.innerText.includes('资格已撤销')"),'网络故障误报撤销')
    await a.screenshot('context-network-failure')
    await a.evaluate("window.fetch=window.nativeFetch;[...document.querySelectorAll('button')].find(b=>b.textContent.includes('核对当前登录状态')).click()")
    await until(() => a.evaluate("!!document.querySelector('[data-account=email]')"))
    // 保存一次旧context，另一个请求退出后再释放；旧context不得回填。
    await a.evaluate(`window.holdOnce=true;window.held=false;window.fetch=async (...args)=>{
      const r=await window.nativeFetch(...args);if(args[0]==='/api/auth/context'&&window.holdOnce){window.holdOnce=false;window.held=true;await new Promise(resolve=>window.releaseOld=resolve)}return r};window.dispatchEvent(new Event('focus'))`)
    await until(() => a.evaluate('window.held'))
    await a.evaluate(`(async()=>{const c=await (await window.nativeFetch('/api/auth/csrf')).json();await window.nativeFetch('/api/auth/logout',{method:'POST',headers:{'X-CSRFToken':c.data.csrf_token,'Content-Type':'application/json'},body:'{}'});window.dispatchEvent(new Event('pageshow'))})()`)
    await a.readyLogin()
    await a.evaluate('window.releaseOld();window.fetch=window.nativeFetch')
    await pause(200)
    expect(await a.evaluate("!document.querySelector('[data-account=email]') && location.pathname==='/login'"),'旧响应回填本人')
    await a.call('Page.navigate',{url:base+'/account'})
    await a.readyLogin()
    checks.push('身份核实网络失败清内容/可重试；真实context晚响应在退出后释放不回填；退出后深链接拒绝')
    await a.login('login_甲')
  }
  await a.logout()
  if (mode !== '--smoke') {
    await a.login('login_甲')
    await a.call('Page.navigate',{url:base+'/setup'})
    await until(() => a.evaluate("location.pathname==='/setup' && !!document.querySelector('main button')"))
    await a.evaluate(`(async()=>{const c=await (await fetch('/api/auth/csrf')).json();await fetch('/api/auth/logout',{method:'POST',headers:{'X-CSRFToken':c.data.csrf_token,'Content-Type':'application/json'},body:'{}'});history.back()})()`)
    await a.readyLogin()
    expect(await a.evaluate("!document.querySelector('[data-account=email]')"),'历史后退回填本人')
    checks.push('保存账号页历史→另一页面真实退出→浏览器history.back：先核实并回登录，无旧内容')
  }
  await a.call('Page.navigate',{url:base+'/account'}); await a.readyLogin()
  const safety=await a.evaluate("({storage:localStorage.length+sessionStorage.length,url:location.pathname,personal:!!document.querySelector('[data-account=email]'),password:document.getElementById('password').value})")
  expect(safety.storage===0 && !safety.personal && safety.password==='','退出/持久存储边界失败')
  await a.screenshot('logout-login')
  checks.push('明确退出后Cookie保护请求401，深链接/重新打开回登录，持久存储为空')
  const httpStatus=await a.evaluate("(async()=>{const r=await fetch('/api/me/account');return {status:r.status,cache:r.headers.get('Cache-Control')}})()")
  expect(httpStatus.status===401 && httpStatus.cache==='no-store','退出后API或缓存边界失败')
  await writeFile(path.join(output,'results.json'),JSON.stringify({version,checks,safety,httpStatus,mode:'开发自检；模拟故障明确标注；不是新聊天评审或A人工接受'},null,2))
  console.log(JSON.stringify({version,checks,safety,httpStatus},null,2))
} catch(error) {
  if(a) {
    await a.screenshot('failure')
    await writeFile(path.join(output,'failure.json'),JSON.stringify({error:error.message,page:await a.evaluate('({url:location.pathname,text:document.body.innerText,focus:document.activeElement.id})')},null,2))
  }
  throw error
} finally { if(a) await a.close();if(b) await b.close() }

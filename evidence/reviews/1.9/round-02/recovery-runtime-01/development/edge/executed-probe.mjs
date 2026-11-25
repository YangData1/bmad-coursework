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
  const profile = await mkdtemp(path.resolve('.analysis/edge-fix19-public-'))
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


const workspace = globalThis.process.argv[4], checks=[]
let old, resetter, head
const observe = browser => browser.evaluate("({path:location.pathname,email:!!document.getElementById('reset-email'),code:!!document.getElementById('reset-code'),password:!!document.getElementById('reset-password'),modal:!!document.querySelector('dialog')?.open})")
const context = browser => browser.evaluate("fetch('/api/auth/context').then(async r=>{const p=await r.json();return {status:r.status,code:p.code,account_id:p.data?.account?.account_id}})")
async function click(browser,text){await browser.evaluate('[...document.querySelectorAll("a,button")].find(x=>x.textContent.trim()==='+JSON.stringify(text)+').focus()');await browser.key('Enter','Enter',13)}
async function codeFor(){const inbox=JSON.parse(await readFile(path.join(workspace,'private-password-reset-inbox.json'),'utf8'));return inbox.findLast(x=>x.recipient==='review-fictional-1@example.org').code}
async function enterCode(browser){await browser.fill('reset-code',await codeFor());await browser.key('Tab','Tab',9);await browser.key('Enter','Enter',13)}
async function enterPassword(browser,password){await browser.fill('reset-password',password);await browser.key('Tab','Tab',9);await browser.key('Enter','Enter',13)}
try {
  old=await open();resetter=await open();head=await open()
  const version=await old.call('Browser.getVersion')
  await old.login('Review_甲');await head.login('Review_主管')
  await resetter.call('Page.navigate',{url:base+'/password-reset'})
  await until(()=>resetter.evaluate("!!document.getElementById('reset-email')"))
  await resetter.fill('reset-email','review-fictional-1@example.org');await resetter.key('Tab','Tab',9);await resetter.key('Enter','Enter',13)
  await until(()=>resetter.evaluate("!!document.getElementById('reset-code')&&!document.querySelector('fieldset').disabled"))
  await enterCode(resetter);await until(()=>resetter.evaluate("!!document.getElementById('reset-password')&&!document.querySelector('fieldset').disabled"))
  await enterPassword(resetter,newPassword);await resetter.readyLogin()
  await old.evaluate("window.dispatchEvent(new Event('focus'))")
  await until(()=>old.evaluate("location.pathname==='/login'&&document.querySelector('dialog')?.open"))
  expect((await context(old)).code==='SESSION_RESET','初始旧Cookie应拒绝')
  // 明确拒绝清理时不能谎称已关闭；恢复后由本人再次点击。
  await old.evaluate("window.nativeFetch=window.fetch;window.cleanupWrites=0;window.fetch=async(...args)=>{if(args[0]==='/api/auth/logout'){window.cleanupWrites++;return new Response(JSON.stringify({ok:false,code:'CSRF_INVALID',message:'明确虚构CSRF拒绝'}),{status:422,headers:{'Content-Type':'application/json'}})}return window.nativeFetch(...args)}")
  await click(old,'关闭提醒')
  await until(()=>old.evaluate("document.querySelector('dialog')?.open&&document.querySelector('dialog').innerText.includes('未能确认')"))
  expect(await old.evaluate('window.cleanupWrites===1'),'清理拒绝自动重放')
  expect((await context(old)).code==='SESSION_RESET','清理被拒绝不应隐藏失效Cookie')
  await old.evaluate('window.fetch=window.nativeFetch')
  await click(old,'关闭提醒');await until(()=>old.evaluate("!document.querySelector('dialog')?.open&&!document.querySelector('fieldset').disabled&&document.body.innerText.includes('当前浏览器已退出登录')"))
  const cleared=await context(old);expect(cleared.status===401&&cleared.code==='LOGIN_REQUIRED','关闭后当前Cookie未清理')
  checks.push('旧Cookie先SESSION_RESET/旧内容清除；清理被CSRF拒绝仅一次POST/保留错误和提醒，手动恢复后清理当前Cookie，仍401无登录')
  await click(old,'通过当前邮箱找回密码');await until(()=>old.evaluate("!!document.getElementById('reset-email')"))
  await old.fill('reset-email','review-fictional-1@example.org')
  await old.evaluate("window.dispatchEvent(new Event('focus'));window.dispatchEvent(new Event('pageshow'))")
  await pause(350)
  expect((await observe(old)).email&&await old.evaluate("document.getElementById('reset-email').value==='review-fictional-1@example.org'"),'邮箱填写步骤切回丢失')
  await old.call('Page.navigate',{url:base+'/password-reset'});await until(()=>old.evaluate("!!document.getElementById('reset-email')"))
  expect(!(await observe(old)).modal,'直接重开公共页重复提醒')
  // 同一账号60秒仍由正式服务器规则执行，不改时钟/数据库/业务数值。
  const cooldownWaitStarted=Date.now()
  await old.fill('reset-email','review-fictional-1@example.org');await old.key('Tab','Tab',9);await old.key('Enter','Enter',13)
  for(let n=0;n<140;n++){
    if(await old.evaluate("!!document.getElementById('reset-code')"))break
    if(await old.evaluate("!!document.querySelector('.password-reset button[type=submit]:not(:disabled)')"))await click(old,'获取找回验证码')
    await pause(500)
  }
  await until(()=>old.evaluate("!!document.getElementById('reset-code')&&!document.querySelector('fieldset').disabled"))
  const cooldownWaitMs=Date.now()-cooldownWaitStarted
  await old.evaluate("window.dispatchEvent(new Event('pagehide'));window.dispatchEvent(new Event('pageshow'));window.dispatchEvent(new Event('focus'))")
  await pause(350);expect((await observe(old)).code&&!(await observe(old)).modal,'验证码步骤切回销毁flow')
  // 真实正确码已消费，但响应尚未交给Vue；切回不能因同一旧事件丢弃grant响应。
  await old.evaluate("window.nativeFetch=window.fetch;window.verifyHeld=false;window.verifyWrites=0;window.fetch=async(...args)=>{const r=await window.nativeFetch(...args);if(String(args[0]).endsWith('/password-reset/verify')){window.verifyWrites++;window.verifyHeld=true;await new Promise(resolve=>window.releaseVerify=resolve)}return r}")
  await enterCode(old);await until(()=>old.evaluate('window.verifyHeld'))
  await old.evaluate("window.dispatchEvent(new Event('focus'));window.dispatchEvent(new Event('pageshow'))")
  await pause(350);expect((await observe(old)).code,'在途验证切回离开P03')
  await old.evaluate('window.releaseVerify();window.fetch=window.nativeFetch')
  await until(()=>old.evaluate("!!document.getElementById('reset-password')&&!document.querySelector('fieldset').disabled"))
  expect(await old.evaluate('window.verifyWrites===1'),'验证被自动重放')
  await old.evaluate("window.dispatchEvent(new Event('pagehide'));window.dispatchEvent(new Event('pageshow'));window.dispatchEvent(new Event('focus'))")
  await pause(350);expect((await observe(old)).password&&!(await observe(old)).modal,'新密码步骤切回销毁grant')
  await old.screenshot('public-new-password-after-return')
  await enterPassword(old,originalPassword);await old.readyLogin()
  expect(await old.evaluate("document.body.innerText.includes('密码已重置')"),'旧浏览器再次重置未成功回P01')
  await old.fill('identifier','Review_甲');await old.fill('password',originalPassword);await old.key('Tab','Tab',9);await old.key('Enter','Enter',13)
  await until(()=>old.evaluate("location.pathname==='/account'&&!!document.querySelector('[data-account=email]')"))
  const own=await context(old), other=await context(head)
  expect(own.account_id===2&&other.account_id===1,'清理当前旧Cookie影响原ID或其他账号会话')
  await old.screenshot('recovered-original-account')
  checks.push('关闭后公共P03点击/focus/pageshow/直接重开稳定；同账号再次发码遵守真实60秒，验证码步骤/真实验证响应在途/新密码步骤切回均保持；仅一次验证，第二次正常改密/原ID2登录，head其他会话保持')
  await writeFile(path.join(output,'results.json'),JSON.stringify({version,checks,cleared,cooldownWaitMs,own,other,real_mail_attempts:0,independent_recheck:false,human_acceptance:null},null,2)+'\n')
  console.log(JSON.stringify({version,checks,cleared,cooldownWaitMs,own,other},null,2))
}catch(error){for(const [name,browser] of [['old',old],['resetter',resetter],['head',head]])if(browser){await browser.evaluate("document.querySelectorAll('input').forEach(x=>x.value='')").catch(()=>{});await browser.screenshot('failure-'+name);await writeFile(path.join(output,'failure-'+name+'.json'),JSON.stringify(await browser.evaluate("({path:location.pathname,text:document.querySelector('main')?.innerText})"),null,2))}throw error}
finally{for(const b of [old,resetter,head])if(b)await b.close()}

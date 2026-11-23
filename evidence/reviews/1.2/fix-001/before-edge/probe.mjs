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
const checks=[]
try {
  a=await open()
  const version=await a.call('Browser.getVersion')
  const beforeMode=process.argv.includes('--expect-before')
  const variants=beforeMode ? ['success'] : ['success','unknown-login','unknown-logout','fresh-failure','twice-suspended']
  for (const variant of variants) {
    await a.call('Page.navigate',{url:base+'/login'})
    await a.readyLogin()
    if(variant==='unknown-logout') await a.login('Login_甲')
    await a.evaluate(`window.nativeFetch=window.fetch;window.contextHeld=false;window.contextDelivered=false;
      window.holdNext=false;window.contexts=0;window.loginPosts=0;window.logoutPosts=0;window.secondHeld=false;
      window.variant=${JSON.stringify(variant)};
      window.fetch=async (...args)=>{
        const r=await window.nativeFetch(...args);
        const kind=args[0]==='/api/auth/login'?'login':args[0]==='/api/auth/logout'?'logout':null;
        if(kind){window[kind+'Posts']++;window.holdNext=true;
          if(window.variant==='unknown-'+kind)throw new TypeError('fixture withheld response')}
        if(args[0]==='/api/auth/context'){
          window.contexts++;
          if(window.holdNext){window.holdNext=false;window.contextHeld=true;
            await new Promise(resolve=>window.releaseContext=resolve);window.contextDelivered=true}
          else if(window.contexts===2 && window.variant==='fresh-failure')throw new TypeError('fixture context unavailable');
          else if(window.contexts===2 && window.variant==='twice-suspended'){
            window.secondHeld=true;await new Promise(resolve=>window.releaseSecond=resolve)}
        }
        return r
      }`)
    if(variant==='unknown-logout') {
      await a.evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='退出登录').focus()")
    } else {
      await a.fill('identifier','Login_甲');await a.fill('password','FictionalAuth_甲')
    }
    await a.key('Enter','Enter',13)
    await until(()=>a.evaluate('window.contextHeld'))
    // 与首轮评审一致：POST已经真实完成，后续context已到浏览器但尚未交给应用。
    await a.evaluate("window.dispatchEvent(new Event('pagehide'));window.dispatchEvent(new Event('pageshow'))")
    const during=await a.evaluate("({personal:!!document.querySelector('[data-account=email]'),mask:document.documentElement.classList.contains('identity-unverified'),password:document.getElementById('password')?.value||''})")
    expect(!during.personal && during.mask && during.password==='','核实前展示旧内容或未清密码')
    await a.evaluate('window.releaseContext()')
    await until(()=>a.evaluate('window.contextDelivered'))
    if(beforeMode) {
      await pause(700)
      const page=await a.evaluate("({path:location.pathname,disabled:document.querySelector('fieldset')?.disabled,retry:[...document.querySelectorAll('button')].some(b=>b.textContent.includes('核对当前登录状态')),personal:!!document.querySelector('[data-account=email]'),mask:document.documentElement.classList.contains('identity-unverified'),loginPosts:window.loginPosts,contexts:window.contexts})")
      const server=await a.evaluate("(async()=>{const r=await window.nativeFetch('/api/auth/context');return {status:r.status,cache:r.headers.get('Cache-Control')}})()")
      expect(page.path==='/login'&&page.disabled&&!page.retry&&!page.personal&&page.mask&&page.loginPosts===1&&server.status===200,'未复现首轮P2')
      await a.screenshot('before-stuck-login')
      checks.push({variant,reproduced:true,during,page,server})
      break
    }
    if(variant==='twice-suspended') {
      await until(()=>a.evaluate('window.secondHeld'))
      await a.evaluate("window.dispatchEvent(new Event('pagehide'));window.dispatchEvent(new Event('pageshow'));window.releaseSecond()")
    }
    if(['fresh-failure','twice-suspended'].includes(variant)) {
      await until(()=>a.evaluate("[...document.querySelectorAll('button')].some(b=>b.textContent.includes('核对当前登录状态')&&!b.disabled)"))
      const failed=await a.evaluate("({personal:!!document.querySelector('[data-account=email]'),text:document.querySelector('main').innerText,mask:document.documentElement.classList.contains('identity-unverified'),loginPosts:window.loginPosts,contexts:window.contexts})")
      expect(!failed.personal&&!failed.mask&&failed.loginPosts===1,'失败无恢复入口或泄露本人内容')
      await a.screenshot(variant+'-retry')
      await a.evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent.includes('核对当前登录状态')).focus()")
      await a.key('Enter','Enter',13)
    }
    if(variant==='unknown-logout') await a.readyLogin()
    else await until(()=>a.evaluate("location.pathname==='/account'&&!!document.querySelector('[data-account=email]')&&!document.documentElement.classList.contains('identity-unverified')"))
    const page=await a.evaluate("({path:location.pathname,login:document.querySelector('[data-account=login]')?.textContent,personal:!!document.querySelector('[data-account=email]'),mask:document.documentElement.classList.contains('identity-unverified'),loginPosts:window.loginPosts,logoutPosts:window.logoutPosts,contexts:window.contexts})")
    expect(!page.mask && (variant==='unknown-logout'?page.logoutPosts===1&&!page.personal:page.loginPosts===1&&page.login==='Login_甲'),'未收口或POST被重放')
    expect(page.contexts>=2,'没有废旧后重新核实')
    await a.screenshot(variant+'-recovered')
    checks.push({variant,during,page,recoveredWithoutRefresh:true})
    await a.evaluate('window.fetch=window.nativeFetch')
    if(variant!=='unknown-logout')await a.logout()
  }
  const homes=[]
  for(const route of ['/','/setup']) {
    await a.call('Page.navigate',{url:base+route})
    await until(()=>a.evaluate("document.body.innerText.includes('应用基础已连接')"))
    const text=await a.evaluate("document.querySelector('main').innerText")
    expect(beforeMode?text.includes('密码登录尚未交付'):!text.includes('密码登录尚未交付')&&text.includes('查看本人身份摘要并退出登录'),'首页能力提示不符')
    expect(text.includes('共享与管理功能保持关闭')&&text.includes('尚未建立主管理员'),'bootstrap边界丢失')
    await a.screenshot(route==='/'?'home':'setup')
    homes.push({route,text})
  }
  await writeFile(path.join(output,'result.json'),JSON.stringify({version,checks,homes,
    expectedBefore:beforeMode,isolation:'test临时库/MockSMTP/真实注册API/CSRF，bootstrap本人范围；真实SMTP0次',
    simulation:'真实Edge/HTTP/Cookie/键盘；只延迟响应交给应用、模拟故障和pagehide/pageshow；非A人工切换验收',humanAcceptance:null},null,2))
  console.log(JSON.stringify({version,checks,homeCount:homes.length},null,2))
} catch(error) {
  if(a){await a.screenshot('failure');await writeFile(path.join(output,'failure.json'),JSON.stringify({error:error.message,page:await a.evaluate('({path:location.pathname,text:document.body.innerText})')},null,2))}
  throw error
} finally {if(a)await a.close()}

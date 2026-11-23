// 实际稳定Edge/CDP；仅连接test隔离worker，随机口令从进程环境读取，不记录。
import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import { mkdir, mkdtemp, readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
const [base, output, mode] = process.argv.slice(2)
const password = process.env.MEMBERSHIP_TEST_PASSWORD
if (!password) throw new Error('缺少本机隔离登录前置')
const executable = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe','C:/Program Files/Microsoft/Edge/Application/msedge.exe'].find(existsSync)
if (!executable) throw new Error('未找到稳定Edge')
await mkdir(output,{recursive:true})
const pause = ms => new Promise(r=>setTimeout(r,ms))
async function until(fn) {
  const deadline=Date.now()+15000
  while(Date.now()<deadline) { try { if(await fn()) return } catch {} await pause(70) }
  throw new Error('等待页面状态超时')
}
function expect(value,message) { if(!value) throw new Error(message) }
async function open() {
  const profile=await mkdtemp(path.resolve('.analysis/edge-membership-'))
  const child=spawn(executable,['--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check','--remote-debugging-port=0',`--user-data-dir=${profile}`,'about:blank'],{windowsHide:true,stdio:'ignore'})
  let port
  await until(async()=>{try {port=(await readFile(path.join(profile,'DevToolsActivePort'),'utf8')).split('\n')[0];return !!port}catch{return false}})
  const target=await(await fetch(`http://127.0.0.1:${port}/json/new?${encodeURIComponent(base+'/login')}`,{method:'PUT'})).json()
  const socket=new WebSocket(target.webSocketDebuggerUrl)
  await new Promise((r,j)=>{socket.onopen=r;socket.onerror=j})
  let next=0;const pending=new Map()
  socket.onmessage=event=>{const result=JSON.parse(event.data),entry=pending.get(result.id);if(!entry)return;pending.delete(result.id);clearTimeout(entry.timer);if(result.error)entry.reject(new Error(result.error.message));else entry.resolve(result.result)}
  function call(method,params={}){return new Promise((resolve,reject)=>{const id=++next,timer=setTimeout(()=>{pending.delete(id);reject(new Error(method+'超时'))},15000);pending.set(id,{resolve,reject,timer});socket.send(JSON.stringify({id,method,params}))})}
  async function evaluate(expression){const r=await call('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});if(r.exceptionDetails)throw new Error('浏览器检查表达式失败');return r.result.value}
  async function key(key,code,windowsVirtualKeyCode,modifiers=0){for(const type of ['keyDown','keyUp'])await call('Input.dispatchKeyEvent',{type,key,code,windowsVirtualKeyCode,modifiers,...(key==='Enter'&&type==='keyDown'?{text:'\r'}:{})})}
  async function fill(id,value){await evaluate(`document.getElementById(${JSON.stringify(id)}).focus()`);await key('a','KeyA',65,2);await call('Input.insertText',{text:value})}
  async function click(text){expect(await evaluate(`(()=>{const e=[...document.querySelectorAll('button,a')].find(e=>e.textContent.trim()===${JSON.stringify(text)});if(!e)return false;e.focus();return true})()`),'未找到操作：'+text);await key('Enter','Enter',13)}
  async function login(name){await until(()=>evaluate("!!document.getElementById('identifier') && !document.querySelector('fieldset').disabled"));await fill('identifier',name);await fill('password',password);await key('Enter','Enter',13);await until(()=>evaluate("location.pathname==='/account' && !!document.querySelector('[data-account=email]')"));await click('成员资格');await ready()}
  async function ready(){await until(()=>evaluate("location.pathname==='/membership' && !!document.getElementById('application-result')"))}
  async function logout(){await click('退出登录');await until(()=>evaluate("location.pathname==='/login' && !!document.getElementById('identifier') && !document.querySelector('fieldset').disabled"))}
  async function screenshot(name){await writeFile(path.join(output,name+'.png'),Buffer.from((await call('Page.captureScreenshot',{format:'png'})).data,'base64'))}
  await call('Page.enable');await call('Network.enable');await call('Emulation.setDeviceMetricsOverride',{width:1280,height:720,deviceScaleFactor:1,mobile:false})
  return {call,evaluate,key,fill,click,login,ready,logout,screenshot,async close(){socket.close();child.kill()}}
}
const checks=[],measurements=[]
let a,b
try {
  a=await open();const version=await a.call('Browser.getVersion')
  await a.login(mode==='--smoke'?'Apply_开发':'Apply_新')
  expect(await a.evaluate("document.body.innerText.includes('尚未申请') && !document.body.innerText.includes('服务器列表') && !document.body.innerText.includes('账号查找')"),'未申请或导航边界失败')
  await a.click('提交成员资格申请')
  await until(()=>a.evaluate("document.activeElement.id==='platform_account' && document.getElementById('platform_account').getAttribute('aria-invalid')==='true'"))
  await a.fill('platform_account','  New_X x  ');await a.key('Tab','Tab',9)
  expect(await a.evaluate("document.activeElement.id==='research_group'"),'Tab未到课题组')
  await a.call('Input.insertText',{text:'虚构申请组'});await a.key('Tab','Tab',9)
  expect(await a.evaluate("document.activeElement.type==='submit'"),'Tab未到提交')
  await a.screenshot('first-form-1280')
  await a.key('Enter','Enter',13)
  await until(()=>a.evaluate("document.body.innerText.includes('待审核') && !document.getElementById('platform_account')"))
  const saved=await a.evaluate("(async()=>{const r=await fetch('/api/me/membership-application');const p=await r.json();return {cache:r.headers.get('Cache-Control'),data:p.data}})()")
  expect(saved.cache==='no-store'&&saved.data.account.membership_status==='none'&&saved.data.application.platform_account==='New_X x'&&saved.data.application.version===1,'首次保存不符合')
  await a.call('Page.reload');await a.ready()
  expect(await a.evaluate("document.querySelector('[data-application=platform]').textContent==='New_X x'"),'刷新未持久')
  await a.logout();await a.login(mode==='--smoke'?'Apply_开发':'Apply_新')
  expect(await a.evaluate("document.body.innerText.includes('待审核')"),'重登未持久')
  await a.screenshot('pending-1280')
  checks.push('真实注册前置→键盘本人导航/空字段焦点/Tab/Enter→首次pending→刷新/退出重登；none保持/no-store/无共享入口')
  if(mode!=='--smoke') {
    b=await open();await b.login('Apply_有效')
    expect(await b.evaluate("document.body.innerText.includes('当前成员资格有效') && !document.getElementById('platform_account')"),'active自行重申入口错误')
    const privacy=await b.evaluate(`(async()=>{const r=await fetch('/api/me/membership-application?account_id=${saved.data.account.account_id}');return {status:r.status,text:await r.text()}})()`)
    expect(privacy.status===422&&!privacy.text.includes('虚构申请组'),'普通成员伪造他人申请泄露')
    await b.screenshot('active-fixture');await b.logout();await b.login('Apply_他')
    expect(await b.evaluate("document.body.innerText.includes('PRIVATE_OTHER_REASON_仅本人')"),'独立本人原因错误')
    expect(await a.evaluate("!document.body.innerText.includes('PRIVATE_OTHER_REASON_仅本人')"),'独立会话原因串号')
    await a.logout();await a.login('Apply_拒')
    expect(await a.evaluate("document.querySelector('[data-application=reason]').textContent.includes('<script>fixture_text_only</script>') && !document.querySelector('[data-application=reason] script')"),'原因未转义')
    for(const [width,height]of [[1280,720],[1440,900],[640,720]]){
      await a.call('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false})
      await a.fill('platform_account','Long_X Aa '+'长'.repeat(200));await a.fill('research_group','虚构长课题组'.repeat(40))
      const m=await a.evaluate("({width:innerWidth,height:innerHeight,ratio:devicePixelRatio,overflow:document.documentElement.scrollWidth>innerWidth,input:[...document.querySelectorAll('input')].map(e=>({height:e.getBoundingClientRect().height,length:e.value.length,scrollable:e.scrollWidth>=e.clientWidth})),reason:document.querySelector('[data-application=reason]').textContent.length})")
      await writeFile(path.join(output,'measurement-'+width+'.json'),JSON.stringify(m,null,2)+'\n')
      expect(m.width===width&&m.height===height&&m.ratio===1&&!m.overflow&&m.input.every(e=>e.height>=44&&e.scrollable)&&m.reason>400,'窗口/长文本/控件不符合')
      measurements.push(m);await a.screenshot('rejected-form-'+width)
    }
    await a.call('Emulation.setDeviceMetricsOverride',{width:1280,height:720,deviceScaleFactor:1,mobile:false})
    await a.evaluate("window.nativeFetch=window.fetch;window.writes=0;window.fetch=async(...args)=>{const r=await window.nativeFetch(...args);if(args[0]==='/api/me/membership-application'&&args[1]?.method==='POST'){window.writes++;throw new TypeError('fixture lost response')}return r}")
    await a.click('补正后重新提交')
    await until(()=>a.evaluate("document.body.innerText.includes('暂未确认提交结果')"))
    expect(await a.evaluate("window.writes===1 && !document.getElementById('platform_account')"),'结果不明自动重放或允许覆盖')
    await a.screenshot('unknown-submission')
    await a.evaluate('window.fetch=window.nativeFetch');await a.click('核对本人当前申请');await a.ready()
    expect(await a.evaluate("document.body.innerText.includes('待审核')&&!document.querySelector('[data-application=reason]')&&window.writes===1"),'补正核对没有清旧原因或重复POST')
    const corrected=await a.evaluate("(async()=> (await (await fetch('/api/me/membership-application')).json()).data.application)()")
    expect(corrected.version===4&&corrected.reason===null&&corrected.platform_account.startsWith('Long_X Aa '),'补正版本/内容错误')
    checks.push('active/rejected合法fixture、独立会话本人隐私；1280/1440/640与长原因转义、输入可完整滚动；补正真实保存后模拟丢响应→手动GET，POST一次，旧原因清除')
    await a.logout();await a.login('Apply_撤')
    expect(await a.evaluate("document.body.innerText.includes('成员资格已撤销')&&document.body.innerText.includes('旧申请通过不代表当前资格有效')&&!!document.getElementById('platform_account')"),'撤销/历史approved混淆')
    await a.screenshot('revoked-fixture-before')
    await a.click('提交原账号重新申请');await until(()=>a.evaluate("document.body.innerText.includes('待审核')&&!document.getElementById('platform_account')"))
    const revoked=await a.evaluate("(async()=> (await (await fetch('/api/me/membership-application')).json()).data)()")
    expect(revoked.account.membership_status==='revoked'&&revoked.application.version===4&&revoked.account.role==='member','重申授资格/角色或版本错误')
    await a.screenshot('revoked-pending')
    await a.click('我的账号');await until(()=>a.evaluate("!!document.querySelector('[data-account=email]')"))
    expect(await a.evaluate("document.body.innerText.includes('成员资格已撤销')"),'P05摘要不一致')
    await a.click('成员资格');await a.ready()
    await a.evaluate("window.nativeFetch=window.fetch;window.fetch=async(...args)=>{if(args[0]==='/api/me/membership-application')throw new TypeError('fixture read failure');return window.nativeFetch(...args)};window.dispatchEvent(new Event('focus'))")
    await until(()=>a.evaluate("document.body.innerText.includes('未能读取本人当前申请')"))
    expect(await a.evaluate("!document.body.innerText.includes('尚未申请')&&!document.querySelector('[data-application=platform]')"),'读取失败伪报空或旧内容保留')
    await a.screenshot('read-failure');await a.evaluate('window.fetch=window.nativeFetch');await a.click('核对本人当前申请');await a.ready()
    // 截住旧申请响应，真实退出后释放；旧原因/资料不能回填。
    await a.evaluate("window.held=false;window.once=true;window.fetch=async(...args)=>{const r=await window.nativeFetch(...args);if(args[0]==='/api/me/membership-application'&&window.once){window.once=false;window.held=true;await new Promise(resolve=>window.releaseOld=resolve)}return r};window.dispatchEvent(new Event('focus'))")
    await until(()=>a.evaluate('window.held'))
    await a.evaluate("(async()=>{const c=await(await window.nativeFetch('/api/auth/csrf')).json();await window.nativeFetch('/api/auth/logout',{method:'POST',headers:{'X-CSRFToken':c.data.csrf_token,'Content-Type':'application/json'},body:'{}'});window.dispatchEvent(new Event('pageshow'))})()")
    await until(()=>a.evaluate("location.pathname==='/login'&&!!document.getElementById('identifier')"))
    await a.evaluate('window.releaseOld();window.fetch=window.nativeFetch');await pause(200)
    expect(await a.evaluate("!document.querySelector('[data-application=platform]') && !document.body.innerText.includes('FixturePlatform-2')"),'旧申请回填')
    await a.call('Page.navigate',{url:base+'/membership'});await until(()=>a.evaluate("location.pathname==='/login'"))
    checks.push('revoked/历史approved合法fixture→真实原账号重申，资格保持revoked/P05一致；读取失败不是空、手动恢复；旧申请晚响应在真实退出后不回填/深链接回登录')
  }
  const safety=await a.evaluate("({storage:localStorage.length+sessionStorage.length,url:location.pathname})")
  expect(safety.storage===0,'敏感数据进入持久存储')
  await writeFile(path.join(output,'results.json'),JSON.stringify({version,checks,measurements,safety,fixture_limit:'状态fixture不是实际审核/撤销；自动技术自检不是人工接受或独立评审'},null,2)+'\n')
  console.log(JSON.stringify({version,checks,measurements,safety},null,2))
} catch(error) {
  if(a){await a.screenshot('failure');await writeFile(path.join(output,'failure.json'),JSON.stringify({error:error.message,page:await a.evaluate('({url:location.pathname,text:document.body.innerText,focus:document.activeElement.id})')},null,2)+'\n')}
  throw error
} finally {if(a)await a.close();if(b)await b.close()}

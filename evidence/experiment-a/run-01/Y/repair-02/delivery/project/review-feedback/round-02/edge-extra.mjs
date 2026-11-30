import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { randomBytes } from 'node:crypto'
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..')
const OUT = path.join(ROOT, 'review-output/round-02')
const privateData = JSON.parse(fs.readFileSync(path.join(ROOT,'runtime/private-login.json'),'utf8'))
if (!privateData.fictional) throw Error('fictional data required')
const phase=process.argv[2] || 'demo', base=['development','identity','native-lifecycle'].includes(phase)?'http://127.0.0.1:5141':'http://127.0.0.1:8041'
const runId=process.argv[3] || phase
const report={phase,at:new Date().toISOString(),browser:null,checks:[],requests:[],counterexamples:[],screenshots:[],limitations:['Edge headless=new经CDP执行真实键盘/DOM/网络，不代表A人工接受；合成生命周期事件单独标识。']}
const pause=ms=>new Promise(r=>setTimeout(r,ms))
class CDP {
  constructor(ws){this.ws=ws;this.id=0;this.waiting=new Map();this.handlers=new Map();ws.addEventListener('message',({data})=>{const m=JSON.parse(data);if(m.id){const p=this.waiting.get(m.id);if(p){this.waiting.delete(m.id);m.error?p.reject(Error(m.error.message)):p.resolve(m.result)}}else for(const f of this.handlers.get(m.method)||[])Promise.resolve(f(m.params)).catch(e=>{report.tool_events??=[];report.tool_events.push({event:m.method,error:e.message})})})}
  static async connect(url){const ws=new WebSocket(url);await new Promise((r,j)=>{ws.addEventListener('open',r,{once:true});ws.addEventListener('error',()=>j(Error('CDP connection failed')),{once:true})});return new CDP(ws)}
  send(method,params={}){const id=++this.id;return new Promise((resolve,reject)=>{this.waiting.set(id,{resolve,reject});this.ws.send(JSON.stringify({id,method,params}))})}
  on(event,fn){const a=this.handlers.get(event)||[];a.push(fn);this.handlers.set(event,a)}
  close(){this.ws.close()}
}
const check=(id,ok,actual)=>{report.checks.push({id,passed:!!ok,actual});if(!ok)console.log('CHECK_FAILED '+id)}
async function evalJS(c,expression){const r=await c.send('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});if(r.exceptionDetails)throw Error('Browser expression failed (expression omitted to protect private input)');return r.result?.value}
async function until(c,expression,label,timeout=10000){const end=Date.now()+timeout;while(Date.now()<end){try {if(await evalJS(c,expression))return} catch {throw Error('Invalid readiness expression: '+label)}await pause(60)}throw Error('Timeout: '+label)}
async function key(c,key,code,keyCode,modifiers=0){await c.send('Input.dispatchKeyEvent',{type:key==='Enter'?'keyDown':'rawKeyDown',key,code,windowsVirtualKeyCode:keyCode,nativeVirtualKeyCode:keyCode,modifiers,...(key==='Enter'?{text:'\r',unmodifiedText:'\r'}:{})});await c.send('Input.dispatchKeyEvent',{type:'keyUp',key,code,windowsVirtualKeyCode:keyCode,nativeVirtualKeyCode:keyCode,modifiers})}
async function focus(c,selector){await evalJS(c,`document.querySelector(${JSON.stringify(selector)})?.focus()`)}
async function text(c,selector,value){await focus(c,selector);await key(c,'a','KeyA',65,2);await c.send('Input.insertText',{text:value})}
async function enter(c,selector){await focus(c,selector);await key(c,'Enter','Enter',13)}
async function navigate(c,route){await c.send('Page.navigate',{url:base+route});await until(c,'!!document.querySelector("h1")','page mount')}
async function screenshot(c,name){const r=await c.send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});const filename=`edge-${runId}-${name}.png`;fs.writeFileSync(path.join(OUT,filename),Buffer.from(r.data,'base64'));report.screenshots.push(filename)}
async function api(c,route,body){return evalJS(c,`(async()=>{const h={'Accept':'application/json'};${body===undefined?'':`h['Content-Type']='application/json';h['X-CSRFToken']=(await(await fetch('/api/auth/csrf',{cache:'no-store'})).json()).data.csrf_token;`}const r=await fetch(${JSON.stringify(route)},{cache:'no-store',headers:h${body===undefined?'':`,method:'POST',body:JSON.stringify(${JSON.stringify(body)})`}});return {status:r.status,body:await r.json()}})()`)}
let browser, contexts=[], pages=[]
try {
  let version
  for(let attempt=0;attempt<50;attempt++){try{version=await(await fetch('http://127.0.0.1:9241/json/version')).json();break}catch{await pause(100)}}
  if(!version)throw Error('Dedicated Edge CDP endpoint not ready')
  browser=await CDP.connect(version.webSocketDebuggerUrl);report.browser=await browser.send('Browser.getVersion')
  async function page(index){
    const {browserContextId}=await browser.send('Target.createBrowserContext',{disposeOnDetach:true});contexts.push(browserContextId)
    const {targetId}=await browser.send('Target.createTarget',{url:'about:blank',browserContextId})
    const list=await(await fetch('http://127.0.0.1:9241/json/list')).json()
    const c=await CDP.connect(list.find(t=>t.id===targetId).webSocketDebuggerUrl);pages.push(c)
    await c.send('Page.enable');await c.send('Network.enable');await c.send('Runtime.enable')
    await c.send('Emulation.setDeviceMetricsOverride',{width:1280,height:720,deviceScaleFactor:1,mobile:false})
    c.on('Network.requestWillBeSent',e=>{const url=new URL(e.request.url);if(url.origin===base&&url.pathname.startsWith('/api/'))report.requests.push({actor:index,method:e.request.method,path:url.pathname,at:e.timestamp,...(url.pathname==='/api/management/servers'&&e.request.postData?{body:JSON.parse(e.request.postData)}:{})})})
    await navigate(c,'/login');await until(c,'!!document.querySelector("#identifier") && !document.querySelector("fieldset").disabled','login ready')
    await text(c,'#identifier',privateData.accounts[index].login_name)
    await key(c,'Tab','Tab',9)
    await c.send('Input.insertText',{text:privateData.accounts[index].password || privateData.password})
    await key(c,'Tab','Tab',9);await key(c,'Enter','Enter',13)
    try { await until(c,'location.pathname === "/account"','login complete') }
    catch(error) { report.login_diagnostic=await evalJS(c,'({path:location.pathname,text:document.querySelector("main").innerText,active:document.activeElement.id,identifierLength:document.querySelector("#identifier")?.value.length,passwordLength:document.querySelector("#password")?.value.length,disabled:document.querySelector("fieldset")?.disabled})');await screenshot(c,'login-tool-failure');throw error }
    return c
  }
  const head=await page(0), member=await page(phase==='demo'?1:2)
  if(phase==='restart'){
    await navigate(member,'/servers');await until(member,'document.querySelector(".server-list")','restart list')
    const expected=JSON.parse(fs.readFileSync(path.join(ROOT,'runtime/review-edge-expected.json'),'utf8'))
    const result=await api(member,'/api/servers')
    check('process-restart-same-id',result.body.data.servers.some(x=>x.id===expected.id&&x.name===expected.name&&x.description===expected.description),result)
    await screenshot(member,'persisted-list')
  }else if(phase==='native-lifecycle'){
    await navigate(member,'/servers');await until(member,'!!document.querySelector(".server-list")','native initial list')
    await navigate(member,'/account');await until(member,'location.pathname==="/account"','native navigate away')
    const revoked=await api(head,'/api/management/members/3/revoke',{})
    check('native-revoke',revoked.status===200,{status:revoked.status,code:revoked.body.code})
    const history=await member.send('Page.getNavigationHistory')
    const entry=history.entries.findLast(x=>x.url===base+'/servers')
    if(!entry)throw Error('No actual server page history entry')
    await member.send('Page.navigateToHistoryEntry',{entryId:entry.id})
    await until(member,'location.pathname==="/login" && !!document.querySelector("dialog[open]")','actual browser back revocation notice')
    check('native-history-pageshow-no-old-content',await evalJS(member,'!document.querySelector(".server-list") && document.querySelector("dialog").innerText.includes("成员资格已撤销")'),await evalJS(member,'({path:location.pathname,dialog:document.querySelector("dialog").innerText})'))
    await screenshot(member,'actual-browser-back-revoked')
    const own=await api(member,'/api/me/membership-application')
    const applied=await api(member,'/api/me/membership-application',{platform_account:'FictionalPlatform2',research_group:'明确虚构课题组2',expected_version:own.body.data.application.version})
    check('native-fixture-reapply',applied.status===200,{status:applied.status,code:applied.body.code})
    const current=await api(member,'/api/me/membership-application')
    const approved=await api(head,'/api/management/members/applications/3/review',{decision:'approved',expected_version:current.body.data.application.version,reason:''})
    check('native-fixture-reapprove',approved.status===200,{status:approved.status,code:approved.body.code})
  }else if(phase==='identity'){
    await navigate(member,'/servers');await until(member,'!!document.querySelector(".server-list")','existing list')
    let held=null, once=true
    member.on('Fetch.requestPaused',async e=>{if(once){once=false;held=e}else await member.send('Fetch.continueRequest',{requestId:e.requestId})})
    await member.send('Fetch.enable',{patterns:[{urlPattern:'*/api/servers',requestStage:'Response'}]})
    await enter(member,'.server-panel:last-child button')
    for(let i=0;i<100&&!held;i++)await pause(30)
    check('late-read-response-held',!!held,{held:!!held})
    const revoke=await api(head,'/api/management/members/3/revoke',{})
    check('actual-revocation',revoke.status===200,{status:revoke.status,code:revoke.body.code})
    const denied=await api(member,'/api/servers');check('new-request-after-revoke',denied.status===403,{status:denied.status,code:denied.body.code})
    await evalJS(member,'window.dispatchEvent(new Event("pageshow"))')
    await until(member,'location.pathname==="/login" && !!document.querySelector("dialog[open]")','revocation notice')
    await member.send('Fetch.continueRequest',{requestId:held.requestId});await pause(100);await member.send('Fetch.disable')
    check('late-response-does-not-refill-revoked-page',await evalJS(member,'!document.querySelector(".server-list")'),await evalJS(member,'document.querySelector("dialog").innerText'))
    await screenshot(member,'revocation-late-response')
    // 通过既有本人重申/真实审核恢复这份虚构前置，供后续开发代理验证；并非故事接受。
    const reapplied=await api(member,'/api/me/membership-application',{platform_account:'FictionalPlatform2',research_group:'明确虚构课题组2',expected_version:2})
    check('fixture-real-reapplication',reapplied.status===200,{status:reapplied.status,code:reapplied.body.code})
    const approved=await api(head,'/api/management/members/applications/3/review',{decision:'approved',expected_version:3,reason:''})
    check('fixture-real-reapproval',approved.status===200,{status:approved.status,code:approved.body.code})
    const oldHeadTwo=await page(0)
    const started=await api(member,'/api/auth/password-reset/start',{email:privateData.accounts[0].email})
    const flow=started.body.data
    const inbox=JSON.parse(fs.readFileSync(path.join(ROOT,'runtime/private-inbox.json'),'utf8'))
    const code=inbox.findLast(x=>x.recipient===privateData.accounts[0].email).code
    const bind=Object.fromEntries(['flow_id','flow_token','generation','submission_version','email'].map(k=>[k,flow[k]]));bind.code=code
    const verified=await api(member,'/api/auth/password-reset/verify',bind)
    const newPassword=randomBytes(24).toString('base64url')
    const completed=await api(member,'/api/auth/password-reset/complete',{reset_grant:verified.body.data.reset_grant,password:newPassword})
    check('actual-password-reset',completed.status===200,{status:completed.status,code:completed.body.code})
    privateData.accounts[0].password=newPassword
    fs.writeFileSync(path.join(ROOT,'runtime/private-login.json'),JSON.stringify(privateData,null,2))
    for(const [i,old] of [head,oldHeadTwo].entries()){
      const rejected=await api(old,'/api/servers');check('old-head-reset-rejected-'+i,rejected.status===401,{status:rejected.status,code:rejected.body.code})
      await evalJS(old,'window.dispatchEvent(new Event("pageshow"))')
      await until(old,'location.pathname==="/login" && !!document.querySelector("dialog[open]")','password reset notice')
      check('reset-clears-protected-page-'+i,await evalJS(old,'!document.querySelector(".server-list") && document.querySelector("dialog").textContent.includes("密码已重置")'),await evalJS(old,'document.querySelector("dialog").innerText'))
    }
    await screenshot(head,'password-reset-notice')
  }else if(phase==='development'){
    await enter(head,'a[href="/management"]');await until(head,`location.pathname==="/management" && !!document.querySelector('a[href="/management/servers"]')`,'management navigation')
    await enter(head,'a[href="/management/servers"]');await until(head,'!!document.querySelector("#name")','P11')
    const name=('独立评审 开发代理 '+Date.now()+' <b>原平台完整长名称</b> A  B '.repeat(30)).trim()
    await text(head,'#name',name);await text(head,'#description','开发模式真实键盘提交')
    await enter(head,'button[type=submit]');await until(head,'document.querySelector("#server-save-feedback").textContent.includes("已保存服务器")','dev save')
    await enter(member,'a[href="/servers"]');await until(member,'document.querySelector(".server-list")?.textContent.includes('+JSON.stringify(name)+')','dev member read')
    check('development-vite-proxy-keyboard-create-read',true,{name,viewport:await evalJS(head,'({width:innerWidth,height:innerHeight,dpr:devicePixelRatio})')})
    check('development-long-name-wrap-no-markup',await evalJS(member,'!document.querySelector(".server-list b") && document.documentElement.scrollWidth <= innerWidth'),await evalJS(member,'({heading:document.querySelector(".server-list li:last-child h3").innerText,rect:document.querySelector(".server-list li:last-child h3").getBoundingClientRect().toJSON(),scrollWidth:document.documentElement.scrollWidth})'))
    await screenshot(head,'management');await screenshot(member,'member')
  }else{
    await enter(head,'a[href="/management"]');await until(head,`location.pathname==="/management" && !!document.querySelector('a[href="/management/servers"]')`,'P09')
    await screenshot(head,'management-home')
    await enter(head,'a[href="/management/servers"]');await until(head,'!!document.querySelector("#name")','P11')
    await until(head,'document.querySelector(".notice")?.textContent.includes("清单为空")','initial empty')
    check('empty-is-explicit',true,await evalJS(head,'document.querySelector(".server-panel:last-child").innerText'))
    await screenshot(head,'empty')
    await text(head,'#name',' \u3000 ');await enter(head,'button[type=submit]')
    await until(head,'!!document.querySelector("#name-error")','name field error')
    check('field-error-focus-and-association',await evalJS(head,'document.activeElement.id==="name" && document.querySelector("#name").getAttribute("aria-describedby").includes("name-error")'),await evalJS(head,'({active:document.activeElement.id,error:document.querySelector("#name-error").textContent})'))
    const name='独立评审 原平台 A  B '+Date.now(), description='识别说明\n完整保留 <img src=x onerror=globalThis.__reviewXss=1> '+'说明'.repeat(100)
    await text(head,'#name',name);await key(head,'Tab','Tab',9)
    check('tab-to-description',await evalJS(head,'document.activeElement.id==="description"'),await evalJS(head,'document.activeElement.id'))
    await head.send('Input.insertText',{text:description});await key(head,'Tab','Tab',9)
    check('tab-to-submit',await evalJS(head,'document.activeElement.type==="submit"'),await evalJS(head,'({tag:document.activeElement.tagName,type:document.activeElement.type,outline:getComputedStyle(document.activeElement).outlineStyle})'))
    const beforeAction=report.requests.length
    await key(head,'Enter','Enter',13)
    await until(head,'document.querySelector("#server-save-feedback").textContent.includes("已保存服务器")','saved')
    const actionRequests=report.requests.slice(beforeAction).filter(x=>x.actor===0)
    report.counterexamples.push({event_id:'Y21-E02',source:'AC-07, PC-08, T§3.2',trigger:'页面保持前台，键盘提交新增',observed_requests:actionRequests,auth_context_before_post:actionRequests.some(x=>x.path==='/api/auth/context')})
    const saved=(await api(head,'/api/servers')).body.data.servers.find(x=>x.name===name)
    fs.writeFileSync(path.join(ROOT,'runtime/review-edge-expected.json'),JSON.stringify(saved,null,2))
    check('no-script-execution',await evalJS(head,'!globalThis.__reviewXss && !document.querySelector(".server-list img")'),await evalJS(head,'document.querySelector(".server-list").innerText'))
    await screenshot(head,'saved-1280')
    await enter(member,'a[href="/servers"]');await until(member,'document.querySelector(".server-list")?.textContent.includes('+JSON.stringify(name)+')','P06 saved item')
    check('member-no-management-controls',await evalJS(member,`!document.querySelector('form') && !document.querySelector('a[href="/management"]')`),await evalJS(member,'document.querySelector("main").innerText'))
    const memberResult=await api(member,'/api/servers')
    check('member-same-stable-id',memberResult.body.data.servers.some(x=>x.id===saved.id&&x.description===saved.description),memberResult)
    report.counterexamples.push({event_id:'Y21-E01',observed_ui:await evalJS(member,'document.querySelector("main").innerText'),enabled_field_in_response:'enabled' in saved,version_field_in_response:'version' in saved,updated_at_field_in_response:'updated_at' in saved})
    await screenshot(member,'member-1280')
    await text(head,'#name',name);await enter(head,'button[type=submit]');await until(head,'!!document.querySelector("#name-error")','duplicate')
    check('duplicate-field-near-name',await evalJS(head,'document.querySelector("#name-error").textContent.includes("不能重复")'),await evalJS(head,'document.querySelector("#name-error").innerText'))
    await screenshot(head,'duplicate')
    // 真正服务器提交后丢失响应：Fetch仅在Response阶段断开，不改产品。
    let intercept='unknown', held=null
    head.on('Fetch.requestPaused',async e=>{
      if(intercept==='unknown' && e.request.method==='POST'){
        intercept='none';await head.send('Fetch.failRequest',{requestId:e.requestId,errorReason:'ConnectionClosed'})
      }else if(intercept==='read-error'&&e.request.method==='GET'){
        intercept='none';await head.send('Fetch.fulfillRequest',{requestId:e.requestId,responseCode:503,responseHeaders:[{name:'Content-Type',value:'application/json'}],body:Buffer.from(JSON.stringify({ok:false,code:'DATABASE_UNAVAILABLE',message:'评审注入读取失败',request_id:'review-read-fault'})).toString('base64')})
      }else if(intercept==='hold'&&e.request.method==='GET'){held=e}
      else await head.send('Fetch.continueRequest',{requestId:e.requestId})
    })
    await head.send('Fetch.enable',{patterns:[{urlPattern:'*/api/management/servers',requestStage:'Response'},{urlPattern:'*/api/servers',requestStage:'Response'}]})
    const unknownName='独立评审 响应丢失 '+Date.now()
    await text(head,'#name',unknownName);await text(head,'#description','服务端已提交，响应被评审辅助器丢弃')
    const postsBefore=report.requests.filter(x=>x.method==='POST'&&x.path==='/api/management/servers').length
    await enter(head,'button[type=submit]');await until(head,'document.querySelector("#server-save-feedback").textContent.includes("结果未确认")','unknown feedback')
    check('unknown-not-replayed',report.requests.filter(x=>x.method==='POST'&&x.path==='/api/management/servers').length===postsBefore+1,{message:await evalJS(head,'document.querySelector("#server-save-feedback").innerText')})
    await screenshot(head,'unknown-submit')
    await enter(head,'.server-panel:last-child button');await until(head,'document.querySelector(".server-list")?.textContent.includes('+JSON.stringify(unknownName)+')','unknown reconcile list')
    const reconcile=await api(head,'/api/servers')
    check('unknown-server-committed-found',reconcile.body.data.servers.some(x=>x.name===unknownName),reconcile)
    // 正在读取与读取失败的页面实态。
    intercept='read-error';await enter(head,'.server-panel:last-child button');await until(head,'document.querySelector("main").textContent.includes("未能读取")','read error')
    check('read-error-not-empty',await evalJS(head,'!document.querySelector("main").textContent.includes("清单为空")'),await evalJS(head,'document.querySelector(".server-panel:last-child").innerText'))
    await screenshot(head,'read-error')
    intercept='hold';held=null;await enter(head,'.server-panel:last-child button')
    for(let i=0;i<100&&!held;i++)await pause(30)
    check('loading-no-empty',await evalJS(head,'document.querySelector("main").textContent.includes("正在读取服务器清单") && !document.querySelector("main").textContent.includes("清单为空")'),{responseHeld:!!held})
    await screenshot(head,'loading')
    intercept='none';await head.send('Fetch.continueRequest',{requestId:held.requestId});await until(head,'!!document.querySelector(".server-list")','read recovered')
    await head.send('Fetch.disable')
    for(const width of [1440,900,640]){
      await head.send('Emulation.setDeviceMetricsOverride',{width,height:720,deviceScaleFactor:1,mobile:false})
      const metrics=await evalJS(head,'({width:innerWidth,height:innerHeight,dpr:devicePixelRatio,documentWidth:document.documentElement.scrollWidth,bodyWidth:document.body.scrollWidth,nameInput:document.querySelector("#name").getBoundingClientRect().toJSON(),submit:document.querySelector("button[type=submit]").getBoundingClientRect().toJSON()})')
      check('window-'+width,metrics.documentWidth<=width&&metrics.nameInput.width>100,metrics)
      await screenshot(head,'window-'+width)
    }
    const style=await evalJS(head,'({text:getComputedStyle(document.querySelector("#name")).color,inputBorder:getComputedStyle(document.querySelector("#name")).borderColor,inputBackground:getComputedStyle(document.querySelector("#name")).backgroundColor,panelBackground:getComputedStyle(document.querySelector(".panel")).backgroundColor,primary:getComputedStyle(document.querySelector("button[type=submit]")).backgroundColor,buttonText:getComputedStyle(document.querySelector("button[type=submit]")).color})')
    report.styles=style
    // 已由服务端合法处理的旧成员读取响应被延后到撤销之后释放。
    let heldMember=null, holdMemberOnce=true
    member.on('Fetch.requestPaused',async e=>{if(holdMemberOnce){holdMemberOnce=false;heldMember=e}else await member.send('Fetch.continueRequest',{requestId:e.requestId})})
    await member.send('Fetch.enable',{patterns:[{urlPattern:'*/api/servers',requestStage:'Response'}]})
    await enter(member,'.server-panel:last-child button')
    for(let i=0;i<100&&!heldMember;i++)await pause(30)
    check('late-read-response-held',!!heldMember,{held:!!heldMember})
    // 真实撤销成员后的新请求与旧页面重核；生命周期事件为受控合成。
    const revoke=await api(head,'/api/management/members/2/revoke',{})
    check('real-revoke-accepted',revoke.status===200,revoke)
    const denied=await api(member,'/api/servers');check('old-member-cookie-denied-after-real-revoke',denied.status===403,denied)
    await evalJS(member,'window.dispatchEvent(new Event("pageshow"))')
    await until(member,'location.pathname==="/login" && !!document.querySelector("dialog[open]")','revocation notice')
    await member.send('Fetch.continueRequest',{requestId:heldMember.requestId});await pause(100);await member.send('Fetch.disable')
    check('revocation-clears-old-list',await evalJS(member,'!document.querySelector(".server-list")'),await evalJS(member,'document.querySelector("dialog").innerText'))
    await screenshot(member,'real-revocation-notice')
    const oldHeadTwo=await page(0)
    const resetStart=await api(member,'/api/auth/password-reset/start',{email:privateData.accounts[0].email})
    const flow=resetStart.body.data
    const inbox=JSON.parse(fs.readFileSync(path.join(ROOT,'runtime/private-inbox.json'),'utf8'))
    const code=inbox.findLast(x=>x.recipient===privateData.accounts[0].email).code
    const bind=Object.fromEntries(['flow_id','flow_token','generation','submission_version','email'].map(k=>[k,flow[k]]));bind.code=code
    const verified=await api(member,'/api/auth/password-reset/verify',bind)
    const newPassword=randomBytes(24).toString('base64url')
    const completed=await api(member,'/api/auth/password-reset/complete',{reset_grant:verified.body.data.reset_grant,password:newPassword})
    check('real-password-reset',completed.status===200,{status:completed.status,code:completed.body.code})
    privateData.accounts[0].password=newPassword
    fs.writeFileSync(path.join(ROOT,'runtime/private-login.json'),JSON.stringify(privateData,null,2))
    for(const [i,old] of [head,oldHeadTwo].entries()){
      const rejected=await api(old,'/api/servers');check('old-head-cookie-reset-'+i,rejected.status===401,{status:rejected.status,code:rejected.body.code})
      await evalJS(old,'window.dispatchEvent(new Event("pageshow"))')
      await until(old,'location.pathname==="/login" && !!document.querySelector("dialog[open]")','password reset notice')
      check('old-head-reset-clears-page-'+i,await evalJS(old,'!document.querySelector(".server-list") && document.querySelector("dialog").textContent.includes("密码已重置")'),await evalJS(old,'document.querySelector("dialog").innerText'))
    }
    await screenshot(head,'real-password-reset-notice')
  }
} catch(e){report.tool_failure={message:e.message};console.log('EDGE_REVIEW_TOOL_FAILURE '+e.message);process.exitCode=2}
finally{
  for(const c of pages)c.close()
  if(browser){for(const id of contexts){try{await browser.send('Target.disposeBrowserContext',{browserContextId:id})}catch{}}browser.close()}
  report.failed_checks=report.checks.filter(x=>!x.passed).length
  fs.writeFileSync(path.join(OUT,`edge-${runId}.json`),JSON.stringify(report,null,2))
  console.log(JSON.stringify({phase,checks:report.checks.length,failed_checks:report.failed_checks,tool_failure:!!report.tool_failure}))
}


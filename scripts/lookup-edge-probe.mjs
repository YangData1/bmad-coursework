// 由verify_lookup_edge组合原CDP工具；普通流程真实执行，故障/未来状态明确标注。
const [,,workspace,python] = process.argv.slice(2)
const {execFileSync}=await import('node:child_process')
const checks=[], measurements=[], authorizationMatrix=[]
let a,b,c
const longKey='<img src=x onerror=alert(1)>_'+'长账号'.repeat(28)
async function click(browser,text){await browser.evaluate(`[...document.querySelectorAll('a,button')].find(e=>e.textContent.trim()===${JSON.stringify(text)}).focus()`);await browser.key('Enter','Enter',13)}
async function navigate(browser,url){await browser.call('Page.navigate',{url:base+url})}
async function query(browser,value){await browser.fill('platform_account',value);await browser.key('Tab','Tab',9);expect(await browser.evaluate("document.activeElement.type==='submit'"),'Tab未到查询按钮');await browser.key('Enter','Enter',13)}
async function found(browser,key){await until(()=>browser.evaluate(`document.querySelector('[data-lookup-result] dd')?.textContent===${JSON.stringify(key)}`))}
function fixture(action){execFileSync(python,[path.resolve('scripts/verify_lookup_runtime.py'),'--workspace',workspace,'--fixture',action],{windowsHide:true,stdio:'pipe',env:process.env})}
async function post(browser,url,body){return browser.evaluate(`(async()=>{const t=(await(await fetch('/api/auth/csrf')).json()).data.csrf_token;const r=await fetch(${JSON.stringify(url)},{method:'POST',headers:{'Content-Type':'application/json','X-CSRFToken':t},body:JSON.stringify(${JSON.stringify(body)})});return {status:r.status,body:await r.json()}})()`)}
async function denyPage(browser,identity){
  await navigate(browser,'/platform-accounts');await until(()=>browser.evaluate("document.body.innerText.includes('当前无共享查找权限')"))
  expect(await browser.evaluate("!document.querySelector('[data-lookup-result]')&&!document.body.innerText.includes('review-fictional-2@example.org')&&!document.body.innerText.includes('虚构课题组乙')"),'无权页面泄露')
  // 浏览器fetch不支持GET body；JSON伪造身份由后端真实请求客户端另测。
  const requests=await browser.evaluate(`(async()=>{const checks=[];for(const key of ['ReviewPlatform_B','NoMatch15'])for(const spoof of ['none','url']){const url='/api/platform-accounts/lookup?platform_account='+key+(spoof==='url'?'&role=admin&membership_status=active':'');const r=await fetch(url);const p=await r.json();checks.push({key,spoof,status:r.status,shared:!!p.data,markers:JSON.stringify(p).includes('review-fictional-2@example.org')||JSON.stringify(p).includes('虚构课题组乙')})}return checks})()`)
  expect(requests.every(r=>r.status===403&&!r.shared&&!r.markers),'无权API泄露')
  authorizationMatrix.push({identity,page_shared_values:0,requests})
}
try {
  a=await open();b=await open();c=await open()
  const version=await a.call('Browser.getVersion')
  await a.login('Review_主管');await b.login('Review_甲');await c.login('Review_普通管理员')
  expect(await c.evaluate("!document.querySelector('a[href=\"/platform-accounts\"]')"),'pending显示共享导航')
  await navigate(c,'/platform-accounts');await until(()=>c.evaluate("document.body.innerText.includes('当前无共享查找权限')"))
  const denied=await c.evaluate("fetch('/api/platform-accounts/lookup?platform_account=ReviewPlatform_B').then(async r=>({status:r.status,text:await r.text()}))")
  expect(denied.status===403&&!denied.text.includes('review-fictional-2')&&!denied.text.includes('虚构课题组乙'),'pending直请求泄露')
  await denyPage(c,'pending')
  checks.push('独立pending会话无导航，深链接无结果，实际数据请求403零课题组/邮箱')
  await click(a,'管理');await until(()=>a.evaluate("!!document.querySelector('a[href=\"/management/members\"]')"));await a.evaluate("document.querySelector('a[href=\"/management/members\"]').focus()");await a.key('Enter','Enter',13)
  for(const name of ['Review_甲','Review_乙','Review_长资料','Lookup_长邮箱']) {
    await until(()=>a.evaluate(`!![...document.querySelectorAll('button')].find(e=>e.getAttribute('aria-label')===${JSON.stringify('核对申请：'+name)})`))
    await a.evaluate(`[...document.querySelectorAll('button')].find(e=>e.getAttribute('aria-label')===${JSON.stringify('核对申请：'+name)}).click()`)
    await until(()=>a.evaluate("!!document.getElementById('decision')"))
    await a.evaluate("document.getElementById('decision').focus()");await a.key('Home','Home',36);await a.key('ArrowDown','ArrowDown',40);await a.key('Tab','Tab',9)
    await click(a,'保存审核结果');await until(()=>a.evaluate("document.getElementById('review-feedback').innerText.includes('审核已保存：通过')"))
  }
  await b.evaluate("window.dispatchEvent(new Event('focus'))")
  await until(()=>b.evaluate("!!document.querySelector('a[href=\"/platform-accounts\"]')"));await click(b,'账号查找')
  await until(()=>b.evaluate("!!document.getElementById('platform_account')"))
  await query(b,'   ');await until(()=>b.evaluate("document.activeElement.id==='platform_account' && !!document.getElementById('platform_account-error')"))
  await query(b,'  ReviewPlatform_B  ');await found(b,'ReviewPlatform_B')
  expect(await b.evaluate("document.querySelector('[data-lookup-result]').innerText.includes('虚构课题组乙') && document.querySelector('[data-lookup-result]').innerText.includes('review-fictional-2@example.org')"),'资料错配')
  const positive=await b.evaluate("fetch('/api/platform-accounts/lookup?platform_account=ReviewPlatform_B').then(async r=>({status:r.status,cache:r.headers.get('Cache-Control'),body:await r.json()}))")
  checks.push('原API注册/申请→T-02真实CLI→Edge审核四成员→甲原会话独立P08查乙；空字段焦点/Tab/Enter/trim及准确读源')
  for(const key of ['reviewplatform_B',"' OR 1=1 --",'<img src=x onerror=alert(1)>']) {
    await query(b,key);await until(()=>b.evaluate("document.getElementById('lookup-feedback').innerText.includes('无对应信息')"))
    expect(await b.evaluate("!document.querySelector('[data-lookup-result]')&&!document.querySelector('#lookup-feedback img')"),'无对应沿用旧结果或执行HTML')
  }
  await query(b,longKey);await found(b,longKey)
  for(const width of [1280,1440,640]) {
    await b.call('Emulation.setDeviceMetricsOverride',{width,height:720,deviceScaleFactor:1,mobile:false})
    const m=await b.evaluate("({width:innerWidth,height:innerHeight,ratio:devicePixelRatio,overflow:document.documentElement.scrollWidth>innerWidth,controls:[...document.querySelectorAll('input,button')].map(e=>e.getBoundingClientRect().height),values:[...document.querySelectorAll('[data-lookup-result] dd')].map(e=>e.textContent)})")
    expect(!m.overflow&&m.ratio===1&&m.controls.every(h=>h>=44)&&m.values[0]===longKey&&m.values[1].length>150&&m.values[2]==='long.'+'x'.repeat(50)+'@fictional-long-contact.example.org','长资料布局不符')
    expect(await b.evaluate("!document.querySelector('#lookup-feedback img')&&!document.querySelector('#lookup-feedback script')"),'用户文本作为HTML执行')
    measurements.push(m);await b.screenshot('lookup-long-'+width)
  }
  await b.call('Emulation.setDeviceMetricsOverride',{width:1280,height:720,deviceScaleFactor:1,mobile:false})
  checks.push('大小写精确/SQL/HTML文本真空结果；长账号/课题组/完整邮箱，1280/1440/640及100%、44px和无整页溢出')
  await b.evaluate("window.nativeFetch=window.fetch;window.fetch=async(...args)=>{if(String(args[0]).includes('/platform-accounts/lookup'))throw new TypeError('受控断网');return window.nativeFetch(...args)}")
  await query(b,'ReviewPlatform_B');await until(()=>b.evaluate("document.body.innerText.includes('未能读取此账号')"))
  expect(await b.evaluate("!document.querySelector('[data-lookup-result]')&&!document.getElementById('lookup-feedback').innerText.includes('无对应信息')"),'失败假空或留旧资料')
  await b.screenshot('lookup-read-failure');await b.evaluate('window.fetch=window.nativeFetch');await click(b,'重试查询');await found(b,'ReviewPlatform_B')
  // A实际响应已到浏览器但未交应用；输入B并发查询，最后释放A。
  await b.evaluate("window.held=false;window.holdOnce=true;window.fetch=async(...args)=>{const r=await window.nativeFetch(...args);if(String(args[0]).includes('/platform-accounts/lookup')&&window.holdOnce){window.holdOnce=false;window.held=true;await new Promise(resolve=>window.releaseOld=resolve)}return r}")
  await query(b,'ReviewPlatform_B');await until(()=>b.evaluate('window.held'))
  expect(await b.evaluate("!document.querySelector('[data-lookup-result]')&&document.body.innerText.includes('正在读取账号')&&document.querySelector('button[type=submit]').disabled"),'加载未清旧/重复未禁')
  await query(b,longKey);await found(b,longKey);await b.evaluate('window.releaseOld();window.fetch=window.nativeFetch');await pause(150);await found(b,longKey)
  checks.push('受控查询断网显示失败/手动恢复；真实A/B响应逆序，编辑清旧、加载不假空、旧A不能覆盖长B')
  await b.evaluate("window.fetch=async(...args)=>{if(args[0]==='/api/auth/context')throw new TypeError('受控核实失败');return window.nativeFetch(...args)};window.dispatchEvent(new Event('focus'))")
  await until(()=>b.evaluate("document.body.innerText.includes('未能核实当前身份')"))
  expect(await b.evaluate("!document.querySelector('[data-lookup-result]')&&!document.body.innerText.includes('资格已撤销')"),'核实失败泄露或伪报撤销')
  await b.evaluate('window.fetch=window.nativeFetch');await click(b,'核对当前登录状态');await until(()=>b.evaluate("!!document.getElementById('platform_account')"))
  expect(await b.evaluate("!document.querySelector('[data-lookup-result]')"),'恢复自动显旧资料')
  await query(b,'ReviewPlatform_B');await found(b,'ReviewPlatform_B')
  fixture('target-revoke');await query(b,'ReviewPlatform_B');await found(b,'ReviewPlatform_B')
  expect(await b.evaluate("document.body.innerText.includes('成员已停用')&&document.querySelector('[data-lookup-result]').innerText.includes('review-fictional-2@example.org')"),'目标撤销误隐藏邮箱')
  await b.screenshot('target-revoked-contact-visible')
  await b.evaluate("window.held=false;window.holdOnce=true;window.fetch=async(...args)=>{const r=await window.nativeFetch(...args);if(String(args[0]).includes('/platform-accounts/lookup')&&window.holdOnce){window.holdOnce=false;window.held=true;await new Promise(resolve=>window.releaseOld=resolve)}return r}")
  await query(b,'ReviewPlatform_B');await until(()=>b.evaluate('window.held'));fixture('query-revoke')
  await b.evaluate("window.dispatchEvent(new Event('pagehide'));window.dispatchEvent(new Event('pageshow'))")
  await until(()=>b.evaluate("location.pathname==='/login'&&document.querySelector('dialog')?.open"))
  await b.evaluate('window.releaseOld();window.fetch=window.nativeFetch');await pause(150)
  expect(await b.evaluate("!document.querySelector('[data-lookup-result]')&&!document.querySelector('a[href=\"/platform-accounts\"]')"),'失权晚响应回填')
  const revoked=await b.evaluate("Promise.all(['/api/platform-accounts/lookup?platform_account=ReviewPlatform_B','/api/me/membership-application'].map(async p=>{const r=await fetch(p);return r.status}))")
  expect(revoked[0]===403&&revoked[1]===200,'混淆资格和本人登录')
  await click(b,'查看成员资格');await until(()=>b.evaluate("location.pathname==='/membership'"))
  checks.push('核实失败先清/不伪报撤销；目标受控撤销仍显示邮箱及提示；查询者受控撤销403/晚响应丢弃/P01小窗口→本人P04仍200')
  await denyPage(b,'revoked')
  const reapply=await post(b,'/api/me/membership-application',{platform_account:'ReviewPlatform_A',research_group:'虚构重申草稿',expected_version:2})
  expect(reapply.status===200,'真实重申未成功');await denyPage(b,'reapply_pending')
  const rejectedAgain=await post(a,'/api/management/members/applications/2/review',{decision:'rejected',reason:'虚构重申未通过原因，不公开',expected_version:3})
  expect(rejectedAgain.status===200,'真实重审拒绝失败');await denyPage(b,'reapply_rejected')
  const rejectPending=await post(a,'/api/management/members/applications/5/review',{decision:'rejected',reason:'虚构未通过原因',expected_version:1})
  expect(rejectPending.status===200,'真实拒绝待审失败');await denyPage(c,'rejected')
  await navigate(c,'/account');await until(()=>c.evaluate("!!document.querySelector('[data-account=email]')"));await c.logout();await c.login('Lookup_未申请');await denyPage(c,'none')
  checks.push('逐身份页面与直接接口矩阵：真实未申请/pending/rejected；受控撤销后真实重申pending/真实拒绝，均零共享内容')
  // head也继承共享能力；持在途响应后真实退出，后退/深链接/刷新均不能回填。
  await navigate(a,'/platform-accounts');await until(()=>a.evaluate("!!document.getElementById('platform_account')"));await query(a,'ReviewPlatform_B');await found(a,'ReviewPlatform_B')
  await a.evaluate("window.nativeFetch=window.fetch;window.held=false;window.holdOnce=true;window.fetch=async(...args)=>{const r=await window.nativeFetch(...args);if(String(args[0]).includes('/platform-accounts/lookup')&&window.holdOnce){window.holdOnce=false;window.held=true;await new Promise(resolve=>window.releaseOld=resolve)}return r}")
  await query(a,'ReviewPlatform_B');await until(()=>a.evaluate('window.held'));await click(a,'我的账号');await until(()=>a.evaluate("!!document.querySelector('[data-account=email]')"));await a.logout()
  await a.evaluate('window.releaseOld();window.fetch=window.nativeFetch');await pause(100)
  await a.evaluate('history.back()');await a.readyLogin();await navigate(a,'/platform-accounts');await a.readyLogin();await a.call('Page.reload');await a.readyLogin()
  const safety=await a.evaluate("(async()=>{const r=await fetch('/api/platform-accounts/lookup?platform_account=ReviewPlatform_B');return {status:r.status,body:await r.text(),storage:localStorage.length+sessionStorage.length,contact:!!document.querySelector('[data-lookup-result]'),url:location.pathname}})()")
  expect(safety.status===401&&safety.storage===0&&!safety.contact&&!safety.body.includes('review-fictional-2'),'退出/匿名泄露')
  checks.push('head共享查询；真实退出后的在途响应、后退、深链接、刷新无结果；匿名API401、持久存储为空，URL不含课题组/邮箱')
  authorizationMatrix.push({identity:'anonymous',page_shared_values:0,status:safety.status,storage:safety.storage})
  await writeFile(path.join(output,'results.json'),JSON.stringify({version,checks,measurements,positive,revoked,safety,authorizationMatrix,independent_review:false,human_acceptance:null},null,2)+'\n')
  console.log(JSON.stringify({version,checks,measurements,revoked,safety},null,2))
} catch(error) {
  if(b){await b.screenshot('failure');await writeFile(path.join(output,'failure-state.json'),JSON.stringify(await b.evaluate("({path:location.pathname,text:document.querySelector('main')?.innerText,focus:document.activeElement?.id})"),null,2))}
  throw error
} finally {if(a)await a.close();if(b)await b.close();if(c)await c.close()}

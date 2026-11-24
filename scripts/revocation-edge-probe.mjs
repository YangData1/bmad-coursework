// 正式撤销与原账号闭环；故障在浏览器响应通道注入，业务仍走真实API。
const checks=[], measurements=[], matrix=[], timeline=[]
let a,b,c
async function click(browser,text){await browser.evaluate(`[...document.querySelectorAll('a,button')].find(e=>e.textContent.trim()===${JSON.stringify(text)}).focus()`);await browser.key('Enter','Enter',13)}
async function navigate(browser,url){await browser.call('Page.navigate',{url:base+url})}
async function post(browser,url,body){return browser.evaluate(`(async()=>{const t=(await(await fetch('/api/auth/csrf')).json()).data.csrf_token;const r=await fetch(${JSON.stringify(url)},{method:'POST',headers:{'Content-Type':'application/json','X-CSRFToken':t},body:JSON.stringify(${JSON.stringify(body)})});return {status:r.status,code:(await r.json()).code}})()`)}
async function query(browser,key){await browser.fill('platform_account',key);await browser.key('Tab','Tab',9);await browser.key('Enter','Enter',13);await until(()=>browser.evaluate(`document.querySelector('[data-lookup-result] dd')?.textContent===${JSON.stringify(key)}`))}
async function choose(browser,name){
  await until(()=>browser.evaluate(`!![...document.querySelectorAll('button')].find(e=>e.getAttribute('aria-label')===${JSON.stringify('选择成员：'+name)})`))
  await browser.evaluate(`[...document.querySelectorAll('button')].find(e=>e.getAttribute('aria-label')===${JSON.stringify('选择成员：'+name)}).focus()`)
  await browser.key('Enter','Enter',13);await until(()=>browser.evaluate(`document.querySelector('[data-member=login]')?.textContent.startsWith(${JSON.stringify(name)})`))
}
async function ask(browser){await click(browser,'撤销普通成员资格');await until(()=>browser.evaluate("document.querySelector('dialog[aria-labelledby=revoke-title]')?.open"))}
async function denied(browser,label){
  const rows=await browser.evaluate("(async()=>{const rows=[];for(const key of ['ReviewPlatform_B','不存在16'])for(const extra of ['','&role=head&membership_status=active']){const r=await fetch('/api/platform-accounts/lookup?platform_account='+encodeURIComponent(key)+extra);const p=await r.json();rows.push({key,forged:!!extra,status:r.status,shared:!!p.data,leaked:JSON.stringify(p).includes('review-fictional-2@example.org')||JSON.stringify(p).includes('虚构课题组乙'),cache:r.headers.get('Cache-Control')})}return rows})()")
  expect(rows.every(r=>r.status===403&&!r.shared&&!r.leaked&&r.cache==='no-store'),'无权共享API泄露：'+label)
  matrix.push({identity:label,rows,page_shared_values:await browser.evaluate("document.querySelector('[data-lookup-result]')?1:0")})
  expect(matrix.at(-1).page_shared_values===0,'无权页面保留共享结果')
}
async function reviewUI(name){
  await until(()=>a.evaluate(`!![...document.querySelectorAll('button')].find(e=>e.getAttribute('aria-label')===${JSON.stringify('核对申请：'+name)})`))
  await a.evaluate(`[...document.querySelectorAll('button')].find(e=>e.getAttribute('aria-label')===${JSON.stringify('核对申请：'+name)}).click()`)
  await until(()=>a.evaluate("!!document.getElementById('decision')"))
  await a.evaluate("document.getElementById('decision').focus()");await a.key('Home','Home',36);await a.key('ArrowDown','ArrowDown',40);await a.key('Tab','Tab',9)
  await click(a,'保存审核结果');await until(()=>a.evaluate("document.getElementById('review-feedback').innerText.includes('审核已保存：通过')"))
}
try{
  a=await open();b=await open();c=await open();const version=await a.call('Browser.getVersion')
  await a.login('Review_主管');await b.login('Review_甲');await c.login('Review_乙')
  await click(a,'管理');await until(()=>a.evaluate("!!document.querySelector('a[href=\"/management/members\"]')"));await a.evaluate("document.querySelector('a[href=\"/management/members\"]').click()")
  for(const name of ['Review_甲','Review_乙','Review_长资料','Lookup_长邮箱'])await reviewUI(name)
  for(const browser of [b,c]){await browser.evaluate("window.dispatchEvent(new Event('focus'))");await until(()=>browser.evaluate("!!document.querySelector('a[href=\"/platform-accounts\"]')"));await click(browser,'账号查找');await until(()=>browser.evaluate("!!document.getElementById('platform_account')"));await query(browser,'ReviewPlatform_B')}
  checks.push('原API/CLI前置→Edge四成员真实审核→两个原会话P08正向对照')
  // 正常成员列表包括head，但保护提示取代撤销按钮。
  await choose(a,'Review_主管');expect(await a.evaluate("!document.getElementById('ask-revocation')&&document.querySelector('.revocation-panel').innerText.includes('管理人员须先')"),'head目标未保护')
  await choose(a,'Review_甲');await ask(a)
  expect(await a.evaluate("document.activeElement.id==='cancel-revocation'"),'弹窗焦点未进入取消')
  await a.key('Tab','Tab',9);expect(await a.evaluate("document.activeElement.id==='confirm-revocation'"),'Tab未到确认')
  await a.key('Tab','Tab',9);expect(await a.evaluate("document.activeElement.id==='cancel-revocation'"),'弹窗Tab未限制')
  await a.key('Escape','Escape',27);await until(()=>a.evaluate("!document.querySelector('dialog[aria-labelledby=revoke-title]').open"))
  expect(await a.evaluate("document.activeElement.id==='ask-revocation'"),'取消后焦点未返回')
  expect((await a.evaluate("fetch('/api/management/members/2').then(r=>r.json()).then(p=>p.data.membership_status)"))==='active','取消产生变更')
  checks.push('head目标受保护；原生dialog键盘进入/Tab循环/Escape取消/焦点返回，取消无资格变更')
  await choose(a,'Review_长资料')
  for(const width of [1280,1440,640]){
    await a.call('Emulation.setDeviceMetricsOverride',{width,height:720,deviceScaleFactor:1,mobile:false});await ask(a)
    const m=await a.evaluate("({width:innerWidth,height:innerHeight,ratio:devicePixelRatio,overflow:document.documentElement.scrollWidth>innerWidth,modal:document.querySelector('dialog[aria-labelledby=revoke-title]').matches(':modal'),dialogWidth:document.querySelector('dialog[aria-labelledby=revoke-title]').getBoundingClientRect().width,controls:[...document.querySelector('dialog[aria-labelledby=revoke-title]').querySelectorAll('button')].map(b=>b.getBoundingClientRect().height),group:[...document.querySelector('.revocation-panel').querySelectorAll('dd')].at(-1)?.textContent})")
    expect(!m.overflow&&m.modal&&m.ratio===1&&m.dialogWidth<=width&&m.controls.every(h=>h>=44)&&m.group.length>150,'窗口/长资料/弹窗布局失败')
    measurements.push(m);await a.screenshot('revocation-dialog-'+width);await click(a,'取消')
  }
  await a.call('Emulation.setDeviceMetricsOverride',{width:1280,height:720,deviceScaleFactor:1,mobile:false})
  await click(a,'核对当前成员列表和目标资格');await choose(a,'Review_乙');await ask(a);await click(a,'确认撤销资格')
  await until(()=>a.evaluate("document.getElementById('revocation-feedback')?.innerText.includes('目标当前成员资格已撤销')"));timeline.push({event:'target3_revocation_confirmed',observed_at:new Date().toISOString()})
  await c.evaluate("window.dispatchEvent(new Event('focus'))");await until(()=>c.evaluate("location.pathname==='/login'&&document.querySelector('dialog')?.open"))
  await denied(c,'revoked_target3_original_cookie');await c.screenshot('revocation-notice')
  await c.call('Network.clearBrowserCookies');await click(c,'查看成员资格')
  await until(()=>c.evaluate("[...document.querySelectorAll('button')].some(b=>b.textContent==='登录原账号')"))
  await click(c,'登录原账号');await c.login('Review_乙')
  expect(await c.evaluate("document.body.innerText.includes('成员资格已撤销')&&document.querySelector('[data-account=login]')?.textContent==='Review_乙'"),'P05原账号当前资格不一致')
  await click(c,'成员资格');await until(()=>c.evaluate("location.pathname==='/membership'"))
  expect(await c.evaluate("document.body.innerText.includes('已撤销')"),'本人资格未显示撤销')
  await query(b,'ReviewPlatform_B');expect(await b.evaluate("document.getElementById('lookup-feedback').innerText.includes('成员已停用，实际使用情况未确认')&&document.querySelector('[data-lookup-result]').innerText.includes('review-fictional-2@example.org')"),'真实撤销目标联系方式丢失')
  await b.screenshot('revoked-target-contact-visible')
  checks.push('P10正式撤销乙→乙旧Cookie共享403/清页面/P01提醒；Cookie另已丢失时ack401→登录原账号→P04本人事务；甲仍可查乙邮箱及停用提示')
  // 核实失败只清数据/允许重试，不冒称撤销。
  await b.evaluate("window.nativeFetch=window.fetch;window.fetch=async(...args)=>{if(args[0]==='/api/auth/context')throw new TypeError('受控核实失败');return window.nativeFetch(...args)};window.dispatchEvent(new Event('focus'))")
  await until(()=>b.evaluate("document.body.innerText.includes('未能核实当前身份')"));expect(await b.evaluate("!document.querySelector('[data-lookup-result]')&&!document.body.innerText.includes('成员资格已撤销')"),'核实失败误报或泄露')
  await b.evaluate('window.fetch=window.nativeFetch');await click(b,'核对当前登录状态');await until(()=>b.evaluate("!!document.getElementById('platform_account')"));await query(b,'ReviewPlatform_B')
  await b.evaluate("window.held=false;window.holdOnce=true;window.fetch=async(...args)=>{const r=await window.nativeFetch(...args);if(String(args[0]).includes('/platform-accounts/lookup')&&window.holdOnce){window.holdOnce=false;window.held=true;await new Promise(resolve=>window.releaseOld=resolve)}return r}")
  await b.fill('platform_account','ReviewPlatform_B');await b.key('Tab','Tab',9);await b.key('Enter','Enter',13);await until(()=>b.evaluate('window.held'))
  await click(a,'核对当前成员列表和目标资格');await choose(a,'Review_甲');await ask(a)
  await a.evaluate("window.nativeFetch=window.fetch;window.revokePosts=0;window.fetch=async(...args)=>{const r=await window.nativeFetch(...args);if(String(args[0]).endsWith('/2/revoke')){window.revokePosts++;throw new TypeError('真实保存后丢响应')}return r}")
  await click(a,'确认撤销资格');await until(()=>a.evaluate("document.getElementById('revocation-feedback')?.innerText.includes('暂未确认撤销结果')"))
  await pause(150);expect(await a.evaluate('window.revokePosts===1'),'未知结果自动重放')
  await click(a,'核对目标当前资格');await until(()=>a.evaluate("document.querySelector('[data-member=status]')?.innerText.includes('已撤销')"));await a.evaluate('window.fetch=window.nativeFetch')
  timeline.push({event:'target2_saved_despite_lost_response_then_get_verified',observed_at:new Date().toISOString()})
  await b.evaluate("window.dispatchEvent(new Event('pagehide'));window.dispatchEvent(new Event('pageshow'))");await until(()=>b.evaluate("location.pathname==='/login'&&document.querySelector('dialog')?.open"))
  await b.evaluate('window.releaseOld();window.fetch=window.nativeFetch');await pause(150);await denied(b,'revoked_target2_original_cookie_late_response')
  await click(b,'查看成员资格');await until(()=>b.evaluate("location.pathname==='/membership'"))
  await b.evaluate('history.back()');await until(()=>b.evaluate("!document.querySelector('[data-lookup-result]')"));await navigate(b,'/membership');await until(()=>b.evaluate("location.pathname==='/membership'"))
  checks.push('核实网络失败清内容/重试；甲在途真实共享响应→正式撤销→pageshow收权/丢旧响应/后退无回填；管理响应丢失仅GET核对，无自动重放')
  const reapply=await post(b,'/api/me/membership-application',{platform_account:'ReviewPlatform_A',research_group:'真实重申草稿',expected_version:2});expect(reapply.status===200,'原账号重申失败')
  await denied(b,'real_reapply_pending')
  expect((await post(a,'/api/management/members/applications/2/review',{decision:'rejected',reason:'虚构重申需补正',expected_version:3})).status===200,'真实拒绝失败')
  await navigate(b,'/membership');await until(()=>b.evaluate("document.body.innerText.includes('虚构重申需补正')"));await denied(b,'real_reapply_rejected')
  expect((await post(b,'/api/me/membership-application',{platform_account:'ReviewPlatform_A',research_group:'真实补正后课题组',expected_version:4})).status===200,'真实补正失败')
  await click(a,'核对最新列表及所选申请');await reviewUI('Review_甲')
  await b.evaluate("window.dispatchEvent(new Event('focus'))");await until(()=>b.evaluate("!!document.querySelector('a[href=\"/platform-accounts\"]')"));await click(b,'账号查找');await until(()=>b.evaluate("!!document.getElementById('platform_account')"));await query(b,'ReviewPlatform_B')
  const positive=await b.evaluate("fetch('/api/auth/context').then(r=>r.json()).then(p=>p.data)")
  expect(positive.account.account_id===2&&positive.account.role==='member'&&positive.permissions.shared&&!positive.permissions.management,'获批未保持原普通成员')
  await click(b,'我的账号');await until(()=>b.evaluate("document.body.innerText.includes('有效成员')&&document.querySelector('[data-account=login]')?.textContent==='Review_甲'"))
  checks.push('甲正式重申pending→真实拒绝/本人原因→真实补正→Edge再审核，获批前零共享；原ID仅恢复active/member后查找成功')
  // 提醒原会话确认仅已见；退出并用同一虚构账号再登录不会无限弹历史提醒。
  await navigate(c,'/account');await until(()=>c.evaluate("!!document.querySelector('[data-account=email]')"));await c.logout();await c.login('Review_乙')
  expect(await c.evaluate("!document.querySelector('dialog')?.open&&!document.querySelector('a[href=\"/platform-accounts\"]')"),'重新登录重复历史提醒或恢复共享')
  const cached=await c.evaluate("(async()=>{const r=await fetch('/api/me/account');return {status:r.status,cache:r.headers.get('Cache-Control'),storage:localStorage.length+sessionStorage.length}})()")
  expect(cached.status===200&&cached.cache==='no-store'&&cached.storage===0,'本人缓存或持久敏感存储不符')
  // 再次撤销乙只现状（正式API），保护head直接请求。
  expect((await post(a,'/api/management/members/3/revoke',{})).code==='ALREADY_REVOKED','重复撤销未返回现状')
  expect((await post(a,'/api/management/members/1/revoke',{})).code==='MANAGEMENT_TARGET_PROTECTED','head直接请求未保护')
  await writeFile(path.join(output,'results.json'),JSON.stringify({version,checks,measurements,matrix,timeline,positive,cached,revocation_fixture_used:false,independent_review:false,human_acceptance:null},null,2)+'\n')
  console.log(JSON.stringify({version,checks,matrix,timeline,cached},null,2))
}catch(error){
  for(const [name,browser] of [['head',a],['member',b]])if(browser){await browser.screenshot('failure-'+name);await writeFile(path.join(output,'failure-'+name+'.json'),JSON.stringify(await browser.evaluate("({path:location.pathname,text:document.querySelector('main')?.innerText,focus:document.activeElement?.id})"),null,2))}
  throw error
}finally{if(a)await a.close();if(b)await b.close();if(c)await c.close()}

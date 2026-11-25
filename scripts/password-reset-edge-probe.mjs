// 只由verify_password_reset_edge派生执行；四个独立Edge配置，所有数据虚构。
const workspace = globalThis.process.argv[4]
const checks = [], measurements = [], matrix = []
let a, b, c, r
async function click(browser, text) {
  await browser.evaluate(`[...document.querySelectorAll('a,button')].find(e=>e.textContent.trim()===${JSON.stringify(text)}).focus()`)
  await browser.key('Enter', 'Enter', 13)
}
async function navigate(browser, url) { await browser.call('Page.navigate', { url: base + url }) }
async function account(browser) {
  await navigate(browser, '/account')
  await until(() => browser.evaluate("!!document.getElementById('email-change-target')"))
}
async function query(browser, target, expected) {
  await navigate(browser, '/platform-accounts')
  await until(() => browser.evaluate("!!document.getElementById('platform_account')"))
  await browser.fill('platform_account', target); await browser.key('Tab', 'Tab', 9); await browser.key('Enter', 'Enter', 13)
  await until(() => browser.evaluate(`document.querySelector('[data-lookup-result]')?.innerText.includes(${JSON.stringify(expected)})`))
}
async function resetPage(browser) {
  await navigate(browser, '/password-reset')
  await until(() => browser.evaluate("!!document.getElementById('reset-email') && !document.querySelector('.password-reset fieldset').disabled"))
}
async function begin(browser, email) {
  await browser.fill('reset-email', email); await browser.key('Tab', 'Tab', 9)
  expect(await browser.evaluate("document.activeElement.type==='submit'"), '邮箱Tab未到发码按钮')
  await browser.key('Enter', 'Enter', 13)
  await until(() => browser.evaluate("!!document.getElementById('reset-code') && !document.querySelector('.password-reset fieldset').disabled"))
  expect(await browser.evaluate("document.activeElement.id==='reset-code'"), '发码后焦点未到验证码')
}
async function codeFor(email) {
  const inbox = JSON.parse(await readFile(path.join(workspace, 'private-password-reset-inbox.json'), 'utf8'))
  return inbox.findLast(x => x.recipient === email).code
}
async function verifyCode(browser, email) {
  await browser.fill('reset-code', await codeFor(email)); await browser.key('Tab', 'Tab', 9); await browser.key('Enter', 'Enter', 13)
  await until(() => browser.evaluate("!!document.getElementById('reset-password') && !document.querySelector('.password-reset fieldset').disabled"))
  expect(await browser.evaluate("document.activeElement.id==='reset-password'"), '验证后焦点未到新密码')
}
async function submitPassword(browser, password) {
  await browser.fill('reset-password', password); await browser.key('Tab', 'Tab', 9); await browser.key('Enter', 'Enter', 13)
}
async function loginWith(browser, identifier, password, success = true) {
  await browser.readyLogin(); await browser.fill('identifier', identifier); await browser.fill('password', password)
  await browser.key('Tab', 'Tab', 9); await browser.key('Enter', 'Enter', 13)
  await until(() => browser.evaluate(success ? "location.pathname==='/account' && !!document.querySelector('[data-account=email]')"
    : "document.body.innerText.includes('不匹配') && document.getElementById('password').value===''") )
}
async function closeResetNotice(browser) {
  await until(() => browser.evaluate("location.pathname==='/login' && document.querySelector('dialog')?.open"))
  expect(await browser.evaluate("document.querySelector('dialog').innerText.includes('密码已重置') && !document.querySelector('[data-account=email]') && !document.querySelector('[data-lookup-result]')"), '旧页未清除或重置原因错误')
  expect(await browser.evaluate("!document.querySelector('dialog').innerText.includes('免重输')"), '重置提醒误用降级继续')
  await click(browser, '关闭提醒')
  expect(await browser.evaluate("location.pathname==='/login'&&!document.querySelector('dialog').open"), '关闭后回到旧页')
}
async function changeEmail(browser, email) {
  await account(browser); await browser.fill('email-change-target', email)
  await browser.key('Tab', 'Tab', 9); await browser.key('Enter', 'Enter', 13)
  await until(() => browser.evaluate("!!document.getElementById('email-change-code') && !document.querySelector('.email-change fieldset').disabled"))
  await browser.fill('email-change-code', await codeFor(email)); await browser.key('Tab', 'Tab', 9); await browser.key('Enter', 'Enter', 13)
  await until(() => browser.evaluate(`document.querySelector('[data-current-email]')?.textContent===${JSON.stringify(email)}&&!document.getElementById('email-change-code')`))
}
async function oldRequests(browser, label) {
  const results = await browser.evaluate(`(async()=>{const urls=['/api/auth/context','/api/me/account','/api/me/membership-application','/api/platform-accounts/lookup?platform_account=ReviewPlatform_B','/api/management/members'];return await Promise.all(urls.map(async url=>{const r=await fetch(url);const p=await r.json();return {url,status:r.status,code:p.code,shared_values:p.data?1:0,cache:r.headers.get('Cache-Control')}}))})()`)
  expect(results.every(x => x.status === 401 && x.code === 'SESSION_RESET' && x.shared_values === 0 && x.cache === 'no-store'), '某旧Cookie仍能访问已交付入口')
  matrix.push({ identity: label, results })
}
try {
  a = await open(); b = await open(); c = await open(); r = await open()
  const version = await a.call('Browser.getVersion')
  await a.login('Review_主管'); await b.login('Review_甲'); await c.login('Review_甲')
  await query(b, 'ReviewPlatform_B', 'review-fictional-2@example.org')
  await c.evaluate("window.nativeFetch=window.fetch;window.fetch=async(...args)=>{if(args[0]==='/api/auth/context')throw new TypeError('明确虚构核实故障');return window.nativeFetch(...args)};window.dispatchEvent(new Event('focus'))")
  await until(() => c.evaluate("document.body.innerText.includes('未能核实当前身份') && !document.querySelector('[data-current-email]')"))
  expect(await c.evaluate("!document.querySelector('dialog')?.open && !document.body.innerText.includes('密码已重置')"), '核实失败误报重置')
  await c.evaluate('window.fetch=window.nativeFetch'); await click(c, '核对当前登录状态')
  await until(() => c.evaluate("!!document.querySelector('[data-current-email]')"))
  checks.push('两个独立Edge登录原ID2；P08有效共享对照存在；身份核实网络失败隐藏内容并可恢复，不误报密码重置')
  // P01公开入口，格式/关联/焦点及两步办理。
  await r.readyLogin(); await click(r, '通过当前邮箱找回密码')
  await until(() => r.evaluate("!!document.getElementById('reset-email')"))
  await r.fill('reset-email', 'bad'); await r.key('Tab', 'Tab', 9); await r.key('Enter', 'Enter', 13)
  await until(() => r.evaluate("document.activeElement.id==='reset-email' && document.activeElement.getAttribute('aria-invalid')==='true'"))
  expect(await r.evaluate("document.activeElement.getAttribute('aria-describedby').includes('reset-email-error')"), '字段错误未关联')
  await begin(r, 'review-fictional-1@example.org')
  const correct = await codeFor('review-fictional-1@example.org')
  await r.fill('reset-code', correct === '000000' ? '000001' : '000000'); await r.key('Tab', 'Tab', 9); await r.key('Enter', 'Enter', 13)
  await until(() => r.evaluate("document.querySelector('.password-reset').innerText.includes('验证码错误') && document.getElementById('reset-code').value===''") )
  await verifyCode(r, 'review-fictional-1@example.org')
  expect(await r.evaluate("location.pathname==='/password-reset' && document.querySelector('[data-reset-expiry]').innerText.includes('不延长')"), '步骤不在同页或延长截止')
  await submitPassword(r, originalPassword)
  await until(() => r.evaluate("document.getElementById('reset-password').getAttribute('aria-invalid')==='true' && document.getElementById('reset-password').value===''") )
  // 保留一个真实共享晚响应，重置后不得回填。
  await b.evaluate(`window.nativeFetch=window.fetch;window.lookupHeld=false;window.holdLookupOnce=true;window.fetch=async(...args)=>{const response=await window.nativeFetch(...args);if(String(args[0]).startsWith('/api/platform-accounts/lookup')&&window.holdLookupOnce){window.holdLookupOnce=false;window.lookupHeld=true;await new Promise(resolve=>window.releaseLookup=resolve)}return response}`)
  await b.fill('platform_account', 'ReviewPlatform_B'); await b.key('Tab', 'Tab', 9); await b.key('Enter', 'Enter', 13)
  await until(() => b.evaluate('window.lookupHeld'))
  await submitPassword(r, newPassword)
  await r.readyLogin(); expect(await r.evaluate("location.pathname==='/login' && document.body.innerText.includes('全部旧登录已失效')"), '成功未回登录或自动登录')
  await oldRequests(b, '独立旧Cookie1'); await oldRequests(c, '独立旧Cookie2')
  await b.evaluate("window.dispatchEvent(new Event('focus'))"); await c.evaluate("window.dispatchEvent(new Event('pageshow'))")
  await closeResetNotice(b); await closeResetNotice(c)
  await b.evaluate('window.releaseLookup();window.fetch=window.nativeFetch'); await pause(200)
  expect(await b.evaluate("!document.querySelector('[data-lookup-result]') && location.pathname==='/login'"), '晚共享响应回填')
  const other = await a.evaluate("fetch('/api/me/account').then(async r=>({status:r.status,account:(await r.json()).data.account}))")
  expect(other.status === 200 && other.account.account_id === 1, '另一账号会话被注销')
  for (const identifier of ['review-fictional-1@example.org', 'Review_甲']) await loginWith(r, identifier, originalPassword, false)
  await loginWith(b, 'review-fictional-1@example.org', newPassword)
  await loginWith(c, 'Review_甲', newPassword)
  checks.push('公开P01→P03同页两步/错误码/相同密码可纠正→成功回P01不自动登录；双入口旧密码拒绝、新密码同ID；两份旧Cookie各五入口401，切回/pageshow清内容和准确提醒，晚共享响应不回填；他人会话保持')
  // 1.8真实换邮箱→1.6真实撤销→新邮箱找回，旧邮箱边界。
  await c.logout(); await c.login('Review_乙')
  await changeEmail(c, 'revoked-current19@example.org')
  await navigate(a, '/management/members')
  await until(() => a.evaluate("!![...document.querySelectorAll('button')].find(x=>x.getAttribute('aria-label')==='选择成员：Review_乙')"))
  await a.evaluate("[...document.querySelectorAll('button')].find(x=>x.getAttribute('aria-label')==='选择成员：Review_乙').click()")
  await until(() => a.evaluate("document.querySelector('[data-member=login]')?.textContent.startsWith('Review_乙')"))
  await click(a, '撤销普通成员资格'); await until(() => a.evaluate("document.getElementById('confirm-revocation')")); await click(a, '确认撤销资格')
  await until(() => a.evaluate("document.querySelector('[data-member=status]')?.innerText.includes('已撤销')"))
  await resetPage(r); await r.fill('reset-email', 'review-fictional-2@example.org'); await r.key('Tab', 'Tab', 9); await r.key('Enter', 'Enter', 13)
  await until(() => r.evaluate("document.getElementById('reset-email').getAttribute('aria-invalid')==='true'"))
  await begin(r, 'revoked-current19@example.org'); await verifyCode(r, 'revoked-current19@example.org'); await submitPassword(r, newPassword)
  await r.readyLogin(); await loginWith(r, 'revoked-current19@example.org', newPassword)
  expect(await r.evaluate("document.body.innerText.includes('成员资格已撤销')&&!document.querySelector('a[href=\"/platform-accounts\"]')"), '找回恢复被撤销资格')
  const denied = await r.evaluate("fetch('/api/platform-accounts/lookup?platform_account=ReviewPlatform_A').then(async r=>({status:r.status,payload:await r.json()}))")
  expect(denied.status === 403 && !denied.payload.data, '撤销者找回后获取共享内容')
  matrix.push({ identity: '正式换邮箱/撤销后找回', status: denied.status, shared_values: 0 })
  await query(b, 'ReviewPlatform_B', 'revoked-current19@example.org')
  expect(await b.evaluate("document.getElementById('lookup-feedback').innerText.includes('成员已停用')"), '有效对照丢当前邮箱或停用提示')
  checks.push('P05真实换邮箱→P10正式撤销→旧邮箱找回拒绝/新邮箱找回成功→新密码原ID3仍revoked，403共享0；有效成员仍能查当前邮箱及停用提示')
  // 明确发送失败的页面路径。
  await writeFile(path.join(workspace, 'private-password-reset-control.json'), JSON.stringify({ send_state: 'failed' }))
  await resetPage(r); await begin(r, 'review-fictional-4@example.org')
  expect(await r.evaluate("document.querySelector('.password-reset').innerText.includes('明确失败')&&document.querySelector('.password-reset button[type=submit]').disabled"), '明确失败可验证或误报成功')
  // 长邮箱由真实1.8办理，pending身份保持。
  await c.evaluate("window.dispatchEvent(new Event('focus'))"); await closeResetNotice(c); await c.login('Review_长资料')
  const longEmail = 'long.' + 'x'.repeat(54) + '@example.org'
  await writeFile(path.join(workspace, 'private-password-reset-control.json'), '{}')
  await changeEmail(c, longEmail)
  await writeFile(path.join(workspace, 'private-password-reset-control.json'), JSON.stringify({ send_state: 'unknown' }))
  await resetPage(r); await begin(r, longEmail)
  expect(await r.evaluate("document.querySelector('.password-reset').innerText.includes('发送结果未确认')"), '发送未知反馈错误')
  for (const width of [1280,1440,640]) {
    await r.call('Emulation.setDeviceMetricsOverride', { width, height: width === 1440 ? 900 : 720, deviceScaleFactor: 1, mobile: false })
    const measure = await r.evaluate("({width:innerWidth,height:innerHeight,ratio:devicePixelRatio,overflow:document.documentElement.scrollWidth>innerWidth,controls:[...document.querySelector('.password-reset').querySelectorAll('input,button')].map(x=>x.getBoundingClientRect().height),email:document.querySelector('[data-reset-email]').textContent,background:getComputedStyle(document.body).backgroundColor,text:getComputedStyle(document.documentElement).color})")
    expect(!measure.overflow && measure.ratio === 1 && measure.controls.every(x => x >= 44) && measure.email === longEmail, '正式窗口/控件/长邮箱错误')
    measurements.push(measure); await r.screenshot('reset-code-' + width)
  }
  await r.call('Emulation.setDeviceMetricsOverride', { width:1280,height:720,deviceScaleFactor:1,mobile:false })
  // 正确验证确实已提交，只丢失交给Vue的响应；不得再次使用已消费码。
  await r.evaluate(`window.nativeFetch=window.fetch;window.verifyPosts=0;window.fetch=async(...args)=>{const response=await window.nativeFetch(...args);if(String(args[0]).endsWith('/password-reset/verify')){window.verifyPosts++;throw new TypeError('明确虚构验证响应丢失')}return response}`)
  await r.fill('reset-code', await codeFor(longEmail)); await r.key('Tab', 'Tab', 9); await r.key('Enter', 'Enter', 13)
  await until(() => r.evaluate("document.querySelector('.password-reset').innerText.includes('验证码可能已消费')&&!document.getElementById('reset-password')"))
  expect(await r.evaluate('window.verifyPosts===1'), '验证未知自动重放')
  await r.evaluate('window.fetch=window.nativeFetch')
  await r.call('Page.reload'); await until(() => r.evaluate("!!document.getElementById('reset-email')"))
  const safety = await r.evaluate("({storage:localStorage.length+sessionStorage.length,query:location.search,hash:location.hash})")
  expect(safety.storage === 0 && !safety.query && !safety.hash, '能力进入URL或持久存储')
  checks.push('明确发送失败禁验证；unknown当前正确码可提交，1280×720/100%、1440和640窄窗长邮箱/44px/无整页溢出；真实验证响应丢失仅POST一次、不取得第二grant；刷新丢能力，URL/持久存储为空')
  // head最终提交已成功，但页面得到未知；引导到现有登录页手工核对。
  await writeFile(path.join(workspace, 'private-password-reset-control.json'), '{}')
  await resetPage(r); await begin(r, 'review-fictional-0@example.org'); await verifyCode(r, 'review-fictional-0@example.org')
  await r.evaluate(`window.nativeFetch=window.fetch;window.completePosts=0;window.fetch=async(...args)=>{const response=await window.nativeFetch(...args);if(String(args[0]).endsWith('/password-reset/complete')){window.completePosts++;throw new TypeError('明确虚构最终响应丢失')}return response}`)
  await submitPassword(r, newPassword)
  await until(() => r.evaluate("document.querySelector('.password-reset').innerText.includes('密码重置结果未确认')&&!document.getElementById('reset-password')"))
  expect(await r.evaluate('window.completePosts===1'), '最终未知自动重放改密')
  await r.screenshot('reset-result-unknown')
  await r.evaluate('window.fetch=window.nativeFetch'); await click(r, '前往登录核对结果')
  await loginWith(r, 'Review_主管', newPassword)
  const headContext = await r.evaluate("fetch('/api/me/account').then(r=>r.json()).then(x=>x.data)")
  expect(headContext.account.account_id === 1 && headContext.account.role === 'head', 'head找回改变原ID或归属')
  await a.evaluate("window.dispatchEvent(new Event('focus'))"); await closeResetNotice(a)
  // 同账号新登录仍可用；其他账号的重置不影响ID2。后退不能恢复退出前内容。
  await account(b); expect(await b.evaluate("document.querySelector('[data-account=login]').textContent==='Review_甲'"), '其他账号重置影响ID2')
  await navigate(b, '/setup'); await until(() => b.evaluate("location.pathname==='/setup'"))
  await b.evaluate(`(async()=>{const token=(await(await fetch('/api/auth/csrf')).json()).data.csrf_token;await fetch('/api/auth/logout',{method:'POST',headers:{'X-CSRFToken':token,'Content-Type':'application/json'},body:'{}'});history.back()})()`)
  await b.readyLogin(); expect(await b.evaluate("!document.querySelector('[data-current-email]')"), '后退回填退出前本人内容')
  checks.push('head真实改密最终响应丢失→仅一次POST/清密码和能力→前往现有P01新密码核对→原ID/head保持；head旧管理页清内容并重置提醒；其他账号新会话保持，退出后浏览器后退无旧内容')
  await writeFile(path.join(output,'results.json'),JSON.stringify({version,checks,measurements,matrix,safety,headContext,
    independent_review:false,human_acceptance:null,real_mail_attempts:0},null,2)+'\n')
  console.log(JSON.stringify({version,checks,measurements,matrix,safety},null,2))
} catch(error) {
  for (const [name,browser] of [['head',a],['old1',b],['old2',c],['resetter',r]]) if(browser) {
    // 失败截图前清除输入控件，防止虚构码/口令也进入证据。
    await browser.evaluate("document.querySelectorAll('input').forEach(x=>x.value='')").catch(()=>{})
    await browser.screenshot('failure-'+name)
    await writeFile(path.join(output,'failure-'+name+'.json'),JSON.stringify(await browser.evaluate("({path:location.pathname,text:document.querySelector('main')?.innerText,focus:document.activeElement?.id})"),null,2))
  }
  throw error
} finally { for(const browser of [a,b,c,r]) if(browser) await browser.close() }

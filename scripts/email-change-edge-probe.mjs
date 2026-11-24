// 浏览器真实操作；Mock收件箱及故障均为隔离测试工具，不新增业务接口。
const workspace = globalThis.process.argv[4]
const checks = [], measurements = [], matrix = []
let a, b, c
async function click(browser, text) {
  await browser.evaluate(`[...document.querySelectorAll('a,button')].find(e=>e.textContent.trim()===${JSON.stringify(text)}).focus()`)
  await browser.key('Enter', 'Enter', 13)
}
async function navigate(browser, url) { await browser.call('Page.navigate', { url: base + url }) }
async function account(browser) { await navigate(browser, '/account'); await until(() => browser.evaluate("!!document.getElementById('email-change-target')")) }
async function query(browser, target, expectedEmail) {
  await navigate(browser, '/platform-accounts'); await until(() => browser.evaluate("!!document.getElementById('platform_account')"))
  await browser.fill('platform_account', target); await browser.key('Tab', 'Tab', 9); await browser.key('Enter', 'Enter', 13)
  await until(() => browser.evaluate(`document.querySelector('[data-lookup-result]')?.innerText.includes(${JSON.stringify(expectedEmail)})`))
}
async function begin(browser, email) {
  await browser.fill('email-change-target', email)
  await browser.key('Tab', 'Tab', 9)
  expect(await browser.evaluate("document.activeElement.type==='submit'"), '新邮箱Tab未到发码按钮')
  await browser.key('Enter', 'Enter', 13)
  await until(() => browser.evaluate("!!document.getElementById('email-change-code') && !document.querySelector('.email-change fieldset').disabled"))
  expect(await browser.evaluate("document.activeElement.id==='email-change-code'"), '发码后焦点未到验证码')
}
async function codeFor(email) {
  const inbox = JSON.parse(await readFile(path.join(workspace, 'private-email-change-inbox.json'), 'utf8'))
  return inbox.findLast(x => x.recipient === email).code
}
async function complete(browser, email) {
  await browser.fill('email-change-code', await codeFor(email))
  await browser.key('Tab', 'Tab', 9); await browser.key('Enter', 'Enter', 13)
  await until(() => browser.evaluate(`document.querySelector('[data-current-email]')?.textContent===${JSON.stringify(email)} && !document.getElementById('email-change-code')`))
}
try {
  a = await open(); b = await open(); c = await open()
  const version = await a.call('Browser.getVersion')
  await a.login('Review_主管'); await b.login('Review_甲'); await c.login('Review_乙')
  await account(b)
  // 格式错误的键盘反馈。
  await b.fill('email-change-target', 'bad'); await b.key('Tab', 'Tab', 9); await b.key('Enter', 'Enter', 13)
  await until(() => b.evaluate("document.activeElement.id==='email-change-target' && document.activeElement.getAttribute('aria-invalid')==='true'"))
  expect(await b.evaluate("document.activeElement.getAttribute('aria-describedby').includes('email-change-target-error')"), '错误未关联')
  // 收信前共享及登录读源仍旧址。
  await begin(b, 'member-changed18@example.org')
  expect(await b.evaluate("document.querySelector('[data-current-email]').textContent==='review-fictional-1@example.org'"), '验证前提前改址')
  await query(c, 'ReviewPlatform_A', 'review-fictional-1@example.org')
  checks.push('P05同页键盘格式/焦点/Tab→发码，P05及另一有效成员P08在验证前仍读取旧邮箱')
  // 确认错误码保留目标、清输入，错误计数另由服务测试核对。
  const correct = await codeFor('member-changed18@example.org')
  await b.fill('email-change-code', correct === '000000' ? '000001' : '000000')
  await b.key('Tab', 'Tab', 9); await b.key('Enter', 'Enter', 13)
  await until(() => b.evaluate("document.querySelector('.email-change').innerText.includes('验证码错误') && document.getElementById('email-change-code').value===''"))
  // 原生网络实际已保存，再向Vue丢失响应；必须只发一次，GET核对实际邮箱。
  await b.evaluate(`window.nativeFetch=window.fetch;window.changePosts=0;window.fetch=async(...args)=>{const r=await window.nativeFetch(...args);if(String(args[0]).endsWith('/email-change/complete')){window.changePosts++;throw new TypeError('明确隔离故障：丢最终响应')}return r}`)
  await complete(b, 'member-changed18@example.org')
  expect(await b.evaluate('window.changePosts===1'), '结果未知自动重放')
  expect(await b.evaluate("document.querySelector('.email-change').innerText.includes('已核对')"), '丢响应未核对结果')
  await b.evaluate('window.fetch=window.nativeFetch')
  await query(c, 'ReviewPlatform_A', 'member-changed18@example.org')
  checks.push('错误码不换址；真实换绑已提交但最终响应丢失→仅一次POST→GET核对成功→P08新联系地址')
  await account(b)
  const longTarget = 'long.' + 'x'.repeat(54) + '@example.org'
  await writeFile(path.join(workspace, 'private-email-change-control.json'), JSON.stringify({ send_state: 'failed' }))
  await begin(b, longTarget)
  expect(await b.evaluate("document.querySelector('.email-change').innerText.includes('明确失败') && document.querySelector('.email-change button[type=submit]').disabled"), '发送失败允许更换或提示错误')
  for (const width of [1280, 1440, 640]) {
    await b.call('Emulation.setDeviceMetricsOverride', { width, height: width === 1440 ? 900 : 720, deviceScaleFactor: 1, mobile: false })
    const result = await b.evaluate("({width:innerWidth,height:innerHeight,ratio:devicePixelRatio,overflow:document.documentElement.scrollWidth>innerWidth,controls:[...document.querySelector('.email-change').querySelectorAll('button,input')].map(x=>x.getBoundingClientRect().height),email:document.querySelector('[data-current-email]').textContent})")
    expect(!result.overflow && result.ratio === 1 && result.controls.every(x => x >= 44), '窗口或控件不符合正式UX')
    expect(await b.evaluate(`document.querySelector('[data-pending-email]').textContent===${JSON.stringify(longTarget)}`), '长邮箱被截断')
    await b.evaluate("document.querySelector('.email-change').scrollIntoView()")
    measurements.push(result); await b.screenshot('account-' + width)
  }
  await b.call('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false })
  await click(b, '修改新邮箱或取消本次步骤')
  await writeFile(path.join(workspace, 'private-email-change-control.json'), JSON.stringify({ send_state: 'unknown' }))
  await begin(b, 'unknown-changed18@example.org')
  expect(await b.evaluate("document.querySelector('.email-change').innerText.includes('发送结果未确认') && document.querySelector('[data-current-email]').textContent==='member-changed18@example.org'"), '发送未知误报更换')
  await click(b, '修改新邮箱或取消本次步骤')
  await writeFile(path.join(workspace, 'private-email-change-control.json'), '{}')
  checks.push('实际Mock发送失败禁完成、当前邮箱保持；unknown如实提示，与最终提交未知分开；长新地址在三窗口完整可看')
  // 旧邮箱不再登录；新地址及原登录名仍为原ID2。
  await b.logout(); await b.readyLogin(); await b.fill('identifier', 'review-fictional-1@example.org')
  await b.fill('password', emailChangePassword); await b.key('Enter', 'Enter', 13)
  await until(() => b.evaluate("document.body.innerText.includes('不匹配')"))
  await b.login('member-changed18@example.org')
  let context = await b.evaluate("fetch('/api/me/account').then(r=>r.json()).then(x=>x.data)")
  expect(context.account.account_id === 2 && context.account.email_version === 2, '新地址不是原ID2')
  await b.logout(); await b.login('Review_甲')
  checks.push('1280×720/100%、1440及640窄窗44px/无整页溢出；旧邮箱登录拒绝，新邮箱及原登录名用原密码进入原ID2')
  // 未获资格的真实账号可办本人业务但不能共享。
  await account(c); await c.logout(); await c.login('Review_长资料')
  await begin(c, 'pending-changed18@example.org'); await complete(c, 'pending-changed18@example.org')
  let denied = await c.evaluate("fetch('/api/platform-accounts/lookup?platform_account=ReviewPlatform_A').then(async r=>({status:r.status,payload:await r.json(),cache:r.headers.get('Cache-Control')}))")
  expect(denied.status === 403 && !denied.payload.data && !JSON.stringify(denied.payload).includes('member-changed18@example.org'), 'pending换绑授予共享权或泄露')
  matrix.push({ identity: '真实pending换邮箱后', ...denied })
  await c.logout(); await c.login('Review_乙'); await query(c, 'ReviewPlatform_A', 'member-changed18@example.org')
  // 通过正式P10撤销乙，保留旧共享页观察收权。
  await navigate(a, '/management/members')
  await until(() => a.evaluate("!![...document.querySelectorAll('button')].find(x=>x.getAttribute('aria-label')==='选择成员：Review_乙')"))
  await a.evaluate("[...document.querySelectorAll('button')].find(x=>x.getAttribute('aria-label')==='选择成员：Review_乙').click()")
  await until(() => a.evaluate("document.querySelector('[data-member=login]')?.textContent.startsWith('Review_乙')"))
  await click(a, '撤销普通成员资格'); await until(() => a.evaluate("document.getElementById('confirm-revocation')")); await click(a, '确认撤销资格')
  await until(() => a.evaluate("document.querySelector('[data-member=status]')?.innerText.includes('已撤销')"))
  await c.evaluate("window.dispatchEvent(new Event('focus'))")
  await until(() => c.evaluate("location.pathname==='/login' && document.querySelector('dialog')?.open"))
  expect(await c.evaluate("!document.querySelector('[data-lookup-result]')"), '撤销后旧共享未清')
  await click(c, '查看成员资格'); await until(() => c.evaluate("location.pathname==='/membership'"))
  await account(c); await begin(c, 'revoked-changed18@example.org'); await complete(c, 'revoked-changed18@example.org')
  expect(await c.evaluate("document.body.innerText.includes('成员资格已撤销') && !document.querySelector('a[href=\"/platform-accounts\"]')"), '撤销者换绑恢复资格')
  denied = await c.evaluate("fetch('/api/platform-accounts/lookup?platform_account=ReviewPlatform_A').then(async r=>({status:r.status,payload:await r.json(),cache:r.headers.get('Cache-Control')}))")
  expect(denied.status === 403 && !denied.payload.data, '撤销者共享API未拒绝')
  matrix.push({ identity: '正式撤销后换邮箱', ...denied })
  await query(b, 'ReviewPlatform_B', 'revoked-changed18@example.org')
  expect(await b.evaluate("document.getElementById('lookup-feedback').innerText.includes('成员已停用')"), '被撤销目标缺少停用提示')
  checks.push('真实pending本人可换址但403零共享；P10正式撤销乙→旧P08收权提醒→原会话换邮箱仍revoked→甲P08可查乙新邮箱及停用提示')
  // 身份核实失败、恢复、刷新和浏览器后退；不误报撤销。
  await account(b)
  await b.evaluate("window.nativeFetch=window.fetch;window.fetch=async(...args)=>{if(args[0]==='/api/auth/context')throw new TypeError('明确隔离故障：身份核实失败');return window.nativeFetch(...args)};window.dispatchEvent(new Event('focus'))")
  await until(() => b.evaluate("document.body.innerText.includes('未能核实当前身份')"))
  expect(await b.evaluate("!document.querySelector('[data-current-email]')&&!document.body.innerText.includes('成员资格已撤销')"), '身份核实失败未清内容或误报撤销')
  await b.evaluate('window.fetch=window.nativeFetch'); await click(b, '核对当前登录状态')
  await until(() => b.evaluate("!!document.getElementById('email-change-target')"))
  await b.call('Page.reload'); await until(() => b.evaluate("document.querySelector('[data-current-email]')?.textContent==='member-changed18@example.org'"))
  const safety = await b.evaluate("({storage:localStorage.length+sessionStorage.length,query:location.search,hash:location.hash})")
  expect(safety.storage === 0 && !safety.query && !safety.hash, '流程能力进入持久存储/URL')
  const cache = await b.evaluate("fetch('/api/me/account').then(r=>r.headers.get('Cache-Control'))")
  expect(cache === 'no-store', '本人响应缓存边界错误')
  await b.screenshot('final-account')
  checks.push('身份核实失败隐藏本人内容/不误报撤销/可重试；刷新持久化邮箱，浏览器持久存储与URL无能力，敏感响应no-store')
  // 实际发码响应已产生，但页面尚未拿到能力时退出，再释放旧响应。
  await b.evaluate(`window.nativeFetch=window.fetch;window.startHeld=false;window.fetch=async(...args)=>{const r=await window.nativeFetch(...args);if(String(args[0]).endsWith('/email-change/start')){window.startHeld=true;await new Promise(resolve=>window.releaseStart=resolve)}return r}`)
  await b.fill('email-change-target', 'late-start18@example.org'); await b.key('Tab', 'Tab', 9); await b.key('Enter', 'Enter', 13)
  await until(() => b.evaluate('window.startHeld')); await b.logout()
  await b.evaluate('window.releaseStart();window.fetch=window.nativeFetch'); await pause(150)
  expect(await b.evaluate("location.pathname==='/login'&&!document.querySelector('[data-pending-email]')&&!document.querySelector('[data-current-email]')"), '退出后晚发码响应回填')
  await b.login('Review_甲')
  expect(await b.evaluate("document.querySelector('[data-current-email]').textContent==='member-changed18@example.org'"), '未验证发码改变邮箱')
  // head验证已经提交，向旧页面暂扣最终响应；退出后释放不能回填或误登录。
  await account(a); await begin(a, 'head-changed18@example.org')
  await a.evaluate(`window.nativeFetch=window.fetch;window.completeHeld=false;window.fetch=async(...args)=>{const r=await window.nativeFetch(...args);if(String(args[0]).endsWith('/email-change/complete')){window.completeHeld=true;await new Promise(resolve=>window.releaseComplete=resolve)}return r}`)
  await a.fill('email-change-code', await codeFor('head-changed18@example.org')); await a.key('Tab', 'Tab', 9); await a.key('Enter', 'Enter', 13)
  await until(() => a.evaluate('window.completeHeld')); await a.logout()
  await a.evaluate('window.releaseComplete();window.fetch=window.nativeFetch'); await pause(150)
  expect(await a.evaluate("location.pathname==='/login'&&!document.querySelector('[data-current-email]')"), '退出后晚换绑响应回填')
  await a.login('Review_主管')
  const headContext = await a.evaluate("fetch('/api/me/account').then(r=>r.json()).then(x=>x.data)")
  expect(headContext.account.account_id === 1 && headContext.account.role === 'head' && headContext.account.email === 'head-changed18@example.org', 'head换绑角色/原ID丢失')
  await b.call('Page.navigate', { url: base + '/setup' }); await until(() => b.evaluate("location.pathname==='/setup'"))
  await b.evaluate(`(async()=>{const token=(await(await fetch('/api/auth/csrf')).json()).data.csrf_token;await fetch('/api/auth/logout',{method:'POST',headers:{'X-CSRFToken':token,'Content-Type':'application/json'},body:'{}'});history.back()})()`)
  await b.readyLogin(); expect(await b.evaluate("!document.querySelector('[data-current-email]')"), '退出后浏览器后退回填旧邮箱')
  checks.push('真实发码及head换绑最终响应各在退出后释放均无回填；head重登原ID/角色保持，新页退出→浏览器后退无旧邮箱')
  await writeFile(path.join(output, 'results.json'), JSON.stringify({ version, checks, measurements, matrix, safety, cache, headContext, independent_review: false, human_acceptance: null }, null, 2) + '\n')
  console.log(JSON.stringify({ version, checks, measurements, matrix, safety, cache }, null, 2))
} catch (error) {
  for (const [name, browser] of [['head', a], ['member', b], ['target', c]]) if (browser) {
    await browser.screenshot('failure-' + name)
    await writeFile(path.join(output, 'failure-' + name + '.json'), JSON.stringify(await browser.evaluate("({path:location.pathname,text:document.querySelector('main')?.innerText,focus:document.activeElement?.id})"), null, 2))
  }
  throw error
} finally { if (a) await a.close(); if (b) await b.close(); if (c) await c.close() }

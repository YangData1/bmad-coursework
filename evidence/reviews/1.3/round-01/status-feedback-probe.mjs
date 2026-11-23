// Appended to the existing CDP helper in ignored .analysis; no password literal.
const localSignal = process.env.S13_REVIEW_SIGNAL
const findings = []
let browser
try {
  browser = await open()
  const version = await browser.call('Browser.getVersion')
  await browser.login('Apply_新')
  await browser.fill('platform_account', 'Review_Feedback_X')
  await browser.fill('research_group', '独立评审虚构课题组')
  await browser.click('提交成员资格申请')
  await until(() => browser.evaluate("!!document.querySelector('[data-application=platform]') && document.body.innerText.includes('本人申请已保存')"))
  const initial = await browser.evaluate("({text:document.body.innerText,path:location.pathname})")
  await writeFile(localSignal+'.ready', 'ready')
  await until(async () => { try { return (await readFile(localSignal+'.done','utf8')) === 'done' } catch { return false } })
  // Same lifecycle event that App.vue registers: revalidate auth, then reload the application.
  await browser.evaluate("window.dispatchEvent(new Event('focus'))")
  await until(() => browser.evaluate("document.getElementById('application-result')?.textContent==='当前成员资格有效'"))
  const result = await browser.evaluate("(async()=>{const r=await fetch('/api/me/membership-application');return {text:document.body.innerText,api:(await r.json()).data,path:location.pathname}})()")
  findings.push({
    case:'同页pending成功提示→合法approved/active fixture→focus重新核实并读取',
    observed:result,
    initial_pending:initial.text.includes('本人申请已保存，待管理员人工核对；尚未授予成员资格。'),
    stale_success_notice:result.text.includes('本人申请已保存，待管理员人工核对；尚未授予成员资格。'),
    actual_membership:result.api.account.membership_status,
    actual_application:result.api.application.status,
    conclusion:result.text.includes('尚未授予成员资格') ? '已复现反馈矛盾，产品未通过此反例' : '未复现',
  })
  await browser.screenshot('stale-success-notice')
  await writeFile(path.join(output,'result.json'),JSON.stringify({version,findings,fixture_limit:'独立连接仅准备申请人合法结果分支；不是真实1.4审核、不计F1完整通过'},null,2)+'\n')
  console.log(JSON.stringify({actual_membership:result.api.account.membership_status,actual_application:result.api.application.status,stale_notice:findings[0].stale_success_notice}))
} finally { if(browser) await browser.close() }

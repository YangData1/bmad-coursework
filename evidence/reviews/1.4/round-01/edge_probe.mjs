// 附加到已读取的 Edge CDP helper；只有隔离应用、虚构资料和随机本机工具口令。
const [,,workspace,python] = process.argv.slice(2)
const { existsSync: fileExists, writeFileSync } = await import('node:fs')
let browser, blocker
const result = { outcome: 'investigating', checks: [] }
async function click(text) {
  await browser.evaluate(`[...document.querySelectorAll('a,button')].find(e => e.textContent.trim() === ${JSON.stringify(text)}).focus()`)
  await browser.key('Enter','Enter',13)
}
async function shot(name) { await browser.screenshot(name) }
try {
  browser = await open()
  await browser.evaluate("window.reviewUnhandled=[];window.addEventListener('unhandledrejection', e => window.reviewUnhandled.push(String(e.reason)))")
  result.version = await browser.call('Browser.getVersion')
  await browser.login('Review_主管')
  await click('管理')
  await until(() => browser.evaluate("!!document.querySelector('a[href=\"/management/members\"]')"))
  result.homeNav = await browser.evaluate("({path:location.pathname,active:[...document.querySelectorAll('aside a.selected')].map(a=>a.textContent)})")
  await browser.evaluate("document.querySelector('a[href=\"/management/members\"]').focus()")
  await browser.key('Enter','Enter',13)
  await until(() => browser.evaluate("!!document.querySelector('[aria-label=\"核对申请：Review_甲\"]')"))
  result.membersNav = await browser.evaluate("({path:location.pathname,active:[...document.querySelectorAll('aside a.selected')].map(a=>a.textContent)})")
  await shot('navigation-no-selected-parent')
  await browser.evaluate("document.querySelector('[aria-label=\"核对申请：Review_甲\"]').focus()")
  await browser.key('Enter','Enter',13)
  await until(() => browser.evaluate("!!document.getElementById('decision')"))
  await browser.evaluate("document.getElementById('decision').focus()")
  await browser.key('End','End',35)
  await browser.key('Tab','Tab',9)
  const reason = '明确虚构原因：请补正平台对应关系。此输入在未保存后仍应供本人核对。'
  await browser.fill('reason',reason)
  await browser.evaluate(`window.nativeFetch=window.fetch;window.reviewResponses=[];window.fetch=async(...args)=>{const r=await window.nativeFetch(...args);if(String(args[0]).endsWith('/2/review'))window.reviewResponses.push({status:r.status,body:await r.clone().json()});return r}`)
  blocker = spawn(python, [path.resolve('evidence/reviews/1.4/round-01/hold_lock.py'),workspace], { windowsHide:true, stdio:'ignore' })
  await until(() => fileExists(path.join(workspace,'lock-ready')))
  await click('保存审核结果')
  await until(() => browser.evaluate("window.reviewResponses.length===1 && document.getElementById('review-feedback')?.innerText.includes('数据库忙')"))
  result.afterBusy = await browser.evaluate("({path:location.pathname,text:document.querySelector('main').innerText,reasonVisible:!!document.getElementById('reason'),decisionVisible:!!document.getElementById('decision'),responses:window.reviewResponses,focus:document.activeElement.id})")
  await shot('busy-error-hides-input')
  writeFileSync(path.join(workspace,'lock-release'),'release','utf8')
  await new Promise(resolve => { if (blocker.exitCode !== null) resolve(); else blocker.once('exit',resolve) })
  await click('核对目标当前申请、资格和资料')
  await until(() => browser.evaluate("!!document.getElementById('decision') && !document.querySelector('fieldset').disabled"))
  result.afterRetry = await browser.evaluate("({path:location.pathname,decision:document.getElementById('decision').value,reasonVisible:!!document.getElementById('reason'),target:document.querySelector('[data-review=login]').textContent,responses:window.reviewResponses})")
  expect(result.afterBusy.responses[0].status===503 && result.afterBusy.responses[0].body.code==='DATABASE_BUSY','没有收到真实503')
  expect(!result.afterBusy.reasonVisible && result.afterRetry.decision==='' && !result.afterRetry.reasonVisible,'未复现输入丢失')
  // 重新选未通过以查看模型中真正的 reason 值，避免只凭隐藏控件断言数据丢失。
  await browser.evaluate("document.getElementById('decision').focus()")
  await browser.key('End','End',35)
  await browser.key('Tab','Tab',9)
  result.reasonAfterReselect = await browser.evaluate("document.getElementById('reason').value")
  expect(result.reasonAfterReselect==='', '原输入其实仍存在')
  await shot('retry-loses-reason')
  result.checks.push('真实写锁超时503，原账号仍合法head，数据库未保存；手动GET恢复同一pending目标后原原因/选择丢失，只有一次POST')
  result.checks.push('P09的管理导航有selected，进入P10后没有任何selected导航')
  result.unhandledRejections = await browser.evaluate('window.reviewUnhandled')
  result.outcome = 'reproduced-defect'
  await writeFile(path.join(output,'result.json'),JSON.stringify(result,null,2)+'\n','utf8')
  console.log('真实Edge反例已确认：503恢复丢失原因；P10管理导航不高亮。不是产品通过。')
} catch(error) {
  if(browser) await shot('probe-tool-failure')
  await writeFile(path.join(output,'failure.json'),JSON.stringify({error:error.message,result},null,2)+'\n','utf8')
  throw error
} finally {
  if(blocker?.exitCode===null) blocker.kill()
  if(browser) await browser.close()
}

// 独立复验：真实503→另一管理员拒绝→本人补正→列表再次选同一账号。
const [,,workspace,python] = process.argv.slice(2)
const { existsSync: fileExists, writeFileSync } = await import('node:fs')
let a,b,c,blocker
const result = { outcome:'investigating', human_acceptance:null }
async function click(browser,text) {
  await browser.evaluate(`[...document.querySelectorAll('a,button')].find(e=>e.textContent.trim()===${JSON.stringify(text)}).focus()`)
  await browser.key('Enter','Enter',13)
}
async function choose(browser) {
  await browser.evaluate("document.querySelector('[aria-label=\"核对申请：Review_甲\"]').focus()")
  await browser.key('Enter','Enter',13)
  await until(()=>browser.evaluate("!!document.getElementById('decision')&&!document.querySelector('fieldset').disabled"))
}
async function post(browser,url,body) {
  return browser.evaluate(`(async()=>{const token=(await(await fetch('/api/auth/csrf')).json()).data.csrf_token;const response=await fetch(${JSON.stringify(url)},{method:'POST',headers:{'Content-Type':'application/json','X-CSRFToken':token},body:JSON.stringify(${JSON.stringify(body)})});return {status:response.status,body:await response.json()}})()`)
}
try {
  a=await open();b=await open();c=await open()
  result.version=await a.call('Browser.getVersion')
  await a.login('Review_主管');await b.login('Review_甲');await c.login('Review_主管')
  await click(a,'管理');await until(()=>a.evaluate("!!document.querySelector('a[href=\"/management/members\"]')"))
  await a.evaluate("document.querySelector('a[href=\"/management/members\"]').focus()")
  await a.key('Enter','Enter',13)
  await until(()=>a.evaluate("!!document.querySelector('[aria-label=\"核对申请：Review_甲\"]')"))
  await choose(a)
  const oldReason='独立复验：仅针对原平台资料的旧审核草稿；补正后不得自动沿用。'
  await a.evaluate("document.getElementById('decision').focus()")
  await a.key('End','End',35);await a.key('Tab','Tab',9);await a.fill('reason',oldReason)
  await a.evaluate("window.nativeFetch=window.fetch;window.selectionPosts=[];window.fetch=async(...args)=>{const response=await window.nativeFetch(...args);if(String(args[0]).endsWith('/2/review'))window.selectionPosts.push({status:response.status,body:await response.clone().json(),request:JSON.parse(args[1].body)});return response}")
  blocker=spawn(python,[path.resolve('scripts/verify_review_fix.py'),'--hold-lock',workspace],{windowsHide:true,stdio:'ignore'})
  await until(()=>fileExists(path.join(workspace,'fix-lock-ready')))
  await click(a,'保存审核结果')
  await until(()=>a.evaluate("window.selectionPosts.length===1&&document.getElementById('review-feedback')?.innerText.includes('数据库忙')"))
  result.firstAttempt=await a.evaluate('window.selectionPosts[0]')
  expect(result.firstAttempt.status===503&&result.firstAttempt.request.expected_version===1,'原触发非真实503/v1')
  writeFileSync(path.join(workspace,'fix-lock-release'),'release','utf8')
  await new Promise(resolve=>{if(blocker.exitCode!==null)resolve();else blocker.once('exit',resolve)})
  // 当前确定拒绝会隐藏旧列表；先经修复的重核入口恢复同一v1草稿与可用列表。
  await click(a,'核对目标当前申请、资格和资料')
  await until(()=>a.evaluate("!!document.getElementById('reason')&&!!document.querySelector('[aria-label=\"核对申请：Review_甲\"]')"))
  result.recoveredV1=await a.evaluate("({decision:document.getElementById('decision').value,reason:document.getElementById('reason').value,feedback:document.getElementById('review-feedback').innerText})")
  expect(result.recoveredV1.reason===oldReason&&result.recoveredV1.feedback.includes('尚未保存'),'原修复恢复未通过')
  result.otherReview=await post(c,'/api/management/members/applications/2/review',{decision:'rejected',expected_version:1,reason:'独立另一会话真实审核：请本人补正平台和课题组。'})
  expect(result.otherReview.status===200&&result.otherReview.body.data.application.version===2,'另一合法审核未完成')
  await click(b,'成员资格');await until(()=>b.evaluate("document.querySelector('.status-tag')?.textContent==='未通过'"))
  await b.fill('platform_account','IndependentCorrectedPlatform14')
  await b.fill('research_group','独立真实补正后的新课题组')
  await click(b,'补正后重新提交')
  await until(()=>b.evaluate("document.querySelector('.status-tag')?.textContent==='待审核'"))
  result.afterCorrection=await c.evaluate("fetch('/api/management/members/applications/2').then(r=>r.json()).then(r=>r.data)")
  expect(result.afterCorrection.application.version===3&&result.afterCorrection.application.status==='pending','真实补正未生成pending/v3')
  // 走列表的同一个“核对申请”按钮，不使用已有受保护的retry入口。
  await choose(a)
  result.reselected=await a.evaluate("({decision:document.getElementById('decision').value,reason:document.getElementById('reason')?.value,text:document.querySelector('.review-panel').innerText,feedback:document.getElementById('review-feedback').innerText,posts:window.selectionPosts.length})")
  expect(result.reselected.text.includes('版本 3')&&result.reselected.text.includes('IndependentCorrectedPlatform14'),'未读取当前新版内容')
  expect(result.reselected.reason===oldReason&&result.reselected.decision==='rejected','未复现旧草稿保留')
  await a.screenshot('old-draft-on-new-version')
  // 显式点击保存，验证UI确实将旧决定绑定到新版；不是自动POST。
  await click(a,'保存审核结果')
  await until(()=>a.evaluate("window.selectionPosts.length===2&&document.getElementById('review-feedback')?.innerText.includes('审核已保存：未通过')"))
  result.lastAttempt=await a.evaluate('window.selectionPosts.at(-1)')
  expect(result.lastAttempt.status===200&&result.lastAttempt.request.expected_version===3&&result.lastAttempt.request.reason===oldReason,'未形成旧草稿/新版本提交')
  result.saved=await c.evaluate("fetch('/api/management/members/applications/2').then(r=>r.json()).then(r=>r.data)")
  expect(result.saved.application.version===4&&result.saved.application.reason===oldReason,'数据库结果未与请求一致')
  await a.screenshot('old-draft-saved-as-v4')
  result.outcome='confirmed-new-finding'
  result.simulation='仅写锁为隔离故障；注册/CLI/审核/本人补正/重新选择/保存均真实产品路径；没有状态fixture或模拟BUSY响应。'
  result.automatic_replay=false
  await writeFile(path.join(output,'result.json'),JSON.stringify(result,null,2)+'\n','utf8')
  console.log('确认：列表再次选择同一账号，把旧v1草稿保留到真实补正后的v3；手动保存发送v3并落库v4。非产品通过。')
} catch(error) {
  if(a)await a.screenshot('failure')
  await writeFile(path.join(output,'failure.json'),JSON.stringify({error:error.message,result},null,2)+'\n','utf8')
  throw error
} finally {if(blocker?.exitCode===null)blocker.kill();for(const browser of [a,b,c])if(browser)await browser.close()}

// 拼接既有Edge helper，在忽略目录运行；随机口令仅来自进程环境。
const signal = process.env.MEMBERSHIP_FEEDBACK_SIGNAL
const checks = []
let browser, version
async function observe(label) {
  const value = await browser.evaluate(`(async()=>{const response=await fetch('/api/me/membership-application');return {
    text:document.body.innerText,path:location.pathname,title:document.getElementById('application-result')?.textContent,
    notices:[...document.querySelectorAll('main [role=status]')].map(e=>e.textContent),
    errors:[...document.querySelectorAll('main [role=alert]')].map(e=>e.textContent),
    identity:document.querySelector('.nav-identity')?.textContent,marker:window.feedbackSameComponent,
    posts:window.feedbackPosts,cache:response.headers.get('Cache-Control'),api:(await response.json()).data}})()`)
  checks.push({label,...value})
  await writeFile(path.join(output,'observations.json'),JSON.stringify({version,checks},null,2)+'\n')
  return value
}
async function fixture(step, membership, status) {
  await writeFile(signal+'-'+step+'.ready','ready')
  await until(async()=>{try{return(await readFile(signal+'-'+step+'.done','utf8'))==='done'}catch{return false}})
  await browser.evaluate("window.dispatchEvent(new Event('focus'))")
  await until(()=>browser.evaluate(`document.getElementById('application-result')?.textContent.includes(${JSON.stringify(membership==='active'?'当前成员资格有效':membership==='revoked'?'成员资格已撤销':'尚未获得成员资格')}) && document.querySelector('.status-tag')?.textContent===${JSON.stringify(status==='approved'?'通过':'未通过')}`))
  const value=await observe('fixture-'+step+'-'+membership+'/'+status)
  expect(value.marker==='同页保持挂载'&&value.path==='/membership','组件被刷新或路径改变')
  expect(value.api.account.membership_status===membership&&value.api.application.status===status,'API与前置不一致')
  await browser.screenshot('state-'+step+'-'+membership+'-'+status)
  expect(!value.text.includes('本人申请已保存，待管理员人工核对；尚未授予成员资格。'),'旧pending成功提示与新结果同时显示')
  expect(!value.text.includes('已核对当前保存内容，请查看本人的最新申请和状态后决定下一步。'),'上轮核对提示跨状态残留')
  return value
}
try {
  browser=await open();version=await browser.call('Browser.getVersion')
  await browser.login('Apply_新')
  await browser.evaluate(`window.feedbackSameComponent='同页保持挂载';window.feedbackPosts=0;window.feedbackFetch=window.fetch;
    window.fetch=async(...args)=>{const r=await window.feedbackFetch(...args);if(args[0]==='/api/me/membership-application'&&args[1]?.method==='POST')window.feedbackPosts++;return r}`)
  await browser.fill('platform_account','Feedback_Fixture_X');await browser.fill('research_group','虚构反馈组')
  await browser.click('提交成员资格申请')
  await until(()=>browser.evaluate("document.body.innerText.includes('本人申请已保存，待管理员人工核对；尚未授予成员资格。')"))
  const pending=await observe('首次真实提交pending成功提示可见')
  expect(pending.api.account.membership_status==='none'&&pending.api.application.status==='pending'&&pending.posts===1,'首次申请不符')
  await browser.screenshot('pending-feedback-visible')
  await fixture(1,'active','approved')
  await fixture(2,'revoked','approved')
  expect(await browser.evaluate("!!document.getElementById('platform_account')"),'撤销后无原账号重申入口')
  // 实际重申落库后只向应用丢弃响应；不改变产品发送/审核逻辑。
  await browser.evaluate(`window.feedbackCurrentFetch=window.fetch;window.loseSubmission=true;
    window.fetch=async(...args)=>{const r=await window.feedbackCurrentFetch(...args);if(args[0]==='/api/me/membership-application'&&args[1]?.method==='POST'&&window.loseSubmission){window.loseSubmission=false;throw new TypeError('fixture response withheld')}return r}`)
  await browser.click('提交原账号重新申请')
  await until(()=>browser.evaluate("document.body.innerText.includes('暂未确认提交结果')"))
  const unknown=await observe('重申响应不明保留核对提示')
  expect(unknown.posts===2&&unknown.errors.some(e=>e.includes('暂未确认')),'结果不明未反馈或重放')
  await browser.screenshot('unknown-feedback-visible')
  await browser.click('核对本人当前申请')
  await until(()=>browser.evaluate("document.body.innerText.includes('已核对当前保存内容')"))
  const checked=await observe('手动GET后本轮核对提示可见')
  expect(checked.api.account.membership_status==='revoked'&&checked.api.application.status==='pending'&&checked.posts===2,'GET核对不符')
  await fixture(3,'revoked','rejected')
  expect(await browser.evaluate("document.querySelector('[data-application=reason]').textContent.includes('请补正')"),'未通过原因丢失')
  await browser.fill('research_group','补正后的虚构反馈组');await browser.click('提交原账号重新申请')
  await until(()=>browser.evaluate("document.body.innerText.includes('本人申请已保存')"))
  const corrected=await observe('补正真实保存后新成功提示可见')
  expect(corrected.posts===3&&corrected.api.application.reason===null,'补正旧原因未清或重放')
  await fixture(4,'active','approved')
  expect(await browser.evaluate("!document.getElementById('platform_account')"),'active仍有申请表单')
  // 另一个合法本人账号，覆盖pending直接变为rejected。
  await browser.logout();await browser.login('Apply_开发')
  await browser.evaluate("window.feedbackSameComponent='同页保持挂载'")
  await browser.fill('platform_account','Feedback_Another_X');await browser.fill('research_group','虚构另一个组')
  await browser.click('提交成员资格申请')
  await until(()=>browser.evaluate("document.body.innerText.includes('本人申请已保存')"))
  await fixture(5,'none','rejected')
  // 真正读取失败要可重试；恢复后普通输入保留，不残留错误或旧成功提示。
  await browser.fill('research_group','待保存的普通输入')
  await browser.evaluate(`window.feedbackBeforeFailure=window.fetch;window.fetch=async(...args)=>{
    if(args[0]==='/api/me/membership-application'&&args[1]?.method!=='POST')throw new TypeError('fixture read failed');return window.feedbackBeforeFailure(...args)};
    window.dispatchEvent(new Event('focus'))`)
  await until(()=>browser.evaluate("document.body.innerText.includes('未能读取本人当前申请')"))
  expect(await browser.evaluate("!document.body.innerText.includes('尚未申请')&&!document.body.innerText.includes('本人申请已保存')"),'失败误报空或残留成功')
  await browser.screenshot('read-error-visible')
  await browser.evaluate('window.fetch=window.feedbackBeforeFailure')
  await browser.click('核对本人当前申请');await browser.ready()
  const recovered=await observe('读取失败后恢复，普通输入保留')
  expect(recovered.errors.length===0&&await browser.evaluate("document.getElementById('research_group').value==='待保存的普通输入'"),'恢复错误或普通草稿异常')
  const safety=await browser.evaluate('({storage:localStorage.length+sessionStorage.length,width:innerWidth,height:innerHeight,ratio:devicePixelRatio})')
  expect(safety.storage===0&&safety.width===1280&&safety.height===720&&safety.ratio===1,'敏感存储或视口边界错误')
  await writeFile(path.join(output,'result.json'),JSON.stringify({version,checks,safety,passed:true,fixture_only:true,independent_review:false,human_acceptance:null},null,2)+'\n')
  console.log(JSON.stringify({checks:checks.length,passed:true,safety}))
} catch(error) {
  if(browser){await browser.screenshot('failure');await writeFile(path.join(output,'failure.json'),JSON.stringify({error:error.message,version,checks,page:await browser.evaluate('({path:location.pathname,text:document.body.innerText})'),passed:false},null,2)+'\n')}
  throw error
} finally {if(browser)await browser.close()}

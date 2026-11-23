// Independent follow-up to the original round-01 trigger; uses its reviewed CDP helper.
const localSignal = process.env.S13_REVIEW_SIGNAL
let browser
try {
  browser=await open()
  const version=await browser.call('Browser.getVersion')
  await browser.login('Apply_新')
  await browser.evaluate("window.s13RecheckRoot=document.querySelector('main header');window.s13RecheckField=document.getElementById('application-result')")
  await browser.fill('platform_account','Review_Feedback_X')
  await browser.fill('research_group','独立复验虚构课题组')
  await browser.click('提交成员资格申请')
  await until(()=>browser.evaluate("document.body.innerText.includes('本人申请已保存') && document.querySelector('.status-tag')?.textContent==='待审核'"))
  const pending=await browser.evaluate("({text:document.body.innerText,path:location.pathname})")
  await writeFile(localSignal+'.ready','ready')
  await until(async()=>{try{return(await readFile(localSignal+'.done','utf8'))==='done'}catch{return false}})
  await browser.evaluate("window.dispatchEvent(new Event('focus'))")
  await until(()=>browser.evaluate("document.getElementById('application-result')?.textContent==='当前成员资格有效'"))
  const observed=await browser.evaluate("(async()=>{const r=await fetch('/api/me/membership-application');return {text:document.body.innerText,api:(await r.json()).data,path:location.pathname,sameComponentRoot:window.s13RecheckRoot===document.querySelector('main header')}})()")
  expect(pending.text.includes('尚未授予成员资格'),'首次成功提示未显示')
  expect(observed.sameComponentRoot&&observed.path==='/membership','发生组件替换或离开P04')
  expect(observed.api.account.membership_status==='active'&&observed.api.application.status==='approved','当前API错误')
  expect(!observed.text.includes('尚未授予成员资格')&&!observed.text.includes('本人申请已保存'),'旧资格提示仍残留')
  await browser.screenshot('original-trigger-fixed')
  await writeFile(path.join(output,'result.json'),JSON.stringify({version,pending,observed,findings:[{stale_success_notice:false,actual_membership:'active',actual_application:'approved',sameComponentRoot:observed.sameComponentRoot,conclusion:'原问题复验通过'}],passed:true,fixture_only:true,conclusion:'原同页focus触发通过，旧提示不再残留'},null,2)+'\n')
  console.log(JSON.stringify({passed:true,sameComponentRoot:observed.sameComponentRoot,status:'active/approved',staleNotice:false}))
} finally {if(browser)await browser.close()}

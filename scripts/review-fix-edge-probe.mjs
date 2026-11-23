// 由verify_review_fix.py接上已有Edge/CDP工具；只使用隔离库和原业务接口。
const [,,workspace,python] = process.argv.slice(2)
const { existsSync: fileExists, writeFileSync } = await import('node:fs')
let a,b,blocker
const result={checks:[],scenarios:[],independent_recheck:false,human_acceptance:null}
async function click(browser,text){await browser.evaluate(`[...document.querySelectorAll('a,button')].find(e=>e.textContent.trim()===${JSON.stringify(text)}).focus()`);await browser.key('Enter','Enter',13)}
async function choose(browser,name){await until(()=>browser.evaluate(`!!document.querySelector('[aria-label="核对申请：${name}"]')`));await browser.evaluate(`document.querySelector('[aria-label="核对申请：${name}"]').focus()`);await browser.key('Enter','Enter',13);await until(()=>browser.evaluate(`document.querySelector('[data-review=login]')?.textContent.includes(${JSON.stringify(name)})`))}
async function rejectDraft(text){await a.evaluate("document.getElementById('decision').focus()");await a.key('End','End',35);await a.key('Tab','Tab',9);await a.fill('reason',text)}
async function post(browser,url,body){return browser.evaluate(`(async()=>{const token=(await(await fetch('/api/auth/csrf')).json()).data.csrf_token;const response=await fetch(${JSON.stringify(url)},{method:'POST',headers:{'Content-Type':'application/json','X-CSRFToken':token},body:JSON.stringify(${JSON.stringify(body)})});return {status:response.status,body:await response.json()}})()`)}
async function retry(){await click(a,'核对目标当前申请、资格和资料');await until(()=>a.evaluate("!!document.getElementById('decision') && !document.querySelector('fieldset').disabled"))}
try{
  a=await open();b=await open()
  result.version=await a.call('Browser.getVersion')
  await a.login('Review_主管');await b.login('Review_甲')
  await click(a,'管理');await until(()=>a.evaluate("!!document.querySelector('a[href=\"/management/members\"]')"))
  result.homeNav=await a.evaluate("[...document.querySelectorAll('aside a.selected')].map(e=>e.textContent)")
  await a.evaluate("document.querySelector('a[href=\"/management/members\"]').focus()");await a.key('Enter','Enter',13)
  await choose(a,'Review_甲')
  await a.evaluate("window.fixUnhandled=[];window.addEventListener('unhandledrejection',event=>window.fixUnhandled.push(String(event.reason)));window.nativeFetch=window.fetch;window.reviewResponses=[];window.fetch=async(...args)=>{const response=await window.nativeFetch(...args);if(String(args[0]).endsWith('/review'))window.reviewResponses.push({status:response.status,body:await response.clone().json(),request:JSON.parse(args[1].body)});return response}")
  result.membersNav=await a.evaluate("[...document.querySelectorAll('aside a.selected')].map(e=>e.textContent)")
  expect(result.homeNav.join()==='管理'&&result.membersNav.join()==='管理','P09/P10管理高亮不符')
  await a.screenshot('management-navigation')
  const reason='明确虚构原因：请补正平台对应关系。503未保存后应保留，不能当成已审核结果。'
  await rejectDraft(reason)
  blocker=spawn(python,[path.resolve('scripts/verify_review_fix.py'),'--hold-lock',workspace],{windowsHide:true,stdio:'ignore'})
  await until(()=>fileExists(path.join(workspace,'fix-lock-ready')))
  await click(a,'保存审核结果')
  await until(()=>a.evaluate("window.reviewResponses.length===1&&document.getElementById('review-feedback')?.innerText.includes('数据库忙')"))
  result.busy=await a.evaluate("({responses:window.reviewResponses,formVisible:!!document.getElementById('decision'),targetVisible:!!document.querySelector('[data-review=login]')})")
  expect(result.busy.responses[0].status===503&&result.busy.responses[0].body.code==='DATABASE_BUSY','没有真实503')
  // 持锁进程不改业务，释放后独立第三连接核对快照由运行器/接口进一步核对。
  writeFileSync(path.join(workspace,'fix-lock-release'),'release','utf8')
  await new Promise(resolve=>{if(blocker.exitCode!==null)resolve();else blocker.once('exit',resolve)})
  await retry()
  result.recovered=await a.evaluate("({decision:document.getElementById('decision').value,reason:document.getElementById('reason')?.value,text:document.getElementById('review-feedback').innerText,target:document.querySelector('[data-review=login]').textContent,posts:window.reviewResponses.length})")
  expect(result.recovered.reason===reason&&result.recovered.decision==='rejected'&&result.recovered.posts===1,'核对丢草稿或自动重放')
  expect(result.recovered.text.includes('尚未保存'),'草稿未与保存结果区分')
  const current=await a.evaluate("fetch('/api/management/members/applications/2').then(r=>r.json()).then(r=>r.data)")
  expect(current.application.status==='pending'&&current.application.version===1&&current.application.reason===null&&current.verified_profile===null,'503恢复竟已落库')
  await a.screenshot('busy-recovered-unsubmitted-reason')
  await click(a,'保存审核结果');await until(()=>a.evaluate("document.getElementById('review-feedback')?.innerText.includes('审核已保存：未通过')"))
  result.explicitSubmit=await a.evaluate("({posts:window.reviewResponses.length,last:window.reviewResponses.at(-1)})")
  expect(result.explicitSubmit.posts===2&&result.explicitSubmit.last.request.expected_version===1,'恢复后手动提交版本不符')
  await click(b,'成员资格');await until(()=>b.evaluate("document.querySelector('[data-application=reason]')?.textContent.includes('503未保存后')"))
  result.checks.push('真实写锁超过5秒→503→只GET重核当前权限/同一pending版本→完整恢复未保存原因→手动第二次POST才真实拒绝，申请人原账号读到原因')
  // 确定拒绝的受控前端故障仅测试恢复；正常业务保持原API。版本变化用另一合法管理请求真实审核产生。
  await choose(a,'Review_乙');await rejectDraft('旧版本上尚未保存的草稿原因')
  await a.evaluate("window.fetch=async(...args)=>{if(String(args[0]).endsWith('/3/review'))return new Response(JSON.stringify({ok:false,code:'DATABASE_BUSY',message:'受控确定拒绝',field_errors:{}}),{status:503,headers:{'Content-Type':'application/json'}});return window.nativeFetch(...args)}")
  await click(a,'保存审核结果');await until(()=>a.evaluate("document.body.innerText.includes('受控确定拒绝')"))
  await a.evaluate('window.fetch=window.nativeFetch')
  const changed=await post(a,'/api/management/members/applications/3/review',{decision:'rejected',expected_version:1,reason:'另一合法审核实际保存的原因'})
  expect(changed.status===200,'真实推进版本失败')
  await click(a,'核对目标当前申请、资格和资料')
  await until(()=>a.evaluate("document.body.innerText.includes('此前未保存的审核草稿已清除')"))
  expect(await a.evaluate("!document.getElementById('decision') && document.querySelector('.review-panel').innerText.includes('另一合法审核实际保存的原因') && !document.querySelector('.review-panel').innerText.includes('旧版本上尚未保存的草稿原因')"),'旧草稿覆盖新审核状态')
  result.checks.push('前端确定拒绝模拟后由真实审核推进版本/状态，重核展示实际保存原因，不把旧草稿套在已处理申请')
  // 真正生命周期暂停仍清草稿；普通非busy核实无未捕获异常。
  await choose(a,'Review_长资料');await rejectDraft('切走前敏感草稿应清除')
  await a.evaluate("window.dispatchEvent(new Event('pagehide'));window.dispatchEvent(new Event('pageshow'))")
  await until(()=>a.evaluate("!!document.getElementById('decision') && !document.querySelector('fieldset').disabled"))
  expect(await a.evaluate("document.getElementById('decision').value===''&&!document.getElementById('reason')"),'真正切走后草稿仍回填')
  for(let i=0;i<2;i++){await click(a,'核对最新列表及所选申请');await until(()=>a.evaluate("!!document.getElementById('decision') && !document.querySelector('fieldset').disabled"))}
  result.unhandled=await a.evaluate('window.fixUnhandled')
  expect(result.unhandled.length===0,'出现未处理异常')
  // 有效管理者先真实审核通过普通admin候选，角色/降级仅受控fixture，非任免业务。
  await choose(a,'Review_普通管理员')
  expect((await post(a,'/api/management/members/applications/5/review',{decision:'approved',expected_version:1,reason:''})).status===200,'准备普通admin真实获资格失败')
  const {execFileSync}=await import('node:child_process')
  execFileSync(python,[path.resolve('scripts/verify_review_runtime.py'),'--workspace',workspace,'--fixture','promote'],{windowsHide:true,stdio:'pipe',env:process.env})
  await a.call('Page.navigate',{url:base+'/account'});await until(()=>a.evaluate("!!document.querySelector('[data-account=email]')"));await a.logout();await a.login('Review_普通管理员')
  await a.call('Page.navigate',{url:base+'/management/members'});await choose(a,'Review_长资料');await rejectDraft('失权后不能恢复此原因')
  await a.evaluate("window.nativeFetch=window.fetch;window.fetch=async(...args)=>{if(String(args[0]).endsWith('/4/review'))return new Response(JSON.stringify({ok:false,code:'DATABASE_BUSY',message:'受控确定拒绝',field_errors:{}}),{status:503,headers:{'Content-Type':'application/json'}});return window.nativeFetch(...args)}")
  await click(a,'保存审核结果');await until(()=>a.evaluate("document.body.innerText.includes('受控确定拒绝')"))
  await a.evaluate('window.fetch=window.nativeFetch')
  execFileSync(python,[path.resolve('scripts/verify_review_runtime.py'),'--workspace',workspace,'--fixture','demote'],{windowsHide:true,stdio:'pipe',env:process.env})
  await click(a,'核对目标当前申请、资格和资料')
  await until(()=>a.evaluate("location.pathname==='/login'&&document.querySelector('dialog')?.open"))
  expect(await a.evaluate("!document.getElementById('reason') && !document.querySelector('[data-review=login]')&&!document.querySelector('a[href=\"/management\"]')"),'失权后内容回填')
  expect((await a.evaluate("fetch('/api/management/members/applications/4').then(r=>r.status)"))===403,'降级旧会话仍获授权')
  result.checks.push('非busy真实身份清空顺序无未处理异常；生命周期切走清草稿；隔离降级fixture后重核清管理内容且原Cookie403')
  await a.screenshot('recheck-after-permission-loss')
  result.outcome='passed'
  await writeFile(path.join(output,'result.json'),JSON.stringify(result,null,2)+'\n','utf8')
  console.log('三项首轮原触发及恢复边界Edge通过；真实503与另行模拟故障分别标注。')
}catch(error){if(a)await a.screenshot('failure');await writeFile(path.join(output,'failure.json'),JSON.stringify({error:error.message,result},null,2)+'\n','utf8');throw error}
finally{if(blocker?.exitCode===null)blocker.kill();if(a)await a.close();if(b)await b.close()}

// 2.5稳定Edge/CDP：真实本人更新、共享、冲突、原ID未知、晚响应和持久化。
import { readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { open, until, expect } from './usage_registration_edge_helpers.mjs'
const [base, output, workspace, python, restart] = process.argv.slice(2)
if (!path.resolve(workspace).startsWith(path.resolve('.analysis/review-isolated-')) || !process.env.UPDATE_TEST_PASSWORD) throw new Error('只允许2.5虚构隔离副本')
const password = process.env.UPDATE_TEST_PASSWORD
const targets = JSON.parse(await readFile(path.join(workspace,'update-targets.json'),'utf8'))
const browsers=[], checks=[], ended=[], opens=[]
const save = (name,value) => writeFile(path.join(output,name+'.json'),JSON.stringify(value,null,2)+'\n')
async function browser(label){const b=await open(base,path.join(output,label));browsers.push(b);return b}
async function ready(b){await until(()=>b.evaluate("!!document.querySelector('.shared-plans') && !document.documentElement.classList.contains('identity-unverified')"))}
async function detail(b,index){await b.navigate(`/servers/${targets[index].id}`);await ready(b)}
async function data(b,index){const r=await b.api(`/api/servers/${targets[index].id}`);expect(r.status===200 && r.cache==='no-store','有效读取/no-store');return r.body.data}
async function patch(b,rid,body){return b.evaluate(`(async()=>{const csrf=(await(await fetch('/api/auth/csrf')).json()).data.csrf_token;const r=await fetch('/api/registrations/${rid}',{method:'PATCH',headers:{'Content-Type':'application/json','X-CSRFToken':csrf},body:JSON.stringify(${JSON.stringify(body)}),cache:'no-store'});return{status:r.status,body:await r.json()}})()`)}
async function create(b,index,at=false){
  await detail(b,index)
  if(at)await b.evaluate("{let i=document.getElementById('expected_end_at');i.value='2090-01-02T20:00';i.dispatchEvent(new Event('input',{bubbles:true}))}")
  else{await b.evaluate("document.querySelector('input[value=unknown]').focus()");await b.key(' ','Space',32)}
  await b.clickText('保存本人使用登记');await until(()=>b.evaluate("!!document.getElementById('save-update') && !document.getElementById('save-update').disabled"))
  return(await data(b,index)).registration
}
async function draft(b,kind,date,note){
  await b.evaluate(`document.getElementById(${JSON.stringify(kind==='at'?'update-at':'update-unknown')}).focus()`);await b.key(' ','Space',32)
  if(kind==='at')await b.evaluate(`{let i=document.getElementById('update-date');i.value=${JSON.stringify(date)};i.dispatchEvent(new Event('input',{bubbles:true}))}`)
  await b.fill('update-note',note)
}
async function submit(b){await b.clickText('保存本人计划更新');await until(()=>b.evaluate("!document.getElementById('update-feedback').innerText.includes('正在核对或保存') && !!document.querySelector('.shared-plans')"))}
async function finish(b,index){
  await detail(b,index);await b.clickText('结束本人登记');await until(()=>b.evaluate("!!document.querySelector('dialog[open]')"));await b.clickText('确认结束本人登记')
  await until(()=>b.evaluate("document.getElementById('end-feedback')?.innerText.includes('原记录保留') && !!document.querySelector('.shared-plans')"))
}
try{
  const owner=await browser('owner');const version=await owner.call('Browser.getVersion');await owner.login('Review_甲',password)
  if(restart){
    const old=JSON.parse(await readFile(path.join(output,'result.json'),'utf8'))
    for(const r of old.ended){const got=(await owner.api(`/api/registrations/${r.id}`)).body.data.registration;expect(JSON.stringify(got)===JSON.stringify(r),'重启后原终态/计划/version/时间完全保持')}
    for(const r of old.open){const got=(await owner.api(`/api/registrations/${r.id}`)).body.data.registration;expect(JSON.stringify(got)===JSON.stringify(r),'重启后未结束计划保持')}
    await detail(owner,0);await owner.screenshot('restart-current');await save('restart',{passed:true,version});
  }else{
    const owner2=await browser('second'),other=await browser('other'),viewer=await browser('viewer'),head=await browser('head')
    await owner2.login('Review_甲',password);await other.login('Review_乙',password);await viewer.login('Review_长资料',password);await head.login('Review_主管',password)
    await owner.call('Emulation.setTimezoneOverride',{timezoneId:'America/Los_Angeles'})
    const r=await create(owner,0,true),o=await create(other,0);await detail(owner2,0)
    const long='虚构延期说明 <script>window.badUpdate=true</script> '+ '完整说明测试 '.repeat(40)
    await draft(owner,'at','2090-01-02T21:00','');await submit(owner)
    expect(await owner.evaluate("document.getElementById('update-note-error') && document.activeElement.id==='update-note'"),'延期说明必填且焦点关联')
    expect((await data(owner,0)).registration.version===1,'字段拒绝不改保存值')
    await owner.fill('update-note',long);await submit(owner)
    expect((await data(owner,0)).registration.version===2,'延期保存一次')
    expect(await owner.evaluate("!window.badUpdate && document.querySelector('.saved-registration').innerText.includes('<script>window.badUpdate=true</script>')"),'说明完整转义')
    for(const width of [1280,1440,900,640]){
      await owner.call('Emulation.setDeviceMetricsOverride',{width,height:720,deviceScaleFactor:1,mobile:false})
      expect(await owner.evaluate('document.documentElement.scrollWidth<=innerWidth && devicePixelRatio===1'),'完整页面无横向溢出')
      await owner.evaluate("document.getElementById('update-note').focus()")
      expect(await owner.evaluate("getComputedStyle(document.activeElement).outlineWidth==='2px'"),'可见焦点')
      await owner.key('Tab','Tab',9);expect(await owner.evaluate("document.activeElement.id==='save-update'"),'Tab到保存操作')
      await owner.screenshot('update-'+width)
    }
    await owner.call('Emulation.setDeviceMetricsOverride',{width:1280,height:720,deviceScaleFactor:1,mobile:false})
    await draft(owner,'at','2090-01-02T18:00','');await submit(owner)
    expect((await data(owner,0)).registration.version===3,'提前不强制说明')
    await draft(owner2,'at','2090-01-02T19:00','');await submit(owner2)
    expect(await owner2.evaluate("document.getElementById('update-feedback').innerText.includes('本次未保存') && !![...document.querySelectorAll('button')].find(b=>b.textContent==='刷新最新计划后手动修改')"),'旧页先报版本冲突')
    expect((await data(owner,0)).registration.version===3,'旧页不覆盖版本')
    await owner2.clickText('刷新最新计划后手动修改');await ready(owner2)
    await draft(owner2,'at','2090-01-02T19:00','');await submit(owner2)
    expect(await owner2.evaluate("!!document.getElementById('update-note-error')"),'刷新后新原预计18至19须说明')
    await owner2.fill('update-note','新版本延长到19点');await submit(owner2)
    await owner.clickText('核对已保存结果');await ready(owner)
    await draft(owner,'unknown','','本次无法预计');await submit(owner)
    expect((await data(owner,0)).registration.estimate_kind==='unknown','具体转unknown按规则保存')
    await draft(owner,'at','2090-01-02T19:00','');await submit(owner)
    const latest=(await data(owner,0)).registration;expect(latest.version===6 && latest.change_note==='','unknown转未来不强制')
    await detail(viewer,0);const shared=(await data(viewer,0)).plans.find(x=>x.id===r.id)
    expect(shared.updated_at===latest.updated_at && shared.expected_end_at===latest.expected_end_at && shared.change_note===latest.change_note,'本人/共享计划时间一致')
    expect(await viewer.evaluate("localStorage.length===0 && sessionStorage.length===0"),'不写持久存储')
    await viewer.screenshot('shared-updated')
    // 当前所有权、管理员不得代改及CSRF。
    for(const actor of [other,head])expect((await patch(actor,r.id,{estimate_kind:'unknown',expected_version:6,change_note:'伪造'})).status===403,'其他成员/head无代改权')
    const csrf=await owner.evaluate(`(async()=>{const r=await fetch('/api/registrations/${r.id}',{method:'PATCH',headers:{'Content-Type':'application/json'},body:'{}'});return(await r.json()).code})()`)
    expect(csrf==='CSRF_INVALID','更新缺CSRF拒绝')
    await finish(owner,0);const terminal=(await owner.api(`/api/registrations/${r.id}`)).body.data.registration;ended.push(terminal)
    expect(terminal.version===7 && terminal.expected_end_at===latest.expected_end_at,'真实更新后结束保留计划')
    const n=await create(owner,0);opens.push(n)
    expect((await patch(owner2,r.id,{estimate_kind:'unknown',expected_version:6,change_note:'旧请求'})).body.code==='REGISTRATION_ENDED','真实结束后旧更新拒绝')
    expect((await owner.api(`/api/registrations/${r.id}/end`,{})).body.code==='ALREADY_ENDED','旧结束只原条')
    expect(JSON.stringify((await data(owner,0)).registration)===JSON.stringify(n),'旧R不伤新N')
    checks.push('四种说明/空白拒绝/两个旧页先版本后说明/同页保存/共享读回/键盘长文时区/真实更新与结束及新旧ID')
    // 已提交响应丢失：明确未知，后续R结束/N新建不能当作某次PATCH的结果。
    const u=await create(owner,2)
    await owner.evaluate(`window.rawUpdate=window.fetch;window.patchCount=0;window.fetch=async(...args)=>{const r=await window.rawUpdate(...args);if(args[1]?.method==='PATCH'){window.patchCount++;throw new TypeError('虚构提交响应丢失')}return r}`)
    await draft(owner,'at','2090-01-02T22:00','');await submit(owner)
    expect(await owner.evaluate("document.body.innerText.includes('暂未确认提交结果') && !![...document.querySelectorAll('button')].find(b=>b.textContent==='按原登记编号核对更新结果')"),'未知原ID入口')
    await finish(owner2,2);const uEnded=(await owner2.api(`/api/registrations/${u.id}`)).body.data.registration;ended.push(uEnded)
    const un=(await owner2.api(`/api/servers/${targets[2].id}/registrations`,{estimate_kind:'unknown',expected_end_at:null})).body.data.registration;opens.push(un)
    await owner.evaluate('window.fetch=window.rawUpdate');await owner.clickText('按原登记编号核对更新结果')
    await until(()=>owner.evaluate("document.getElementById('update-feedback').innerText.includes('无法据此判定') && !!document.getElementById('save-update') && !document.getElementById('save-update').disabled"))
    expect(await owner.evaluate('window.patchCount===1'),'未知不自动重放')
    expect((await data(owner,2)).registration.id===un.id,'原ID核对不误伤新条');await owner.screenshot('unknown-original-and-new')
    checks.push('已提交丢响应→原ID只读核对；R已结束且新N存在，仍不推断未确认请求')
    // 真实短期新预计：到时仅派生提示，读/计时不写版本和时间。
    const due=await create(owner,3)
    const short=new Date(Date.now()+7000+8*3600000).toISOString().slice(0,19)
    await draft(owner,'at',short,'');await submit(owner);const beforeDue=(await data(owner,3)).registration
    expect(!await owner.evaluate("document.querySelector('.saved-registration').innerText.includes('已过预计时间')"),'新预计前无过期')
    await until(()=>owner.evaluate("document.querySelector('.saved-registration').innerText.includes('已过预计时间，待本人更新')"),'到时提示')
    expect(JSON.stringify((await data(owner,3)).registration)===JSON.stringify(beforeDue),'计时/只读不写更新时间')
    await owner.screenshot('updated-overdue');opens.push(beforeDue)
    // 真实撤销先清旧草稿/共享及晚响应；重申不恢复，真实重审后保持同一更新计划。
    await detail(other,0);await draft(other,'at','2090-01-02T23:00','虚构失权草稿')
    expect((await head.api(`/api/management/members/${o.account_id}/revoke`,{})).status===200,'真实撤销')
    await other.evaluate("window.dispatchEvent(new Event('focus'))")
    await until(()=>other.evaluate("location.pathname==='/login' && !!document.querySelector('dialog[open]')"))
    expect(await other.evaluate("!document.getElementById('update-note') && !document.querySelector('.shared-plans')"),'失权清共享/草稿')
    const denied=await patch(other,o.id,{estimate_kind:'unknown',expected_version:1,change_note:''});expect(denied.status===403 && !denied.body.data,'撤销更新零泄露')
    expect((await other.api('/api/me/membership-application',{platform_account:'ReviewPlatform_B',research_group:'虚构2.5重申',expected_version:2})).status===200,'真实重申')
    expect((await patch(other,o.id,{estimate_kind:'unknown',expected_version:1})).status===403,'重申不恢复更新权')
    expect((await head.api(`/api/management/members/applications/${o.account_id}/review`,{decision:'approved',expected_version:3,reason:''})).status===200,'真实重审')
    checks.push('真实短期更新到期不写状态/时间；当前权限/CSRF/归属；撤销旧页/重申拒绝/重审保持')
    opens.push((await other.api(`/api/registrations/${o.id}`)).body.data.registration)
    // 保存本人R/N供重启检查；other的条目由runtime第三连接核对，不能用owner读取冒充所有权。
    await save('result',{passed:true,version,checks,ended,open:opens.filter(x=>x.account_id===r.account_id),other:o,
      viewport:'1280x720@1,1440x720@1,900x720@1,640x720@1',real_mail_attempts:0,autodl_operations:0,human_acceptance:null})
  }
}catch(error){await save('failure',{error:error.message,checks,human_acceptance:null});for(const b of browsers)try{await b.screenshot('failure')}catch{};throw error}
finally{for(const b of browsers.reverse())await b.close()}

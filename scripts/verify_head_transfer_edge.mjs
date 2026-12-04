// 3.3稳定Edge：真实交接、原会话、旧P12/悬挂/晚响应/旧ack与实际焦点。
import { readFile,writeFile } from 'node:fs/promises'
import { spawnSync } from 'node:child_process'
import path from 'node:path'
import { open,until,expect,pause } from './usage_registration_edge_helpers.mjs'
const [base,output,workspace,python,mode]=process.argv.slice(2)
if(!path.resolve(workspace).startsWith(path.resolve('.analysis/review-isolated-')))throw new Error('只允许虚构副本')
const privateLogin=JSON.parse(await readFile(path.join(workspace,'private-login.json'),'utf8'))
const targets=JSON.parse(await readFile(path.join(workspace,'transfer-targets.json'),'utf8'))
const [H,B,N,L,U]=targets.accounts,sid=targets.servers[0].id,api='/api/management/administrators',transferApi='/api/management/head/transfer',browsers=[],checks=[]
const save=(name,value)=>writeFile(path.join(output,name+'.json'),JSON.stringify(value,null,2)+'\n')
async function browser(label){const b=await open(base,path.join(output,label));browsers.push(b);return b}
async function snapshot(name){
  const r=spawnSync(python,['scripts/verify_head_transfer_runtime.py','--workspace',workspace,'--snapshot-output',path.join(output,name+'.json')],{cwd:process.cwd(),encoding:'utf8',windowsHide:true})
  expect(r.status===0,'第三连接失败：'+r.stderr);return JSON.parse(await readFile(path.join(output,name+'.json'),'utf8'))
}
const ready=b=>until(()=>b.evaluate("document.getElementById('administration-feedback')?.innerText.includes('已核对')"))
async function page(b){await b.navigate('/management/administrators');await ready(b)}
async function spaPage(b){
  await b.evaluate("window.dispatchEvent(new Event('focus'))")
  await until(()=>b.evaluate("!!document.querySelector('a.navigation[href=\"/management\"]') && !document.querySelector('dialog[open]')"))
  await b.evaluate("document.querySelector('a.navigation[href=\"/management\"]').click()")
  await until(()=>b.evaluate("!!document.querySelector('a.management-card[href=\"/management/administrators\"]')"))
  await b.evaluate("document.querySelector('a.management-card[href=\"/management/administrators\"]').click()")
  await ready(b)
}
async function refresh(b){
  await b.evaluate("const e=document.getElementById('refresh-administration') || [...document.querySelectorAll('button')].find(e=>e.textContent==='核对当前身份和原账号状态');e.focus();e.click()")
  await ready(b)
}
async function choose(b,t,wait=true){
  await until(()=>b.evaluate(`!!document.querySelector('button[aria-label="选择角色目标：${t.login_name}"]')`))
  await b.evaluate(`(()=>{const e=document.querySelector('button[aria-label="选择角色目标：${t.login_name}"]');e.focus();e.click()})()`)
  if(wait)await until(()=>b.evaluate(`document.querySelector('[data-administration=target]')?.innerText.includes('ID ${t.account_id}')`))
}
async function ask(b,kind='transfer'){
  await b.clickText(kind==='transfer'?'移交唯一主管理员职责':kind==='appoint'?'任命为普通管理员':'降级为普通成员')
  await until(()=>b.evaluate("!!document.querySelector('dialog[open]')"))
}
async function confirm(b,kind='transfer'){await b.clickText(kind==='transfer'?'确认交接':kind==='appoint'?'确认任命':'确认降级')}
async function role(b,t,kind){
  const r=(await b.api(`${api}/${t.account_id}`)).body.data,x=r.target
  const result=await b.api(`${api}/${t.account_id}/${kind}`,{expected_head_version:r.head.version,expected_revocation_seq:x.revocation_seq,expected_demotion_seq:x.demotion_seq,expected_membership_status:x.membership_status,expected_management_role:x.management_role})
  expect(result.status===200,'真实任免失败：'+result.body.code);return result.body.data
}
async function transferBody(b,t){
  const r=(await b.api(`${api}/${t.account_id}`)).body.data,x=r.target
  return {account_id:t.account_id,expected_head_version:r.head.version,expected_revocation_seq:x.revocation_seq,expected_demotion_seq:x.demotion_seq,expected_membership_status:x.membership_status,expected_management_role:x.management_role}
}
async function transfer(b,t){const r=await b.api(transferApi,await transferBody(b,t));expect(r.status===200,'真实交接失败：'+r.body.code);return r.body.data}
async function record(name,value=true,extra={}){checks.push({name,passed:value,...extra});await save('progress',{checks});expect(value,name)}
async function hold(b,url,{outcome='success',before=false}={}){
  await b.evaluate(`window.raw33 ||= window.fetch;window.case33={posts:0,hits:0};window.fetch=async(...a)=>{
    const u=String(a[0]);if(u===${JSON.stringify(transferApi)}&&a[1]?.method==='POST')window.case33.posts++;
    const matched=u===${JSON.stringify(url)}&&++window.case33.hits===1;
    ${before?`if(matched)return new Promise((resolve,reject)=>{window.case33.release=async()=>{const r=await window.raw33(...a);${outcome==='error'?"reject(new TypeError('fictional late failure'))":'resolve(r)'}}});return window.raw33(...a);`:
    `const r=await window.raw33(...a);if(matched)return new Promise((resolve,reject)=>{window.case33.release=()=>${outcome==='error'?"reject(new TypeError('fictional late failure'))":'resolve(r)'}});return r;`}}`)
}
const restore=b=>b.evaluate('window.fetch=window.raw33')
async function focusLink(b){await b.evaluate("document.querySelector('a[href=\"/management/servers\"]').focus()");await b.key('Shift','ShiftLeft',16)}
const home=b=>until(()=>b.evaluate("location.pathname==='/management' && document.querySelector('main').innerText.includes('普通管理员')"))
try{
  const head=await browser('head-original');const version=await head.call('Browser.getVersion');await head.login(H.login_name,privateLogin.password)
  const next=await browser('target-original');await next.login(B.login_name,privateLogin.password)
  if(mode==='--preflight'){
    await page(head);expect((await next.api('/api/auth/context')).body.data.account.role==='member','本人副本尚未任命')
    const s=await snapshot('preflight-state');expect(s.head[0].account_id===H.account_id&&s.head[0].version===1,'初始唯一head')
    for(const label of ['head','target'])for(const kind of ['self','server_disabled','open']){
      const r=s.registrations.find(r=>r.id===targets.records[label][kind].id);expect(r.end_kind===(kind==='open'?null:kind),'双方三类记录前置')
    }
    await save('preflight',{passed:true,version,unappointed:true,untransferred:true,human_checks:[],human_acceptance:null})
  }else if(mode==='--restart'){
    expect(JSON.stringify(await snapshot('restart-state'))===JSON.stringify(JSON.parse(await readFile(path.join(output,'final-state.json'),'utf8'))),'重启完整保存事实保持')
    expect((await head.api('/api/auth/context')).body.data.account.role==='admin','重启原H仍admin')
    expect((await next.api('/api/auth/context')).body.data.account.role==='head','重启B最新唯一head')
    await head.navigate('/management/administrators');await home(head);await page(next)
    expect((await head.api(api)).status===403&&(await head.api('/api/management/servers')).status===200,'重启原H边界')
    await save('restart',{passed:true,version,latest_head_persistent:true})
  }else{
    const second=await browser('head-old-page');await second.login(H.login_name,privateLogin.password)
    await role(head,L,'appoint');await head.navigate('/management');await head.evaluate("document.querySelector('a[href=\"/management/administrators\"]').click()");await ready(head)
    await choose(head,L)
    await head.evaluate("window.raw33=window.fetch;window.cancelPosts33=0;window.fetch=(...a)=>{if(String(a[0])==='/api/management/head/transfer'&&a[1]?.method==='POST')window.cancelPosts33++;return window.raw33(...a)}")
    for(const width of [1280,1440,900,640]){
      await head.call('Emulation.setDeviceMetricsOverride',{width,height:720,deviceScaleFactor:1,mobile:false});await ask(head)
      expect(await head.evaluate("document.activeElement.id==='cancel-appointment' && document.querySelector('dialog[open]').innerText.includes('LongPlatform_') && document.querySelector('dialog[open]').innerText.includes('不能单方撤回') && document.querySelector('dialog[open]').innerText.includes('Review_主管') && !document.querySelector('dialog[open] input') && document.documentElement.scrollWidth<=innerWidth"),'双方长资料/新旧角色/焦点与局部滚动')
      await head.screenshot('confirmation-'+width);await head.key('Tab','Tab',9);expect(await head.evaluate("document.activeElement.id==='confirm-appointment'"),'Tab到确认')
      await head.key('Tab','Tab',9);expect(await head.evaluate("document.activeElement.id==='cancel-appointment'"),'Tab限制在dialog')
      await head.key('Escape','Escape',27);await until(()=>head.evaluate("!document.querySelector('dialog[open]') && document.activeElement.id==='ask-transfer'"))
    }
    await record('普通交接确认四种窗口键盘可达/取消零写',await head.evaluate('window.cancelPosts33===0'));await restore(head)
    await head.call('Emulation.setDeviceMetricsOverride',{width:1280,height:720,deviceScaleFactor:1,mobile:false})
    await refresh(head);await choose(head,B);await ask(head,'appoint');await confirm(head,'appoint')
    await until(()=>head.evaluate("document.getElementById('administration-feedback')?.innerText.includes('已任命为普通管理员')"))
    await next.navigate('/management/servers');expect((await next.api('/api/auth/context')).body.data.account.role==='admin','真实任命B原会话admin')
    const oldBody=await transferBody(head,B)
    await page(second);await hold(second,`${api}/${L.account_id}`);await choose(second,L,false);await until(()=>second.evaluate('!!window.case33.release'))
    const before=await snapshot('before-transfer');await ask(head);await confirm(head);await home(head)
    await until(()=>head.evaluate("document.getElementById('head-transfer-result')?.innerText.includes('已移交唯一主管理员职责')"))
    await record('当前明确交接关闭后焦点到许可P09结果操作',await head.evaluate("document.activeElement.id==='head-transfer-result-close'"))
    const after=await snapshot('after-transfer'),expected=structuredClone(before);expected.head[0].account_id=B.account_id;expected.head[0].version++
    await record('明确交接仅归属及版本改变',JSON.stringify(after)===JSON.stringify(expected))
    await record('原H直接到P09仍admin/无P01提醒/保留许可入口',await head.evaluate("!document.querySelector('dialog[open]') && !document.querySelector('a[href=\"/management/administrators\"]') && !!document.querySelector('a[href=\"/management/members\"]') && !!document.querySelector('a[href=\"/management/servers\"]')"))
    await second.evaluate("window.dispatchEvent(new Event('focus'))");await home(second);await focusLink(second);await second.evaluate('window.case33.release()');await pause(160)
    await record('旧P12候选晚响应不回填/不夺焦点',await second.evaluate("!document.querySelector('table') && document.activeElement.getAttribute('href')==='/management/servers'"));await restore(second)
    await next.evaluate("window.dispatchEvent(new Event('focus'))");await page(next);await role(next,U,'appoint');await role(next,U,'demote')
    await record('B原会话取得P12并实际任命降级',(await next.api('/api/auth/context')).body.data.permissions.head)
    expect((await head.api(transferApi,oldBody)).status===403,'原H不能单方撤回或重放')
    for(const b of [head,next]){
      expect((await b.api('/api/management/servers',{name:'交接后原会话普通管理'+(b===head?'H':'B')})).status===201,'原会话普通管理可用')
      await b.navigate(`/servers/${sid}`);await until(()=>b.evaluate("!!document.getElementById('save-update') && !document.getElementById('save-update').disabled"))
      await b.evaluate("document.getElementById('update-at').click()");await until(()=>b.evaluate("!!document.getElementById('update-date')"))
      await b.evaluate("const e=document.getElementById('update-date');e.value='2090-01-02T20:00';e.dispatchEvent(new Event('input',{bubbles:true}))")
      await b.clickText('保存本人计划更新');await until(async()=>(await b.api(`/api/servers/${sid}`)).body.data.registration?.estimate_kind==='at')
      await b.clickText('结束本人登记');await until(()=>b.evaluate("!!document.querySelector('dialog[open]')"));expect(await b.evaluate("document.querySelector('dialog[open]').innerText.includes('释放本人占用')"),'收尾提示不因交接改变')
      await b.clickText('确认结束本人登记');await until(()=>b.evaluate("!document.getElementById('ask-end') && !document.querySelector('dialog[open]')"))
      await until(()=>b.evaluate("!!document.querySelector('input[value=unknown]')"));await b.evaluate("document.querySelector('input[value=unknown]').click()")
      await b.clickText('保存本人使用登记');await until(()=>b.evaluate("!!document.getElementById('ask-end') && !document.getElementById('ask-end').disabled"))
      expect((await b.api(`/api/servers/${sid}`)).body.data.plans.length===2,'多人同台保留')
    }
    await record('双方原会话普通管理及本人更新结束新建可用')
    await transfer(next,H);await page(head)
    const conflict=await head.api(transferApi,oldBody);expect(conflict.status===409&&conflict.body.code==='HEAD_VERSION_CONFLICT','回任不能重放旧归属版本')
    await record('真实H到B到H后旧归属请求拒绝')
    // 仅核实失败不伪报失权、不发送POST；恢复后可继续当前原目标。
    await choose(head,B);await ask(head)
    await head.evaluate("window.raw33=window.fetch;window.failedContext33=0;window.checkPosts33=0;window.fetch=(...a)=>{if(String(a[0])==='/api/management/head/transfer')window.checkPosts33++;if(String(a[0])==='/api/auth/context'&&window.failedContext33++===0)return Promise.reject(new TypeError('fictional context failure'));return window.raw33(...a)}")
    await confirm(head);await until(()=>head.evaluate("document.querySelector('main').innerText.includes('未能核实当前身份')"))
    await record('确认前核实失败可重试且无写',await head.evaluate('window.checkPosts33===0'));await restore(head);await refresh(head)
    // 已提交但响应丢失：核实已是admin后，不得为了核对继续读取P12。
    await choose(head,B);await ask(head)
    await head.evaluate("window.raw33=window.fetch;window.lost33={posts:0,reads:0,written:false};window.fetch=async(...a)=>{const u=String(a[0]);if(u==='/api/management/head/transfer'&&a[1]?.method==='POST'){window.lost33.posts++;await window.raw33(...a);window.lost33.written=true;throw new TypeError('fictional response lost')}if(window.lost33.written&&u.startsWith('/api/management/administrators'))window.lost33.reads++;return window.raw33(...a)}")
    await confirm(head);await home(head);await until(()=>head.evaluate("document.getElementById('head-transfer-result')?.innerText.includes('暂未确认交接结果')"))
    await record('丢交接响应先context/失head无候选GET/不重放',await head.evaluate('window.lost33.posts===1 && window.lost33.reads===0'));await restore(head)
    await transfer(next,H);await page(head)
    // 未送达的未知请求：当前仍head；原ID手动核对后才能重新确认，不自动重放。
    await choose(head,B);await ask(head)
    await head.evaluate("window.raw33=window.fetch;window.notSentPosts33=0;window.fetch=(...a)=>{if(String(a[0])==='/api/management/head/transfer'&&a[1]?.method==='POST'){window.notSentPosts33++;return Promise.reject(new TypeError('fictional not sent'))}return window.raw33(...a)}")
    await confirm(head);await until(()=>head.evaluate("document.getElementById('administration-feedback')?.innerText.includes('暂未确认交接结果')"));await restore(head);await refresh(head)
    await record('未送达未知只读当前事实且不推断经过',await head.evaluate("window.notSentPosts33===1 && document.getElementById('administration-feedback').innerText.includes('不能据此确定')"))
    // 写响应悬挂，独立身份核实及新导航先完成；晚成功/失败不得回填或夺焦点。
    for(const outcome of ['success','error']){
      await choose(head,B);await ask(head);await hold(head,transferApi,{outcome});await confirm(head);await until(()=>head.evaluate('!!window.case33.release'))
      await head.evaluate("window.dispatchEvent(new Event('focus'))");await home(head);await focusLink(head)
      await head.evaluate('window.case33.release()');await pause(150)
      await record(`交接悬挂晚${outcome}不阻塞当前导航或夺焦点`,await head.evaluate("location.pathname==='/management' && document.activeElement.getAttribute('href')==='/management/servers' && !document.querySelector('table') && !document.querySelector('dialog[open]')"))
      await restore(head);await transfer(next,H);await page(head)
    }
    // 请求尚未到服务器时可核对并切新目标；旧请求晚到也不能把B的响应回填C。
    for(const outcome of ['success','error']){
      await choose(head,B);await ask(head);await hold(head,transferApi,{outcome,before:true});await confirm(head);await until(()=>head.evaluate('!!window.case33.release'))
      await refresh(head);await choose(head,L);await head.evaluate("document.getElementById('refresh-administration').focus()");await head.key('Shift','ShiftLeft',16)
      await head.evaluate('window.case33.release()');await pause(180)
      await record(`未送达交接悬挂可切目标/晚${outcome}不串人`,await head.evaluate(`document.querySelector('[data-administration=target]')?.innerText.includes('ID ${L.account_id}') && document.activeElement.id==='refresh-administration' && !document.querySelector('dialog[open]') && window.case33.posts===1`))
      await restore(head);await head.evaluate("window.dispatchEvent(new Event('focus'))");await home(head);await transfer(next,H);await page(head)
    }
    // 实际降级后的旧ack跨再任命/取得head/再交接；旧Promise不干扰新身份或焦点。
    for(const outcome of ['success','error']){
      await transfer(head,B);await role(next,H,'demote');await head.evaluate("window.dispatchEvent(new Event('focus'))")
      await until(()=>head.evaluate("location.pathname==='/login' && !!document.querySelector('dialog[open]')"))
      await hold(head,'/api/auth/notices/ack',{outcome,before:true});await head.clickText('以普通成员身份继续');await until(()=>head.evaluate('!!window.case33.release'))
      await role(next,H,'appoint');await transfer(next,H);await spaPage(head);await choose(head,B);await ask(head);await confirm(head);await home(head);await focusLink(head)
      await head.evaluate('window.case33.release()');await pause(180)
      await record(`旧ack跨head周期晚${outcome}不阻塞新交接/不回登录/不夺焦点`,await head.evaluate("location.pathname==='/management' && document.activeElement.getAttribute('href')==='/management/servers' && !document.querySelector('dialog[open]') && document.querySelector('main').innerText.includes('普通管理员')"))
      await restore(head);await transfer(next,H);await page(head)
    }
    // P12转P09的导航核实仍悬挂时又真正降级/撤销：最新提醒不能被旧导航吞掉。
    await choose(head,B);await ask(head)
    await head.evaluate("window.raw33=window.fetch;window.routeRace33={written:false,contexts:0};window.fetch=async(...a)=>{const u=String(a[0]);const r=await window.raw33(...a);if(u==='/api/management/head/transfer'&&a[1]?.method==='POST')window.routeRace33.written=true;if(u==='/api/auth/context'&&window.routeRace33.written&&++window.routeRace33.contexts===2)return new Promise(resolve=>{window.routeRace33.release=()=>resolve(r)});return r}")
    await confirm(head);await until(()=>head.evaluate('!!window.routeRace33.release'))
    await role(next,H,'demote')
    expect((await next.api(`/api/management/members/${H.account_id}/revoke`,{})).status===200,'真实撤销原H')
    await head.evaluate("window.dispatchEvent(new Event('focus'))")
    await until(()=>head.evaluate("!document.querySelector('a.navigation[href=\"/servers\"]')"))
    // 上述无导航也可能是checking，待最新context确已返回后再释放旧guard。
    await until(()=>head.evaluate('window.routeRace33.contexts>=3'));await pause(120)
    await head.evaluate('window.routeRace33.release()')
    await until(()=>head.evaluate("location.pathname==='/login' && document.querySelector('dialog[open]')?.innerText.includes('成员资格已撤销')"))
    await record('交接后P09导航悬挂期间再降级撤销仍进入准确P01提醒',await head.evaluate("!document.querySelector('a.navigation[href=\"/management\"]') && !document.querySelector('table')"))
    await restore(head)
    const application=(await head.api('/api/me/membership-application')).body.data.application
    expect((await head.api('/api/me/membership-application',{platform_account:'Head14',research_group:'虚构交接导航重审',expected_version:application.version})).status===200,'原H真实重申')
    expect((await next.api(`/api/management/members/applications/${H.account_id}/review`,{decision:'approved',expected_version:application.version+1,reason:''})).status===200,'原H真实重审')
    await role(next,H,'appoint');await transfer(next,H);await page(head)
    // 最终由UI明确交接；旧页直入及pageshow仍只到许可P09；最新B用于重启。
    await choose(head,B);await ask(head);await confirm(head);await home(head)
    await head.navigate('/management/administrators');await home(head);await head.evaluate("window.dispatchEvent(new Event('pageshow'))");await home(head)
    await record('失head旧P12直入/pageshow均到许可P09',!await head.evaluate("!!document.querySelector('table') || !!document.querySelector('dialog[open]')"))
    await page(next);await next.screenshot('new-head-current');await head.screenshot('old-head-admin-current')
    await save('final-state',await snapshot('final-third-connection'))
    await save('results',{passed:true,version,viewport:'1280x720 CSS/100%;1440/900/640',checks,real_appointment_demotion_transfer:true,original_sessions:true,real_mail_attempts:0,human_acceptance:null})
  }
}catch(error){for(let i=0;i<browsers.length;i++){try{await browsers[i].screenshot('failure');await save('failure-page-'+i,await browsers[i].evaluate('({url:location.pathname,text:document.body.innerText})'))}catch{}}throw error}
finally{for(const b of browsers.reverse())await b.close()}

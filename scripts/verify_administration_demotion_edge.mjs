// 3.2真实稳定Edge/DOM：原Cookie、真实任命降级、旧响应与键盘焦点。
import { readFile,writeFile } from 'node:fs/promises'
import { spawnSync } from 'node:child_process'
import path from 'node:path'
import { open,until,expect,pause } from './usage_registration_edge_helpers.mjs'
const [base,output,workspace,python,restart]=process.argv.slice(2)
if(!path.resolve(workspace).startsWith(path.resolve('.analysis/review-isolated-')))throw new Error('只允许虚构副本')
const privateLogin=JSON.parse(await readFile(path.join(workspace,'private-login.json'),'utf8'))
const targets=JSON.parse(await readFile(path.join(workspace,'demotion-targets.json'),'utf8'))
const [H,M,N,L,U]=targets.accounts,sid=targets.servers[0].id,api='/api/management/administrators',browsers=[],checks=[]
const save=(name,value)=>writeFile(path.join(output,name+'.json'),JSON.stringify(value,null,2)+'\n')
async function browser(label){const b=await open(base,path.join(output,label));browsers.push(b);return b}
async function snapshot(name){
  const r=spawnSync(python,['scripts/verify_administration_demotion_runtime.py','--workspace',workspace,'--snapshot-output',path.join(output,name+'.json')],{cwd:process.cwd(),encoding:'utf8',windowsHide:true})
  expect(r.status===0,'第三连接读取失败：'+r.stderr);return JSON.parse(await readFile(path.join(output,name+'.json'),'utf8'))
}
const ready=b=>until(()=>b.evaluate("document.getElementById('administration-feedback')?.innerText.includes('已核对')"))
async function page(b){await b.navigate('/management/administrators');await ready(b)}
async function refresh(b){await b.clickText('核对当前成员和原账号状态');await ready(b)}
async function choose(b,account,wait=true){
  await until(()=>b.evaluate(`!!document.querySelector('button[aria-label="选择角色目标：${account.login_name}"]')`))
  await b.evaluate(`(()=>{const e=document.querySelector('button[aria-label="选择角色目标：${account.login_name}"]');e.focus();e.click()})()`)
  if(wait)await until(()=>b.evaluate(`document.querySelector('[data-administration=target]')?.innerText.includes('ID ${account.account_id}')`))
}
async function ask(b,kind='demote'){await b.clickText(kind==='demote'?'降级为普通成员':'任命为普通管理员');await until(()=>b.evaluate("!!document.querySelector('dialog[open]')"))}
async function confirm(b,kind='demote'){await b.clickText(kind==='demote'?'确认降级':'确认任命')}
const saved=b=>until(()=>b.evaluate("document.getElementById('administration-feedback')?.innerText.includes('已降为普通成员')"))
async function role(b,t,kind){
  const r=(await b.api(`${api}/${t.account_id}`)).body.data,x=r.target
  const result=await b.api(`${api}/${t.account_id}/${kind}`,{expected_head_version:r.head.version,expected_revocation_seq:x.revocation_seq,expected_demotion_seq:x.demotion_seq,expected_membership_status:x.membership_status,expected_management_role:x.management_role})
  expect(result.status===200,'真实任免失败：'+result.body.code);return result.body.data
}
async function record(name,value=true,data={}){checks.push({name,passed:value,...data});expect(value,name)}
async function hold(b,url,outcome='success'){
  await b.evaluate(`window.raw32 ||= window.fetch;window.case32={posts:0,hits:0};window.fetch=async(...a)=>{
    const u=String(a[0]);if(u.endsWith('/demote')&&a[1]?.method==='POST')window.case32.posts++;
    const r=await window.raw32(...a);if(u===${JSON.stringify(url)}&&++window.case32.hits===1)return new Promise((resolve,reject)=>{window.case32.release=()=>${outcome==='error'?"reject(new TypeError('fictional late failure'))":'resolve(r)'}});return r}`)
}
const restore=b=>b.evaluate('window.fetch=window.raw32')
try{
  const head=await browser('head'),version=await head.call('Browser.getVersion');await head.login(H.login_name,privateLogin.password)
  if(restart==='--preflight'){
    await page(head);const own=await browser('member-preflight');await own.login(M.login_name,privateLogin.password)
    expect((await own.api('/api/auth/context')).body.data.account.role==='member','人工副本尚未任命')
    expect((await own.api(`/api/servers/${sid}`)).body.data.registration.id===targets.current.id,'原登记前置')
    await save('preflight',{passed:true,version,unappointed:true,human_checks:[],human_acceptance:null})
  }else if(restart){
    const original=JSON.parse(await readFile(path.join(output,'final-state.json'),'utf8'))
    expect(JSON.stringify(await snapshot('restart-state'))===JSON.stringify(original),'重启完整状态保持')
    const own=await browser('member-restart');await own.login(M.login_name,privateLogin.password)
    expect((await own.api('/api/auth/context')).body.data.account.role==='member','重启原账号member')
    expect((await own.api('/api/management/servers')).status===403 && (await own.api(`/api/servers/${sid}`)).status===200,'重启管理拒绝/共享允许')
    await save('restart',{passed:true,version})
  }else{
    const own=await browser('member-original'),second=await browser('head-second');await own.login(M.login_name,privateLogin.password);await second.login(H.login_name,privateLogin.password)
    await head.navigate('/management');await until(()=>head.evaluate("!!document.querySelector('a[href=\"/management/administrators\"]')"))
    await head.evaluate("document.querySelector('a[href=\"/management/administrators\"]').click()");await ready(head)
    await choose(head,M);await ask(head,'appoint');await confirm(head,'appoint')
    await until(()=>head.evaluate("document.getElementById('administration-feedback')?.innerText.includes('已任命为普通管理员')"))
    await own.navigate('/management/servers');await until(()=>own.evaluate("!!document.getElementById('server-name') || document.querySelector('main').innerText.includes('新增服务器')"))
    expect((await own.api('/api/management/servers',{name:'虚构3.2原admin管理正向',description:'真实任命后创建'})).status===201,'真实admin正向管理')
    await role(head,L,'appoint');await refresh(head);await choose(head,L)
    await head.evaluate("window.raw32=window.fetch;window.cancelWrites32=0;window.fetch=(...a)=>{if(String(a[0]).endsWith('/demote')&&a[1]?.method==='POST')window.cancelWrites32++;return window.raw32(...a)}")
    for(const width of [1280,1440,900,640]){
      await head.call('Emulation.setDeviceMetricsOverride',{width,height:720,deviceScaleFactor:1,mobile:false});await ask(head)
      expect(await head.evaluate("document.activeElement.id==='cancel-appointment' && document.querySelector('dialog[open]').innerText.includes('LongPlatform_') && document.querySelector('dialog[open]').innerText.includes('普通管理员 → 普通成员') && !document.querySelector('dialog[open] input') && document.documentElement.scrollWidth<=innerWidth"),'长文本/保留影响/焦点/局部滚动')
      await head.screenshot('confirmation-'+width);await head.key('Tab','Tab',9);expect(await head.evaluate("document.activeElement.id==='confirm-appointment'"),'Tab到确认')
      await head.key('Tab','Tab',9);expect(await head.evaluate("document.activeElement.id==='cancel-appointment'"),'Tab循环')
      await head.key('Escape','Escape',27);await until(()=>head.evaluate("!document.querySelector('dialog[open]') && document.activeElement.id==='ask-demotion'"))
    }
    await record('取消及Escape无写',await head.evaluate('window.cancelWrites32===0'));await restore(head)
    await head.call('Emulation.setDeviceMetricsOverride',{width:1280,height:720,deviceScaleFactor:1,mobile:false})
    await hold(own,'/api/management/servers');await own.clickText('刷新清单');await until(()=>own.evaluate('!!window.case32.release'))
    await refresh(head);await choose(head,M);const before=await snapshot('before-demotion');await ask(head);await confirm(head);await saved(head)
    const after=await snapshot('after-demotion');const expected=structuredClone(before);const changed=expected.accounts.find(a=>a.id===M.account_id);changed.management_role='member';changed.demotion_seq++
    await record('降级仅角色与序号共同保存',JSON.stringify(after)===JSON.stringify(expected))
    const oldCookie=await own.api('/api/auth/context');expect(oldCookie.body.data.identity_notice==='management_demoted','原Cookie有效且准确降级提醒')
    for(const url of ['/api/management/servers','/api/management/members/applications',api]){const r=await own.api(url);expect(r.status===403&&!r.body.data,'旧管理读拒绝无详情')}
    expect((await own.api('/api/management/servers',{name:'不得写入32'})).status===403,'旧管理写拒绝')
    await own.evaluate("window.dispatchEvent(new Event('focus'))")
    await until(()=>own.evaluate("location.pathname==='/login' && document.querySelector('dialog[open]')?.innerText.includes('管理权限已收回')"))
    await record('旧管理内容清除且成员登录保留',await own.evaluate("!document.querySelector('a.navigation[href=\"/management\"]') && !document.querySelector('#server-name') && document.querySelector('dialog[open]').innerText.includes('免重输密码')"))
    await own.evaluate('window.case32.release()');await pause(150)
    await record('降级前管理GET晚响应不回填',await own.evaluate("location.pathname==='/login' && !document.querySelector('table') && !document.querySelector('#name')"));await restore(own)
    await own.clickText('以普通成员身份继续');await until(()=>own.evaluate(`location.pathname==='/servers' && !!document.querySelector('a[href="/servers/${sid}"]')`))
    expect((await own.api(`/api/servers/${sid}`)).body.data.registration.account_id===M.account_id,'原登记仍本人')
    await record('免密码P06及许可共享仍可用',(await own.api('/api/auth/context')).body.data.permissions.shared)
    // 继续同一原Cookie实际办理本人更新/结束/再创建，不只验证许可读取。
    await own.navigate(`/servers/${sid}`);await until(()=>own.evaluate("!!document.getElementById('save-update') && !document.getElementById('save-update').disabled"))
    await own.evaluate("document.getElementById('update-at').click()")
    await until(()=>own.evaluate("!!document.getElementById('update-date')"));await own.evaluate("const e=document.getElementById('update-date');e.value='2090-01-02T20:00';e.dispatchEvent(new Event('input',{bubbles:true}))")
    await own.clickText('保存本人计划更新');await until(async()=>{const r=await own.api(`/api/servers/${sid}`);return r.body.data.registration?.estimate_kind==='at'})
    await own.clickText('结束本人登记');await until(()=>own.evaluate("!!document.querySelector('dialog[open]')"))
    expect(await own.evaluate("document.querySelector('dialog[open]').innerText.includes('释放本人占用')"),'正常本人收尾仍先提示现实释放')
    await own.clickText('确认结束本人登记');await until(()=>own.evaluate("!document.getElementById('ask-end') && !document.querySelector('dialog[open]')"))
    await until(()=>own.evaluate("!!document.querySelector('input[value=unknown]')"));await own.evaluate("document.querySelector('input[value=unknown]').click()")
    await own.clickText('保存本人使用登记');await until(()=>own.evaluate("!!document.getElementById('ask-end') && !document.getElementById('ask-end').disabled"))
    const newOwn=(await own.api(`/api/servers/${sid}`)).body.data.registration
    await record('降级原会话实际更新结束再创建本人登记',newOwn.account_id===M.account_id&&newOwn.id!==targets.current.id&&newOwn.estimate_kind==='unknown')
    expect((await own.api(`/api/registrations/${targets.current.id}`)).body.data.registration.end_kind==='self','结束原ID保持self')
    expect((await own.api(`/api/registrations/${targets.closed.id}`)).body.data.registration.end_kind==='server_disabled','原管理关闭不恢复')
    // 真实多周期：旧任命/旧降级拒绝，旧提醒ack不能吞掉后一次。
    const firstNotice=oldCookie.body.data.identity_notice_snapshot
    const cycle=await role(head,M,'appoint');await role(head,M,'demote')
    const ack=await own.api('/api/auth/notices/ack',{notice_snapshot:firstNotice});expect(ack.status===200,'旧快照可确认其所见事件')
    expect((await own.api('/api/auth/context')).body.data.identity_notice==='management_demoted','旧ack没有吞新事件')
    await own.evaluate("window.dispatchEvent(new Event('focus'))");await until(()=>own.evaluate("!!document.querySelector('dialog[open]')"));await own.clickText('以普通成员身份继续');await until(()=>own.evaluate("location.pathname==='/servers'"))
    await record('真实角色周期与旧ack保护')
    // 新身份核实及后续活动后，旧读取/降级晚成功或失败均不能抢焦点。
    for(const kind of ['GET','POST'])for(const outcome of ['success','error']){
      if(kind==='POST')await role(head,U,'appoint')
      await page(head);if(kind==='POST'){await choose(head,U);await ask(head)}
      const t=kind==='POST'?U:L;await hold(head,`${api}/${t.account_id}${kind==='POST'?'/demote':''}`,outcome)
      if(kind==='GET')await choose(head,t,false);else await confirm(head)
      await until(()=>head.evaluate('!!window.case32.release'))
      await head.evaluate("window.dispatchEvent(new Event('focus'))");await ready(head)
      await head.evaluate("document.getElementById('refresh-administration').focus()")
      await head.key('Shift','ShiftLeft',16);await head.evaluate('window.case32.release()');await pause(150)
      await record(`旧${kind}-${outcome}新核实后不抢焦点`,await head.evaluate("document.activeElement.id==='refresh-administration'"),{posts:await head.evaluate('window.case32.posts')})
      await restore(head)
    }
    // 写响应丢失：只按原ID读取事实，不重放；M→N目标隔离。
    await role(head,U,'appoint');await page(head);await choose(head,U);await ask(head)
    await head.evaluate("window.raw32=window.fetch;window.unknownPosts32=0;window.fetch=async(...a)=>{if(String(a[0]).endsWith('/demote')&&a[1]?.method==='POST'){window.unknownPosts32++;await window.raw32(...a);throw new TypeError('fictional response lost')}return window.raw32(...a)}")
    await confirm(head);await until(()=>head.evaluate("document.getElementById('administration-feedback')?.innerText.includes('暂未确认降级结果')"));await restore(head);await refresh(head)
    await record('未知只查当前事实不重放',await head.evaluate("window.unknownPosts32===1 && document.getElementById('administration-feedback').innerText.includes('不能据此确定')"))
    await role(head,L,'demote');await role(head,L,'appoint');await page(head);await choose(head,L);await ask(head);await hold(head,`${api}/${L.account_id}/demote`);await confirm(head);await until(()=>head.evaluate('!!window.case32.release'))
    await refresh(head);await choose(head,M);await head.evaluate('window.case32.release()');await pause(150)
    await record('悬挂降级可核对切目标且晚响应不串目标',await head.evaluate(`document.querySelector('[data-administration=target]').innerText.includes('ID ${M.account_id}') && !document.querySelector('dialog[open]')`));await restore(head)
    // 重新任命后不以旧降级事件误报当前member；随后正式再降级。
    await role(head,M,'appoint');await own.evaluate("window.dispatchEvent(new Event('focus'))");await until(()=>own.evaluate("!!document.querySelector('a.navigation[href=\"/management\"]')"))
    await record('重新任命使用当前admin而非历史降级',!await own.evaluate("!!document.querySelector('dialog[open]')"));await role(head,M,'demote')
    await own.evaluate("window.dispatchEvent(new Event('focus'))");await until(()=>own.evaluate("location.pathname==='/login' && !!document.querySelector('dialog[open]')"));await own.clickText('以普通成员身份继续');await until(()=>own.evaluate("location.pathname==='/servers'"))
    // ack已提交但响应悬挂期间再次任命/降级及身份核实；旧收尾不得清新提醒或夺焦点。
    await role(head,M,'appoint');await role(head,M,'demote');await own.evaluate("window.dispatchEvent(new Event('focus'))")
    await until(()=>own.evaluate("location.pathname==='/login' && !!document.querySelector('dialog[open]')"))
    await hold(own,'/api/auth/notices/ack');await own.clickText('关闭提醒');await until(()=>own.evaluate('!!window.case32.release'))
    await role(head,M,'appoint');await role(head,M,'demote');await own.evaluate("window.dispatchEvent(new Event('focus'))")
    await until(()=>own.evaluate("!!document.querySelector('dialog[open]') && !!document.querySelector('a.navigation[href=\"/servers\"]')"))
    await own.evaluate("[...document.querySelectorAll('dialog button')].find(b=>b.textContent==='以普通成员身份继续').focus()")
    await own.key('Shift','ShiftLeft',16);await own.evaluate('window.case32.release()');await pause(180)
    await record('旧ack晚响应不吞新提醒且不抢焦点',await own.evaluate("document.activeElement.textContent==='以普通成员身份继续' && !!document.querySelector('dialog[open]')"));await restore(own)
    await own.clickText('以普通成员身份继续');await until(()=>own.evaluate("location.pathname==='/servers'"))
    // ack已成功而补核实失败：模态窗口内必须有可达重试，不能被遮罩困住。
    await role(head,M,'appoint');await role(head,M,'demote');await own.evaluate("window.dispatchEvent(new Event('focus'))")
    await until(()=>own.evaluate("location.pathname==='/login' && !!document.querySelector('dialog[open]')"))
    await own.evaluate("window.raw32=window.fetch;window.ackSaved32=false;window.fetch=async(...a)=>{if(String(a[0])==='/api/auth/notices/ack'){const r=await window.raw32(...a);window.ackSaved32=true;return r}if(String(a[0])==='/api/auth/context'&&window.ackSaved32){window.ackSaved32=false;throw new TypeError('fictional context failure after ack')}return window.raw32(...a)}")
    await own.clickText('以普通成员身份继续');await until(()=>own.evaluate("document.querySelector('dialog[open]')?.innerText.includes('核对当前身份并重试')"))
    expect(!await own.evaluate("!!document.querySelector('a.navigation[href=\"/management\"]')"),'核实失败不展示管理内容')
    await restore(own);await own.clickText('核对当前身份并重试');await until(()=>own.evaluate("!document.querySelector('dialog[open]') && !!document.querySelector('a.navigation[href=\"/servers\"]')"))
    await own.evaluate("document.querySelector('a.navigation[href=\"/servers\"]').click()");await until(()=>own.evaluate("location.pathname==='/servers'"))
    await record('ack后核实失败模态内可重试并恢复许可成员数据')
    await save('final-state',await snapshot('final-third-connection'));await head.screenshot('final-current-focus');await own.screenshot('member-continued')
    await save('results',{passed:true,version,viewport:'1280x720 CSS/100%;1440/900/640',checks,real_appointment_and_demotion:true,original_cookie:true,real_mail_attempts:0,human_acceptance:null})
  }
}catch(error){for(let i=0;i<browsers.length;i++){try{await browsers[i].screenshot('failure');await save('failure-page-'+i,await browsers[i].evaluate('({url:location.pathname,text:document.body.innerText})'))}catch{}}throw error}
finally{for(const b of browsers.reverse())await b.close()}

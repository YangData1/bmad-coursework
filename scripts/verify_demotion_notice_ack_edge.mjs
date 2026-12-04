// R32-01：旧ack继续悬挂时新提醒必须可操作，真实业务周期及真实DOM焦点。
import {readFile,writeFile} from 'node:fs/promises'
import path from 'node:path'
import {open,until,expect,pause} from './usage_registration_edge_helpers.mjs'
const [base,output,workspace]=process.argv.slice(2)
expect(path.resolve(workspace).startsWith(path.resolve('.analysis/review-isolated-')),'只允许虚构副本')
const login=JSON.parse(await readFile(path.join(workspace,'private-login.json'),'utf8'))
const targets=JSON.parse(await readFile(path.join(workspace,'demotion-targets.json'),'utf8'))
const [H,M]=targets.accounts,api='/api/management/administrators',checks=[]
const head=await open(base,path.join(output,'head')),own=await open(base,path.join(output,'own'))
async function role(kind){
  const {target:t,head:h}=(await head.api(`${api}/${M.account_id}`)).body.data
  const r=await head.api(`${api}/${M.account_id}/${kind}`,{expected_head_version:h.version,expected_revocation_seq:t.revocation_seq,expected_demotion_seq:t.demotion_seq,expected_membership_status:t.membership_status,expected_management_role:t.management_role})
  expect(r.status===200,'真实角色操作：'+kind)
}
async function demotion(){await role('appoint');await role('demote')}
const notice=()=>until(()=>own.evaluate("location.pathname==='/login' && !!document.querySelector('dialog[open]') && !!document.querySelector('a.navigation[href=\"/servers\"]')"))
const click=action=>own.clickText(action==='continue'?'以普通成员身份继续':'关闭提醒')
const metrics=()=>own.evaluate(`({path:location.pathname,posts:window.ackFix.posts,snapshots:window.ackFix.snapshots,dialog:!!document.querySelector('dialog[open]'),error:document.querySelector('dialog[open] [role=alert]')?.textContent||'',focus:document.activeElement.id||document.activeElement.textContent?.trim().slice(0,40)})`)
async function install(outcome){
  await own.evaluate(`window.ackRaw=window.fetch;window.ackFix={posts:0,snapshots:[],release:{},released:{}};window.fetch=async(...a)=>{
    if(String(a[0])==='/api/auth/notices/ack'&&a[1]?.method==='POST'){
      const c=window.ackFix,n=++c.posts;c.snapshots.push(JSON.parse(a[1].body).notice_snapshot);
      const r=await window.ackRaw(...a);if(n<=2)return new Promise((resolve,reject)=>{c.release[n]=()=>{c.released[n]=true;if(n===1&&${JSON.stringify(outcome)}==='failure')reject(new TypeError('fictional old ack late failure'));else resolve(r)}});return r;
    }return window.ackRaw(...a)}`)
}
async function settleFresh(action){
  await own.evaluate('window.ackFix.release[2]()')
  await until(()=>own.evaluate(action==='continue'?"location.pathname==='/servers' && !document.querySelector('dialog[open]')":"location.pathname==='/login' && !document.querySelector('dialog[open]')"))
  expect((await own.api('/api/auth/context')).body.data.identity_notice===undefined,'当前所见提醒已确认')
  expect((await own.api('/api/management/servers')).status===403,'仍无管理权')
  expect((await own.api(`/api/servers/${targets.servers[0].id}`)).status===200,'成员读取仍许可')
}
try{
  await head.login(H.login_name,login.password);await own.login(M.login_name,login.password)
  const version=await head.call('Browser.getVersion')
  for(const outcome of ['success','failure'])for(const order of ['old-first','fresh-first'])for(const action of ['continue','close']){
    await demotion();await own.navigate('/servers');await notice();await install(outcome)
    await click(action==='continue'?'close':'continue');await until(()=>own.evaluate('!!window.ackFix.release[1]'))
    await demotion();await own.evaluate("window.dispatchEvent(new Event('pagehide'));window.dispatchEvent(new Event('pageshow'))")
    await notice();await pause(80)
    expect((await metrics()).posts===1,'核实不自动重放ack')
    await click(action);await until(()=>own.evaluate('!!window.ackFix.release[2]'),'旧ack未结束时新ack未发出')
    const pending=await metrics();expect(pending.posts===2&&pending.snapshots[0]!==pending.snapshots[1],'新核实快照立即发出且不同')
    expect(!await own.evaluate('!!window.ackFix.released[1]'),'旧ack此时仍悬挂')
    await click(action);await pause(80);expect((await metrics()).posts===2,'同次防重复')
    if(order==='old-first'){
      await own.evaluate("[...document.querySelectorAll('dialog button')].find(b=>b.textContent==='关闭提醒').focus()")
      await own.key('Shift','ShiftLeft',16);const before=await metrics()
      await own.evaluate('window.ackFix.release[1]()');await pause(140);const after=await metrics()
      expect(after.focus===before.focus&&after.dialog&&after.posts===2,'旧响应不夺焦点、不清新提醒')
      await click(action);await pause(80);expect((await metrics()).posts===2,'旧finally不得解除新ack忙碌')
      await settleFresh(action)
    }else{
      await settleFresh(action)
      await own.evaluate("const a=document.querySelector('a.navigation[href=\"/servers\"]');a.id='ack-fix-focus';a.focus()")
      await own.key('Shift','ShiftLeft',16);const before=await metrics()
      await own.evaluate('window.ackFix.release[1]()');await pause(140);const after=await metrics()
      expect(after.path===before.path&&after.focus==='ack-fix-focus'&&!after.dialog&&after.posts===2,'晚旧收尾不影响已完成新操作/导航/焦点')
    }
    const final=await metrics();expect(final.posts===2,'只两次明确用户确认，无自动重放')
    await own.evaluate('window.fetch=window.ackRaw')
    checks.push({scenario:`${outcome}-${order}-${action}`,passed:true,new_action_before_old_settles:true,same_action_duplicate_blocked:true,old_finally_isolated:true,pending,final})
    await own.screenshot(`ack-${outcome}-${order}-${action}`)
  }
  // 同次提醒再核实：第一次ack未发到服务器/结果不明，手动新确认仍可办理。
  await demotion();await own.navigate('/servers');await notice()
  await own.evaluate(`window.ackRaw=window.fetch;window.sameAck={posts:0};window.fetch=async(...a)=>{
    if(String(a[0])==='/api/auth/notices/ack'&&a[1]?.method==='POST'&&++window.sameAck.posts===1)return new Promise((resolve,reject)=>window.sameAck.reject=()=>reject(new TypeError('fictional request never arrived')));
    return window.ackRaw(...a)}`)
  await click('continue');await until(()=>own.evaluate('!!window.sameAck.reject'))
  await own.evaluate("window.dispatchEvent(new Event('focus'))");await notice();await pause(80)
  await click('continue');await until(()=>own.evaluate("location.pathname==='/servers'"))
  await own.evaluate('window.sameAck.reject()');await pause(100)
  expect(await own.evaluate("window.sameAck.posts===2&&location.pathname==='/servers'&&!document.querySelector('dialog[open]')"),'同提醒重核实后可确认，未到达旧请求晚失败不倒退')
  await own.evaluate('window.fetch=window.ackRaw')
  checks.push({scenario:'same-snapshot-reverified-old-request-never-arrived',passed:true})
  await writeFile(path.join(output,'results.json'),JSON.stringify({passed:true,version,checks,real_appointment_demotion:true,real_mail_attempts:0,human_acceptance:null},null,2)+'\n')
  console.log(JSON.stringify({passed:true,checks:checks.length}))
}catch(error){
  await own.screenshot('failure');await writeFile(path.join(output,'failure.json'),JSON.stringify(await own.evaluate('({path:location.pathname,text:document.body.innerText})'),null,2));throw error
}finally{await own.close();await head.close()}

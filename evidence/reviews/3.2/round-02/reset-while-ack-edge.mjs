import {readFile,writeFile} from 'node:fs/promises'
import {spawnSync} from 'node:child_process'
import path from 'node:path'
import {open,until,expect,pause} from '../../../../scripts/usage_registration_edge_helpers.mjs'
const [base,output,workspace]=process.argv.slice(2)
expect(path.resolve(workspace).startsWith(path.resolve('.analysis/review-isolated-')),'technical isolated library only')
const data=JSON.parse(await readFile(path.join(workspace,'private-login.json'),'utf8'))
const [H,M]=data.accounts,api='/api/management/administrators'
const head=await open(base,path.join(output,'head')),own=await open(base,path.join(output,'own'))
async function role(kind){
  const {target:t,head:h}=(await head.api(`${api}/${M.account_id}`)).body.data
  const r=await head.api(`${api}/${M.account_id}/${kind}`,{expected_head_version:h.version,expected_revocation_seq:t.revocation_seq,expected_demotion_seq:t.demotion_seq,expected_membership_status:t.membership_status,expected_management_role:t.management_role})
  expect(r.status===200,'actual '+kind)
}
try{
  await head.login(H.login_name,data.password);await own.login(M.login_name,data.password)
  await role('appoint');await role('demote');await own.navigate('/servers')
  await until(()=>own.evaluate("!!document.querySelector('dialog[open]')"))
  await own.evaluate(`window.oldResetFetch=window.fetch;window.resetPending={posts:0,logouts:0};window.fetch=async(...a)=>{
    if(String(a[0])==='/api/auth/logout')window.resetPending.logouts++;
    if(String(a[0])==='/api/auth/notices/ack'&&a[1]?.method==='POST'){
      window.resetPending.posts++;const r=await window.oldResetFetch(...a);
      return new Promise(resolve=>window.resetPending.release=()=>resolve(r));
    }return window.oldResetFetch(...a);
  }`)
  await own.clickText('以普通成员身份继续');await until(()=>own.evaluate('!!window.resetPending.release'))
  const worker=spawnSync(path.resolve('.venv/Scripts/python.exe'),[path.resolve('evidence/reviews/3.2/round-02/reset-worker.py'),workspace],{encoding:'utf8',windowsHide:true})
  expect(worker.status===0,'isolated real reset API worker failed: '+worker.stderr)
  expect((await own.api('/api/auth/context')).body.code==='SESSION_RESET','current old cookie reset')
  await own.evaluate("window.dispatchEvent(new Event('focus'))")
  await until(()=>own.evaluate("document.querySelector('dialog[open]')?.innerText.includes('密码已重置') && !Array.from(document.querySelectorAll('dialog[open] button')).some(b=>b.textContent==='以普通成员身份继续')"))
  expect(!await own.evaluate("!!document.querySelector('a.navigation[href=\"/servers\"]')"),'reset must remove shared navigation')
  await own.clickText('关闭提醒')
  await until(()=>own.evaluate("!document.querySelector('dialog[open]') && location.pathname==='/login' && window.resetPending.logouts===1"))
  expect((await own.api('/api/auth/context')).body.code==='LOGIN_REQUIRED','reset cleanup leaves anonymous')
  await own.evaluate("document.getElementById('identifier').focus()")
  await own.key('Shift','ShiftLeft',16)
  await own.evaluate('window.resetPending.release()');await pause(150)
  const final=await own.evaluate(`({path:location.pathname,posts:window.resetPending.posts,logouts:window.resetPending.logouts,dialog:!!document.querySelector('dialog[open]'),focus:document.activeElement.id,shared:!!document.querySelector('a.navigation[href="/servers"]')})`)
  expect(final.path==='/login'&&final.posts===1&&final.logouts===1&&!final.dialog&&!final.shared&&final.focus==='identifier','old demotion ack cannot restore member or steal focus after reset')
  await own.screenshot('reset-remains-login')
  await writeFile(path.join(output,'results.json'),JSON.stringify({passed:true,version:await own.call('Browser.getVersion'),checks:[{scenario:'real-password-reset-while-old-demotion-ack-pending',passed:true,old_ack_pending_during_reset_cleanup:true,final}],human_acceptance:null,real_mail_attempts:0},null,2)+'\n')
}catch(error){await own.screenshot('failure');throw error}
finally{await own.close();await head.close()}

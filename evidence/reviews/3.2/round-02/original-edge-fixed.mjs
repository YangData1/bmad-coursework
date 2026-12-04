import { readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { open, until, expect, pause } from '../../../../scripts/usage_registration_edge_helpers.mjs'
const [base, output, workspace] = process.argv.slice(2)
expect(path.resolve(workspace).startsWith(path.resolve('.analysis/review-isolated-')), 'isolated workspace only')
const privateLogin = JSON.parse(await readFile(path.join(workspace, 'private-login.json'), 'utf8'))
const targets = JSON.parse(await readFile(path.join(workspace, 'demotion-targets.json'), 'utf8'))
const [H, M] = targets.accounts, api = '/api/management/administrators'
const head = await open(base, path.join(output, 'head')), own = await open(base, path.join(output, 'own'))
async function role(kind) {
  const response = await head.api(`${api}/${M.account_id}`), { target: t, head: h } = response.body.data
  const r = await head.api(`${api}/${M.account_id}/${kind}`, { expected_head_version: h.version, expected_revocation_seq: t.revocation_seq,
    expected_demotion_seq: t.demotion_seq, expected_membership_status: t.membership_status, expected_management_role: t.management_role })
  expect(r.status === 200, 'real role operation '+kind)
}
try {
  await head.login(H.login_name, privateLogin.password)
  await own.login(M.login_name, privateLogin.password)
  await role('appoint'); await role('demote')
  await own.navigate('/servers')
  await until(() => own.evaluate("location.pathname==='/login' && !!document.querySelector('dialog[open]')"))
  await own.evaluate(`window.originalPendingFetch=window.fetch;window.pendingProbe={posts:0,contexts:0};window.fetch=async(...args)=>{
    if(String(args[0])==='/api/auth/notices/ack' && args[1]?.method==='POST'){
      window.pendingProbe.posts++;const r=await window.originalPendingFetch(...args);
      if(window.pendingProbe.posts===1)return new Promise(resolve=>window.pendingProbe.release=()=>resolve(r));return r;
    }const r=await window.originalPendingFetch(...args);if(String(args[0])==='/api/auth/context')window.pendingProbe.contexts++;return r;
  }`)
  await own.clickText('以普通成员身份继续')
  await until(() => own.evaluate('!!window.pendingProbe.release'))
  await role('appoint'); await role('demote')
  const freshContext = (await own.api('/api/auth/context')).body.data
  expect(freshContext.identity_notice === 'management_demoted', 'second actual demotion notice')
  await own.evaluate("window.dispatchEvent(new Event('focus'))")
  await until(() => own.evaluate("window.pendingProbe.contexts>=2 && !!document.querySelector('a.navigation[href=\"/servers\"]') && Array.from(document.querySelectorAll('dialog[open] button')).some(b=>b.textContent==='以普通成员身份继续')"))
  await own.clickText('以普通成员身份继续')
  await until(() => own.evaluate("location.pathname==='/servers' && window.pendingProbe.posts===2 && !document.querySelector('dialog[open]')"))
  const blocked = await own.evaluate(`({path:location.pathname,posts:window.pendingProbe.posts,dialog:!!document.querySelector('dialog[open]'),button_enabled:!Array.from(document.querySelectorAll('button')).find(b=>b.textContent==='以普通成员身份继续')?.disabled})`)
  expect(blocked.path === '/servers' && blocked.posts === 2 && !blocked.dialog, 'new action must complete while old ack remains pending')
  await own.screenshot('new-notice-continued-before-old-release')
  await own.evaluate('window.pendingProbe.release()'); await pause(150)
  await until(() => own.evaluate("location.pathname==='/servers' && !document.querySelector('dialog[open]')"))
  const recovered = await own.evaluate('({path:location.pathname,posts:window.pendingProbe.posts})')
  expect(recovered.posts === 2, 'old response must not change completed action')
  const result = { reproduced: false, fixed: true, completed_before_old_release: true, version: await head.call('Browser.getVersion'), real_role_path: ['appoint','demote','appoint','demote'],
    blocked, recovered, statement: 'The original scenario now completes the new action before releasing the old response; late old response leaves it intact.' }
  await writeFile(path.join(output, 'results.json'), JSON.stringify(result,null,2)+'\n')
  console.log(JSON.stringify(result,null,2))
} finally { await own.close(); await head.close() }

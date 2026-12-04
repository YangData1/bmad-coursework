// Independent addition: demotion alone and revocation during pending P12 -> P09 guard.
import { readFile, writeFile, mkdir } from 'node:fs/promises'
import path from 'node:path'
import { open, until, expect, pause } from '../../../../scripts/usage_registration_edge_helpers.mjs'
const [base, output, workspace, kind] = process.argv.slice(2)
const root = path.resolve('.analysis')
const local = path.resolve(workspace)
expect(local.startsWith(root + path.sep) && path.basename(local).startsWith('review-isolated-'), 'fictional workspace required')
const privateData = JSON.parse(await readFile(path.join(local, 'private-login.json'), 'utf8'))
const data = JSON.parse(await readFile(path.join(local, 'transfer-targets.json'), 'utf8'))
const [H, B] = data.accounts, api = '/api/management/administrators'
const browsers = [], checks = []
await mkdir(output, { recursive: true })
const save = (name, value) => writeFile(path.join(output, name + '.json'), JSON.stringify(value, null, 2) + '\n')
async function member(b, id) {
  const r = (await b.api(`${api}/${id}`)).body.data
  return { expected_head_version: r.head.version, expected_revocation_seq: r.target.revocation_seq,
    expected_demotion_seq: r.target.demotion_seq, expected_membership_status: r.target.membership_status,
    expected_management_role: r.target.management_role }
}
try {
  const head = await open(base, path.join(output, 'H')); browsers.push(head)
  const next = await open(base, path.join(output, 'B')); browsers.push(next)
  const version = await head.call('Browser.getVersion')
  await head.login(H.login_name, privateData.password)
  await next.login(B.login_name, privateData.password)
  expect((await head.api(`${api}/${B.account_id}/appoint`, await member(head, B.account_id))).status === 200, 'real appointment')
  await head.navigate('/management/administrators')
  await until(() => head.evaluate("document.getElementById('administration-feedback')?.innerText.includes('已核对')"))
  await head.evaluate(`document.querySelector('button[aria-label="选择角色目标：${B.login_name}"]').click()`)
  await until(() => head.evaluate("!!document.getElementById('ask-transfer')"))
  await head.clickText('移交唯一主管理员职责')
  await until(() => head.evaluate("!!document.querySelector('dialog[open]')"))
  await head.evaluate(`window.independentRaw=window.fetch;window.independentRace={written:false,contexts:0};
    window.fetch=async(...args)=>{ const r=await window.independentRaw(...args); const u=String(args[0]);
      if(u==='/api/management/head/transfer'&&args[1]?.method==='POST') window.independentRace.written=true;
      if(u==='/api/auth/context'&&window.independentRace.written&&++window.independentRace.contexts===2)
        return new Promise(resolve=>window.independentRace.release=()=>resolve(r));
      return r; }`)
  await head.clickText('确认交接')
  await until(() => head.evaluate('!!window.independentRace.release'))
  expect((await next.api(`${api}/${H.account_id}/demote`, await member(next, H.account_id))).status === 200, 'real demotion')
  if (kind === 'revoked') expect((await next.api(`/api/management/members/${H.account_id}/revoke`, {})).status === 200, 'real revocation')
  await head.evaluate("window.dispatchEvent(new Event('focus'))")
  const expectedNotice = kind === 'revoked' ? 'membership_revoked' : 'management_demoted'
  await until(async () => (await head.api('/api/auth/context')).body.data.identity_notice === expectedNotice)
  await pause(180)
  await head.evaluate('window.independentRace.release()')
  const text = kind === 'revoked' ? '成员资格已撤销' : '管理权限已收回'
  await until(() => head.evaluate(`location.pathname==='/login' && !!document.querySelector('dialog[open]')`))
  const observed = await head.evaluate("({path:location.pathname, text:document.querySelector('dialog[open]').innerText, management:!!document.querySelector('a.navigation[href=\"/management\"]'), table:!!document.querySelector('table')})")
  expect(!observed.management && !observed.table, 'no stale management content')
  expect(kind === 'revoked' ? observed.text.includes('成员资格已撤销') : observed.text.includes('普通成员'), 'latest exact reminder')
  checks.push({ name: 'latest notice after old navigation finally', passed: true, kind, observed })
  if (kind === 'demoted') {
    await head.clickText('以普通成员身份继续')
    await until(() => head.evaluate("location.pathname==='/servers' && !document.querySelector('dialog[open]')"))
    expect((await head.api('/api/auth/context')).body.data.account.role === 'member', 'original session continues as member')
    checks.push({ name: 'demotion keeps original login and member continuation', passed: true })
  }
  await head.screenshot('latest-notice-or-member-continuation')
  await save('results', { passed: true, checks, version, real_business_only: true, real_mail_attempts: 0, human_acceptance: null })
} catch (error) {
  for (let i = 0; i < browsers.length; i++) try { await browsers[i].screenshot('failure'); await save('failure-' + i, await browsers[i].evaluate('({path:location.pathname,text:document.body.innerText})')) } catch {}
  throw error
} finally { for (const b of browsers.reverse()) await b.close() }

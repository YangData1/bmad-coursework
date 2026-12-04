// Independent real Edge reproduction. Only transport delay; no role fixtures.
import { readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { open, until, expect, pause } from '../../../../scripts/usage_registration_edge_helpers.mjs'
const [base, workspace, output] = process.argv.slice(2)
const login = JSON.parse(await readFile(path.join(workspace, 'private-login.json'), 'utf8'))
const targets = JSON.parse(await readFile(path.join(workspace, 'administration-targets.json'), 'utf8'))
const [head, member] = targets.accounts
const p = '/api/management/administrators'
const b = await open(base, output)
const checks = []
const ready = () => until(() => b.evaluate("document.getElementById('administration-feedback')?.innerText.includes('已核对')"))
const focus = () => b.evaluate("({id:document.activeElement.id,tag:document.activeElement.tagName,href:document.activeElement.getAttribute('href')})")
try {
  await b.login(head.login_name, login.password)
  await b.navigate('/management/administrators'); await ready()
  // Hold one original selection GET, then let the normal window-focus lifecycle
  // perform a newer identity verification and target read on the same page.
  await b.evaluate(`window.rawFocus=window.fetch;window.fetch=async(...a)=>{const r=await window.rawFocus(...a);if(String(a[0])==='${p}/${member.account_id}'&&!window.focusHeld){window.focusHeld=()=>window.releaseFocus(r);return new Promise(resolve=>window.releaseFocus=resolve)}return r}`)
  await b.evaluate(`document.querySelector('button[aria-label="选择角色目标：${member.login_name}"]').click()`)
  await until(() => b.evaluate('!!window.focusHeld'))
  await b.evaluate("window.dispatchEvent(new Event('focus'))")
  await ready()
  expect(await b.evaluate(`document.querySelector('[data-administration=target]')?.innerText.includes('ID ${member.account_id}')`), 'newer lifecycle read resolved original target')
  await b.evaluate("document.getElementById('refresh-administration').focus()")
  const before = await focus()
  await b.evaluate('window.focusHeld()'); await pause(250)
  const after = await focus()
  checks.push({scenario:'stale-selection-after-lifecycle-refresh',before,after,focus_stolen:after.id!==before.id,
    target:await b.evaluate("document.querySelector('[data-administration=target]')?.innerText")})
  await b.screenshot('stale-selection-focus')
  await b.evaluate('window.fetch=window.rawFocus')
  // Real appointment is committed; delay only the response. Lifecycle check
  // observes current admin, then the obsolete confirmation completes.
  await b.clickText('任命为普通管理员')
  await until(() => b.evaluate("!!document.querySelector('dialog[open]')"))
  await b.evaluate("window.appointPosts=0;window.fetch=async(...a)=>{const r=await window.rawFocus(...a);if(String(a[0]).endsWith('/appoint')&&a[1]?.method==='POST'){window.appointPosts++;window.writeFocusHeld=()=>window.releaseWriteFocus(r);return new Promise(resolve=>window.releaseWriteFocus=resolve)}return r}")
  await b.clickText('确认任命')
  await until(() => b.evaluate('!!window.writeFocusHeld'))
  await b.evaluate("window.dispatchEvent(new Event('focus'))")
  await ready()
  expect(await b.evaluate("!document.getElementById('ask-appointment')"), 'newer read sees committed admin')
  await b.evaluate("document.getElementById('refresh-administration').focus()")
  const writeBefore = await focus()
  await b.evaluate('window.writeFocusHeld()'); await pause(250)
  const writeAfter = await focus()
  checks.push({scenario:'stale-appointment-after-lifecycle-refresh',before:writeBefore,after:writeAfter,
    focus_stolen:writeAfter.id!==writeBefore.id,posts:await b.evaluate('window.appointPosts'),
    feedback:await b.evaluate("document.getElementById('administration-feedback').innerText")})
  await b.screenshot('stale-appointment-focus')
  await b.evaluate('window.fetch=window.rawFocus')
  expect((await b.api(`${p}/${member.account_id}`)).body.data.target.role==='admin','real appointment persisted')
  await writeFile(path.join(output,'results.json'),JSON.stringify({version:await b.call('Browser.getVersion'),checks},null,2)+'\n')
  console.log(JSON.stringify(checks))
} finally { await b.close() }

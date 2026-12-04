// R31-01：真实Vue/DOM焦点；仅延迟/丢失传输，不改角色或个人数据。
import { readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { open, until, expect, pause } from './usage_registration_edge_helpers.mjs'
const [base, workspace, output] = process.argv.slice(2)
const login = JSON.parse(await readFile(path.join(workspace, 'private-login.json'), 'utf8'))
const targets = JSON.parse(await readFile(path.join(workspace, 'administration-targets.json'), 'utf8'))
const [H, M, N, L, U] = targets.accounts, api = '/api/management/administrators'
const b = await open(base, output), checks = []
const focus = () => b.evaluate("({id:document.activeElement.id,tag:document.activeElement.tagName,text:document.activeElement.textContent?.trim().slice(0,60)})")
const ready = () => until(() => b.evaluate("document.getElementById('administration-feedback')?.innerText.includes('已核对')"))
const feedbackFocus = () => until(() => b.evaluate("document.activeElement.id==='administration-feedback'"), '当前正常/错误反馈未取得焦点')
async function record(scenario, passed, data = {}) { checks.push({ scenario, passed, ...data }); expect(passed, scenario) }
async function page() { await b.navigate('/management/administrators'); await ready(); await b.evaluate('window.focusRaw=window.fetch') }
async function choose(account, normal = true) {
  await until(() => b.evaluate(`!!document.querySelector('button[aria-label="选择角色目标：${account.login_name}"]')`))
  await b.evaluate(`(()=>{const el=document.querySelector('button[aria-label="选择角色目标：${account.login_name}"]');el.focus();el.click()})()`)
  if (normal) { await ready(); await feedbackFocus() }
}
async function ask() { await b.clickText('任命为普通管理员'); await until(() => b.evaluate("!!document.querySelector('dialog[open]')")) }
async function restore() { await b.evaluate('window.fetch=window.focusRaw') }
async function transport(account, kind, outcome) {
  await b.evaluate(`window.focusRaw ||= window.fetch;window.focusCase={kind:${JSON.stringify(kind)},outcome:${JSON.stringify(outcome)},hits:0,posts:0,contexts:0};window.fetch=async(...a)=>{
    const url=String(a[0]),c=window.focusCase;
    if(url==='/api/auth/context')c.contexts++;
    if(url.endsWith('/appoint')&&a[1]?.method==='POST')c.posts++;
    const r=await window.focusRaw(...a);
    if(url===${JSON.stringify(api + '/' + account.account_id + (kind === 'POST' ? '/appoint' : ''))}&&++c.hits===1){
      c.status=r.status;c.release=()=>c.outcome==='error'?c.reject(new TypeError('fictional late response lost')):c.resolve(r);
      return new Promise((resolve,reject)=>{c.resolve=resolve;c.reject=reject})}
    return r}`)
}
async function lifecycle(name) {
  if (name === 'focus') await b.evaluate("window.dispatchEvent(new Event('focus'))")
  else await b.evaluate("window.dispatchEvent(new Event('pagehide'));window.dispatchEvent(new Event('pageshow'))")
}
try {
  await b.login(H.login_name, login.password)
  const version = await b.call('Browser.getVersion')
  for (const kind of ['GET', 'POST']) {
    for (const outcome of ['success', 'error']) {
      const account = kind === 'GET' ? M : outcome === 'success' ? M : L
      await page()
      if (kind === 'POST') { await choose(account); await ask() }
      await transport(account, kind, outcome)
      if (kind === 'GET') await choose(account, false)
      else await b.clickText('确认任命')
      await until(() => b.evaluate('!!window.focusCase.release'))
      const event = outcome === 'success' ? 'focus' : 'pagehide-pageshow'
      await lifecycle(event); await ready()
      expect(await b.evaluate('window.focusCase.contexts>=1'), '必须执行新一轮真实context请求')
      await b.evaluate("document.getElementById('refresh-administration').focus()")
      const before = await focus()
      await b.evaluate('window.focusCase.release()'); await pause(180)
      const after = await focus(), state = await b.api(`${api}/${account.account_id}`)
      const counts = await b.evaluate('({posts:window.focusCase.posts,contexts:window.focusCase.contexts})')
      await record(`old-${kind}-${outcome}-${event}`, before.id === after.id && after.id === 'refresh-administration' &&
        (kind !== 'POST' || counts.posts === 1 && state.body.data.target.role === 'admin'),
        { before, after, event, ...counts, role: state.body.data.target.role, focus_stolen: before.id !== after.id })
      await b.screenshot(`old-${kind}-${outcome}`); await restore()
    }
  }
  // 自动重读仍在途时，旧选择的结束不能清掉忙碌/恢复旧目标或抢焦点。
  await page()
  await b.evaluate(`window.busyCase={hits:0};window.fetch=async(...a)=>{const r=await window.focusRaw(...a);if(String(a[0])==='${api}/${M.account_id}'){
    const c=window.busyCase,n=++c.hits;if(n<=2)return new Promise(resolve=>c['release'+n]=()=>resolve(r))}return r}`)
  await choose(M, false); await until(() => b.evaluate('!!window.busyCase.release1'))
  await lifecycle('focus'); await until(() => b.evaluate('!!window.busyCase.release2'))
  await b.evaluate("document.getElementById('refresh-administration').focus();window.busyCase.release1()")
  await pause(160)
  await record('old-GET-new-read-still-busy', await b.evaluate("document.activeElement.id==='refresh-administration' && !document.querySelector('[data-administration=target]') && document.querySelector('main').innerText.includes('正在读取当前资格')"))
  await b.evaluate('window.busyCase.release2()'); await ready(); await restore()

  // 后续真实键盘活动即使焦点仍在body，也不得被当前异步收尾吞掉。
  for (const kind of ['GET', 'POST']) {
    await page()
    if (kind === 'POST') {
      expect((await b.api(`/api/management/members/applications/${N.account_id}/review`, { decision: 'approved', expected_version: 1, reason: '' })).status === 200, '真实审核新目标N')
      await b.clickText('核对当前成员和原账号状态'); await ready(); await choose(N); await ask()
    }
    await transport(kind === 'GET' ? M : N, kind, 'success')
    if (kind === 'GET') await choose(M, false)
    else await b.clickText('确认任命')
    await until(() => b.evaluate('!!window.focusCase.release'))
    await b.evaluate("document.body.setAttribute('tabindex','-1');document.body.focus()")
    await b.key('Shift', 'ShiftLeft', 16)
    const before = await focus(); await b.evaluate('window.focusCase.release()'); await pause(180)
    const after = await focus(), posts = await b.evaluate('window.focusCase.posts')
    await record(`current-${kind}-later-keyboard-same-focus`, before.tag === 'BODY' && after.tag === 'BODY' &&
      (kind !== 'POST' || posts === 1), { before, after, posts })
    await b.evaluate("document.body.removeAttribute('tabindex')"); await restore()
  }

  // 正常选择、取消、确定拒绝和恢复都必须保留DOM焦点定位。
  await page(); await choose(U)
  await record('normal-selection-focus', (await focus()).id === 'administration-feedback')
  await ask(); await record('dialog-initial-focus', (await focus()).id === 'cancel-appointment')
  await b.key('Tab', 'Tab', 9); expect((await focus()).id === 'confirm-appointment', 'Tab到确认')
  await b.key('Tab', 'Tab', 9); expect((await focus()).id === 'cancel-appointment', 'Tab留弹窗')
  await b.key('Escape', 'Escape', 27); await until(() => b.evaluate("document.activeElement.id==='ask-appointment' && !document.querySelector('dialog[open]')"))
  await record('normal-escape-tab-focus', true)
  await ask(); await b.clickText('取消'); await until(() => b.evaluate("document.activeElement.id==='ask-appointment' && !document.querySelector('dialog[open]')"))
  await record('normal-cancel-focus', true)

  await b.evaluate(`window.fetch=(...a)=>String(a[0])==='${api}/${M.account_id}'?Promise.reject(new TypeError('fictional current read failed')):window.focusRaw(...a)`)
  await choose(M, false); await until(() => b.evaluate("document.getElementById('administration-feedback')?.innerText.includes('未能读取并核对')")); await feedbackFocus()
  await record('current-selection-error-focus', true); await restore()
  await b.clickText('核对当前成员和原账号状态'); await ready(); await feedbackFocus()
  await record('normal-read-error-recovery-focus', true)

  await choose(U); await ask()
  await b.evaluate("window.rejectedWrites=0;window.fetch=(...a)=>{if(String(a[0]).endsWith('/appoint')&&a[1]?.method==='POST'){window.rejectedWrites++;return Promise.resolve(new Response(JSON.stringify({ok:false,code:'TARGET_STATE_CONFLICT',message:'虚构当前目标冲突，请核对'}),{status:409,headers:{'Content-Type':'application/json'}}))}return window.focusRaw(...a)}")
  await b.clickText('确认任命'); await until(() => b.evaluate("document.getElementById('administration-feedback')?.innerText.includes('虚构当前目标冲突')")); await feedbackFocus()
  await record('current-confirmation-error-focus', await b.evaluate('window.rejectedWrites===1'))
  await restore(); await b.clickText('核对当前成员和原账号状态'); await ready(); await feedbackFocus()
  await ask(); await b.clickText('确认任命')
  await until(() => b.evaluate("document.getElementById('administration-feedback')?.innerText.includes('已任命为普通管理员')")); await feedbackFocus()
  await record('normal-appointment-focus-after-conflict-recovery', (await b.api(`${api}/${U.account_id}`)).body.data.target.role === 'admin')

  // 当前身份读取失败后恢复：不是直接把false返回值全部屏蔽。
  await b.evaluate("window.fetch=(...a)=>String(a[0])==='/api/auth/context'?Promise.reject(new TypeError('fictional context failed')):window.focusRaw(...a)")
  await lifecycle('focus'); await until(() => b.evaluate("document.querySelector('main').innerText.includes('未能核实当前身份')"))
  expect(!await b.evaluate("!!document.querySelector('[data-administration=target]')"), '身份核实失败不展示目标')
  await restore(); await b.clickText('核对当前身份和原账号状态'); await ready(); await feedbackFocus()
  await record('identity-error-recovery-current-focus', true)
  // 恢复身份期间用户继续键盘操作：读取仍完成，焦点不被收尾夺走。
  await b.evaluate("window.fetch=(...a)=>String(a[0])==='/api/auth/context'?Promise.reject(new TypeError('fictional context failed again')):window.focusRaw(...a)")
  await lifecycle('focus'); await until(() => b.evaluate("document.querySelector('main').innerText.includes('未能核实当前身份')"))
  await b.evaluate("window.restoreCase={};window.fetch=async(...a)=>{const r=await window.focusRaw(...a);if(String(a[0])==='/api/auth/context'&&!window.restoreCase.release)return new Promise(resolve=>window.restoreCase.release=()=>resolve(r));return r}")
  await b.clickText('核对当前身份和原账号状态'); await until(() => b.evaluate('!!window.restoreCase.release'))
  await b.evaluate("document.body.setAttribute('tabindex','-1');document.body.focus()")
  await b.key('Shift', 'ShiftLeft', 16); await b.evaluate('window.restoreCase.release()'); await ready(); await pause(100)
  await record('identity-recovery-later-keyboard-keeps-data-and-focus', await b.evaluate("document.activeElement===document.body && !!document.querySelector('[data-administration=target]')"))
  await b.evaluate("document.body.removeAttribute('tabindex')"); await restore()
  await b.screenshot('final-current-focus')
  await writeFile(path.join(output, 'results.json'), JSON.stringify({ version, passed: true, checks, actual_dom_focus: true,
    identity_checks: '真实/api/auth/context；App focus及pagehide/pageshow处理', real_role_fixture: false,
    human_acceptance: null, independent_issue_closure: false }, null, 2) + '\n')
  console.log(JSON.stringify({ checks: checks.length, passed: true }))
} catch (error) {
  try { await b.screenshot('failure'); await writeFile(path.join(output, 'failure-page.json'), JSON.stringify(await b.evaluate("({url:location.pathname,text:document.body.innerText,focus:document.activeElement.id})"), null, 2)) } catch {}
  await writeFile(path.join(output, 'results.json'), JSON.stringify({ passed: false, checks, error: error.message }, null, 2) + '\n')
  throw error
} finally { await b.close() }

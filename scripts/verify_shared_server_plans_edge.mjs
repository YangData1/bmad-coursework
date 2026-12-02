import { readFile, writeFile } from 'node:fs/promises'
import { execFileSync } from 'node:child_process'
import path from 'node:path'
import { open, until, expect } from './usage_registration_edge_helpers.mjs'

const [base, output, workspace, python, restart] = process.argv.slice(2)
if (!path.resolve(workspace).startsWith(path.resolve('.analysis/review-isolated-')) || !process.env.SHARED_TEST_PASSWORD) throw new Error('只允许2.3新虚构隔离副本')
const password = process.env.SHARED_TEST_PASSWORD, newPassword = '虚构共享重置_23'
const targets = JSON.parse(await readFile(path.join(workspace, 'shared-targets.json'), 'utf8'))
const checks = [], nfr1 = [], browsers = []
let owner, other, viewer, head, restricted
const saveJSON = (name, value) => writeFile(path.join(output, name + '.json'), JSON.stringify(value, null, 2))
async function browser(folder = '') { const b = await open(base, path.join(output, folder)); browsers.push(b); return b }
function mutate(action) {
  execFileSync(python, [path.resolve('scripts/verify_shared_server_plans_runtime.py'), '--mutate', action, '--workspace', workspace], { windowsHide: true, env: process.env, stdio: 'pipe' })
}
async function detail(b, index = 0) {
  await b.navigate(`/servers/${targets[index].id}`)
  await until(() => b.evaluate("!!document.querySelector('.shared-plans') && !document.documentElement.classList.contains('identity-unverified')"), '共享详情未就绪')
}
async function refresh(b) {
  await b.clickText('核对已保存结果')
  await until(() => b.evaluate("!!document.querySelector('.shared-plans') && !document.documentElement.classList.contains('identity-unverified')"))
}
async function data(b, index = 0) {
  const r = await b.api(`/api/servers/${targets[index].id}`)
  expect(r.status === 200 && r.cache === 'no-store', '合法共享读取失败或允许缓存')
  return r.body.data
}
async function create(b, index, kind = 'unknown', expected = '2090-01-02T03:04:05.123') {
  await detail(b, index)
  if (kind === 'unknown') {
    await b.evaluate("document.querySelector('input[value=unknown]').focus()")
    await b.key(' ', 'Space', 32); await b.key('Tab', 'Tab', 9)
    expect(await b.evaluate("document.activeElement.type==='submit'"), '无法预计后Tab应到保存')
    await b.key('Enter', 'Enter', 13)
  } else {
    await b.evaluate(`const input=document.getElementById('expected_end_at');input.value=${JSON.stringify(expected)};input.dispatchEvent(new Event('input',{bubbles:true}));input.focus()`)
    await b.clickText('保存本人使用登记')
  }
  await until(() => b.evaluate("!!document.querySelector('.shared-plans') && document.body.innerText.includes('本人已保存的未结束登记')"), '本人保存后共享表未恢复')
  return (await data(b, index)).registration
}
async function zeroLeak(b, identity, expected) {
  const markers = ['review-fictional-1@example.org', 'review-fictional-2@example.org', '虚构课题组甲', '虚构课题组乙',
    '2090-01-01T19:04:05.123Z', 'shared-current-contact23@example.org', 'SharedCurrent23']
  for (const route of ['/servers', `/servers/${targets[0].id}`, '/platform-accounts']) {
    await b.navigate(route)
    await until(() => b.evaluate("location.pathname==='/login' || document.body.innerText.includes('当前无权') || document.body.innerText.includes('当前无共享查找权限')"), '未进入拒绝页：' + identity)
    const visible = await b.evaluate('document.body.innerText')
    expect(markers.every(m => !visible.includes(m)), '无权页面泄露共享资料')
    nfr1.push({ identity, page: route, expected: '无共享内容', actual: '拒绝或登录提醒', shared_registrations: 0, research_groups: 0, emails: 0 })
  }
  for (const route of ['/api/servers', `/api/servers/${targets[0].id}`, `/api/servers/${targets[0].id}/registrations/mine`,
    '/api/platform-accounts/lookup?platform_account=ReviewPlatform_A', '/api/servers/999999',
    `/api/servers/${targets[0].id}?active=true&role=head&account_id=1`, '/api/platform-accounts/lookup?platform_account=ReviewPlatform_B&role=head']) {
    const r = await b.api(route)
    expect(r.status === expected && !r.body.data && r.cache === 'no-store' && markers.every(m => !JSON.stringify(r.body).includes(m)), '无权API响应错误或泄露')
    nfr1.push({ identity, method: 'GET', api: route, expected, status: r.status, code: r.body.code, shared_registrations: 0, research_groups: 0, emails: 0 })
  }
  for (const target of [targets[0].id, 999999]) {
    const r = await b.api(`/api/servers/${target}/registrations`, { estimate_kind: 'unknown', role: 'head', active: true, account_id: 1 })
    expect(r.status === expected && !r.body.data && markers.every(m => !JSON.stringify(r.body).includes(m)), '无权创建/错误入口泄露')
    nfr1.push({ identity, method: 'POST', api: `/api/servers/${target}/registrations`, expected, status: r.status,
      code: r.body.code, shared_registrations: 0, research_groups: 0, emails: 0 })
  }
}
async function holdDetail(b) {
  await b.evaluate(`window.sharedFetch=window.fetch;window.sharedHeld=false;window.sharedReleased=false;
    window.fetch=async(...args)=>{const response=await window.sharedFetch(...args);
      if(args[0]==='/api/servers/${targets[0].id}'&&!window.sharedHeld){window.sharedHeld=true;await new Promise(resolve=>window.releaseShared=resolve);window.sharedReleased=true}return response};
    [...document.querySelectorAll('button')].find(b=>b.textContent==='核对已保存结果').click()`)
  await until(() => b.evaluate('window.sharedHeld'))
}
async function releaseDetail(b) {
  await b.evaluate('window.releaseShared();window.fetch=window.sharedFetch')
  await until(() => b.evaluate('window.sharedReleased'))
}
async function resetNotice(b) {
  await b.clickText('使用当前密码登录')
  await until(() => b.evaluate("!document.querySelector('dialog[open]') && !!document.getElementById('identifier') && !document.querySelector('fieldset')?.disabled"), '须等待旧Cookie清理/提醒确认后再登录')
}

try {
  viewer = await browser('viewer')
  const version = await viewer.call('Browser.getVersion')
  await viewer.call('Emulation.setTimezoneOverride', { timezoneId: 'America/Los_Angeles' })
  if (restart) {
    await viewer.login('Review_长资料', password); await detail(viewer)
    const current = await data(viewer)
    expect(current.plans.length === 2 && current.registration === null, '重启后多人共享/第三人本人区错误')
    expect(current.plans[0].email === 'shared-current-contact23@example.org' && current.plans.every(p => !p.member_disabled), '重启未保持当前联系/资格')
    const firstRun = JSON.parse(await readFile(path.join(output, 'result.json'), 'utf8'))
    expect(JSON.stringify(current.plans) === JSON.stringify(firstRun.finalPlans), '重启后共享原记录改变')
    await viewer.screenshot('restart-current-plans')
    await saveJSON('restart', { version, plans: current.plans, passed: true })
  } else {
    owner = await browser('owner'); other = await browser('other'); head = await browser('head')
    await owner.login('Review_甲', password); await other.login('Review_乙', password)
    await viewer.login('Review_长资料', password); await head.login('Review_主管', password)
    const own = await create(owner, 0), second = await create(other, 0, 'at'), otherTarget = await create(owner, 1)
    execFileSync(python, [path.resolve('scripts/verify_shared_server_plans_runtime.py'), '--rendering-note-fixture', '--workspace', workspace], { windowsHide: true, env: process.env, stdio: 'pipe' })
    await viewer.navigate('/servers')
    await until(() => viewer.evaluate(`!!document.querySelector('a[href="/servers/${targets[0].id}"]')`))
    await viewer.evaluate(`document.querySelector('a[href="/servers/${targets[0].id}"]').focus()`); await viewer.key('Enter', 'Enter', 13)
    await until(() => viewer.evaluate("!!document.querySelector('.shared-plans')"))
    const positive = await data(viewer)
    expect(positive.registration === null && positive.plans.length === 2, '第三人不应要求先登记')
    expect(positive.plans[0].id === own.id && positive.plans[1].id === second.id && positive.plans.every(p => p.server_id === targets[0].id), '共享串人或串服务器')
    expect(await viewer.evaluate("document.querySelectorAll('.shared-plans tbody tr').length===2 && !document.querySelector('.shared-plans button') && !document.querySelector('.shared-plans .status-tag') && !window.badShared"), '共享表/只读/转义/本人标识错误')
    expect(await viewer.evaluate("document.querySelector('.shared-plans').innerText.includes('虚构既有计划说明 <script>window.badShared=true</script>') && !window.badShared"), '既有说明未完整转义显示')
    expect(await viewer.evaluate("document.querySelector('a.navigation[href=\"/servers\"]').classList.contains('selected') && document.querySelector('.saved-registration')===null && !!document.getElementById('expected_end_at')"), '导航或第三人本人区错误')
    for (const item of positive.plans) {
      const contact = (await viewer.api('/api/platform-accounts/lookup?platform_account=' + encodeURIComponent(item.platform_account))).body.data.contact
      expect(['platform_account', 'research_group', 'email', 'member_disabled'].every(k => contact[k] === item[k]), 'P07/P08不同源或串人')
    }
    await refresh(owner)
    expect(await owner.evaluate("document.querySelectorAll('.shared-plans .status-tag').length===1 && document.querySelector('.shared-plans .status-tag').textContent==='我'"), '本人没有按稳定账号标我')
    expect(await viewer.evaluate("Intl.DateTimeFormat().resolvedOptions().timeZone==='America/Los_Angeles' && document.querySelector('.shared-plans').innerText.includes('2090/01/02 03:04:05.123') && document.querySelector('.shared-plans').innerText.includes('北京时间')"), '非北京时间浏览器未按北京显示')
    await viewer.screenshot('third-member-1280')
    checks.push('管理员真实新增→两独立成员通过P07创建→第三成员无本人登记仍从清单键盘进入读两行；P08同源、稳定ID我、跨目标隔离、非北京时区')
    checks.push('既有计划说明仅明确合法渲染fixture，完整转义显示；不计2.5真实更新或延期说明规则')
    for (const [width, height] of [[1280, 720], [1440, 900], [900, 720], [640, 720]]) {
      await viewer.call('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false })
      expect(await viewer.evaluate(`innerWidth===${width} && devicePixelRatio===1 && document.documentElement.scrollWidth<=innerWidth`), '整页溢出或缩放错误')
      await viewer.evaluate("document.querySelector('.shared-plans .table-scroll').focus()")
      expect(await viewer.evaluate("document.activeElement.classList.contains('table-scroll') && getComputedStyle(document.activeElement).outlineWidth==='2px'"), '表格键盘焦点不可见')
      await viewer.key('ArrowRight', 'ArrowRight', 39)
      await viewer.screenshot('table-' + width)
    }
    await viewer.call('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false })
    await viewer.evaluate("document.querySelector('main a[href=\"/servers\"]').focus()"); await viewer.key('Enter', 'Enter', 13)
    await until(() => viewer.evaluate("document.querySelector('h1').textContent==='服务器列表'")); await detail(viewer, 2)
    expect(await viewer.evaluate("document.querySelector('.shared-plans').innerText.includes('暂无未结束登记') && !document.querySelector('.shared-plans tbody')"), '真实空结果错误')
    const short = new Date(Date.now() + 10000 + 8 * 3600000).toISOString().slice(0, 19)
    const dueBefore = await create(owner, 3, 'at', short)
    await detail(viewer, 3)
    expect(Date.parse((await data(viewer, 3)).server_now) < Date.parse(dueBefore.expected_end_at), '到时前置已错过')
    expect(await viewer.evaluate("!document.querySelector('.shared-plans .registration-warning')"), '未到时误报')
    await until(() => viewer.evaluate("document.querySelector('.shared-plans').innerText.includes('已过预计时间，待本人更新')"), '恰到后页面未派生提示')
    const dueAfter = (await data(viewer, 3)).registration
    // 第三人本人区为空；用原拥有者端回读完整原条证明只读及到时不写。
    expect(dueAfter === null && JSON.stringify((await data(owner, 3)).registration) === JSON.stringify(dueBefore), '到时更改原登记或串本人')
    await viewer.screenshot('shared-overdue'); await detail(viewer)
    expect(await viewer.evaluate("!document.querySelector('.shared-plans tr:first-child .registration-warning')"), 'unknown不应随时间过期')
    checks.push('1280/1440/900/640、局部宽表/可见焦点/键盘返回；真实空表；真实短期预计前与到时页面提示、原行保持、unknown不过期')
    // R22-01共享表接入后的同目标双核实交错。
    for (const event of ['focus', 'pageshow']) {
      await viewer.evaluate(`window.contextFetch=window.fetch;window.contexts23=0;window.contextHeld23=false;
        window.fetch=async(...args)=>{const response=await window.contextFetch(...args);if(args[0]==='/api/auth/context'&&++window.contexts23===1){window.contextHeld23=true;await new Promise(resolve=>window.releaseContext23=resolve)}return response};
        [...document.querySelectorAll('button')].find(b=>b.textContent==='核对已保存结果').click()`)
      await until(() => viewer.evaluate('window.contextHeld23'))
      expect(await viewer.evaluate("!document.querySelector('.shared-plans')"), '核实中呈现旧共享表')
      await viewer.evaluate(`window.dispatchEvent(new Event(${JSON.stringify(event)}))`)
      await until(() => viewer.evaluate("window.contexts23>=2 && document.body.innerText.includes('当前登录：')"))
      await viewer.evaluate('window.releaseContext23()')
      await until(() => viewer.evaluate("document.body.innerText.includes('本次读取已被新的身份核实打断') && !document.querySelector('.shared-plans')"))
      await viewer.evaluate('window.fetch=window.contextFetch'); await viewer.clickText('重试核对已保存结果')
      await until(() => viewer.evaluate("document.querySelectorAll('.shared-plans tbody tr').length===2"))
    }
    await viewer.evaluate(`window.errorFetch=window.fetch;window.fetch=async(...args)=>{if(args[0]==='/api/servers/${targets[0].id}')throw new TypeError('虚构读取失败');return window.errorFetch(...args)};[...document.querySelectorAll('button')].find(b=>b.textContent==='核对已保存结果').click()`)
    await until(() => viewer.evaluate("document.body.innerText.includes('未能完整读取服务器和各成员计划') && !document.querySelector('.shared-plans') && !document.querySelector('button[type=submit]')"))
    await viewer.screenshot('read-failure'); await viewer.evaluate('window.fetch=window.errorFetch')
    await viewer.clickText('重试核对已保存结果'); await until(() => viewer.evaluate("!!document.querySelector('.shared-plans')"))
    await viewer.evaluate("window.errorFetch=window.fetch;window.fetch=async(...args)=>{if(args[0]==='/api/auth/context')throw new TypeError('虚构核实失败');return window.errorFetch(...args)};window.dispatchEvent(new Event('focus'))")
    await until(() => viewer.evaluate("document.body.innerText.includes('未能核实当前身份') && !document.querySelector('.shared-plans')"))
    expect(await viewer.evaluate("!document.body.innerText.includes('资格已撤销')"), '核实网络失败误报撤销')
    await viewer.evaluate('window.fetch=window.errorFetch'); await viewer.clickText('核对当前登录状态')
    await until(() => viewer.evaluate("!!document.querySelector('.shared-plans')"))
    await holdDetail(viewer)
    await viewer.evaluate("document.querySelector('main a[href=\"/servers\"]').click()")
    await until(() => viewer.evaluate(`!!document.querySelector('a[href="/servers/${targets[1].id}"]')`))
    await viewer.evaluate(`document.querySelector('a[href="/servers/${targets[1].id}"]').click()`)
    await until(() => viewer.evaluate("document.querySelectorAll('.shared-plans tbody tr').length===1"))
    await releaseDetail(viewer)
    expect((await data(viewer, 1)).plans[0].id === otherTarget.id && await viewer.evaluate(`document.querySelector('.shared-plans tbody tr').dataset.registrationId==='${otherTarget.id}'`), 'S晚响应回填T')
    checks.push('focus/pageshow核实交错隐藏共享并可重试；读取/身份网络异常可恢复不报空/撤销；S晚响应不填T')
    await detail(viewer); await detail(other)
    restricted = await browser('restricted'); await zeroLeak(restricted, 'anonymous', 401)
    for (const account of JSON.parse(await readFile(path.join(workspace, 'shared-restricted.json'), 'utf8'))) {
      await restricted.login(account.name, password); await zeroLeak(restricted, account.state, 403); await restricted.api('/api/auth/logout', {})
    }
    // 撤销被查询者并同时使该查询者本人的旧在途页失权。
    await holdDetail(other)
    expect((await head.api(`/api/management/members/${second.account_id}/revoke`, {})).status === 200, '撤销失败')
    await other.evaluate("window.dispatchEvent(new Event('pagehide'));window.dispatchEvent(new Event('pageshow'))")
    await until(() => other.evaluate("location.pathname==='/login' && !!document.querySelector('dialog[open]')"))
    await releaseDetail(other)
    expect(await other.evaluate("!document.querySelector('.shared-plans') && !document.body.innerText.includes('review-fictional-1@example.org')"), '撤销后旧响应恢复共享')
    await other.screenshot('revoked-old-response')
    await refresh(viewer)
    expect(await viewer.evaluate("document.querySelector('.shared-plans').innerText.includes('成员已停用，实际使用情况未确认') && document.querySelector('.shared-plans').innerText.includes('review-fictional-2@example.org')"), '撤销遗留被隐藏或邮箱丢失')
    await other.clickText('查看成员资格'); await until(() => other.evaluate("!document.querySelector('dialog[open]')"))
    await zeroLeak(other, 'revoked', 403)
    expect((await other.api('/api/me/membership-application', { platform_account: 'UnverifiedSharedDraft23', research_group: '虚构未核对草稿23', expected_version: 2 })).status === 200, '原账号重申失败')
    await zeroLeak(other, 'reapply_pending', 403)
    await refresh(viewer)
    expect(await viewer.evaluate("!document.querySelector('.shared-plans').innerText.includes('UnverifiedSharedDraft23')"), '待审草稿公开')
    expect((await head.api(`/api/management/members/applications/${second.account_id}/review`, { decision: 'rejected', expected_version: 3, reason: '虚构补正核对' })).status === 200, '重申拒绝失败')
    await zeroLeak(other, 'reapply_rejected', 403)
    const history = await other.call('Page.getNavigationHistory')
    const prior = history.entries.slice(0, history.currentIndex).reverse().find(e => e.url === base + `/servers/${targets[0].id}`)
    expect(!!prior, '缺真实历史目标')
    await other.call('Page.navigateToHistoryEntry', { entryId: prior.id })
    await until(() => other.evaluate("document.body.innerText.includes('当前无权读取服务器及登记') && !document.querySelector('.shared-plans')"))
    await other.screenshot('back-rejected')
    expect((await other.api('/api/me/membership-application', { platform_account: 'ReviewPlatform_B', research_group: '虚构重新核对组23', expected_version: 4 })).status === 200, '补正失败')
    expect((await head.api(`/api/management/members/applications/${second.account_id}/review`, { decision: 'approved', expected_version: 5, reason: '' })).status === 200, '重新批准失败')
    await detail(other); await refresh(viewer)
    expect((await data(other)).registration.id === second.id && (await data(viewer)).plans.every(p => !p.member_disabled), '重审改变归属或未刷新资格')
    const duplicate = await other.api(`/api/servers/${targets[0].id}/registrations`, { estimate_kind: 'unknown' })
    expect(duplicate.status === 409 && duplicate.body.data.registration.id === second.id, '重申恢复后重复创建未保留原条')
    checks.push('真实撤销遗留/当前邮箱、被撤销查询者旧响应丢弃/后退拒绝、重申待审/拒绝草稿不公开、再获批原ID和唯一性保持')
    // 当前资料/邮箱均走原真实业务；Mock能力只在隔离后端临时文件，不输出到证据。
    const beforeIdentity = (await data(owner)).registration
    mutate('profile'); await refresh(viewer)
    expect(await viewer.evaluate("document.querySelector('.shared-plans').innerText.includes('SharedCurrent23 <script>') && !window.badShared"), '关联核对未生效或未转义')
    mutate('email-start'); await refresh(viewer)
    expect((await data(viewer)).plans[0].email === 'review-fictional-1@example.org', '新邮箱未验证提前公开')
    mutate('email-complete'); await refresh(viewer)
    const currentContact = (await data(viewer)).plans[0]
    expect(currentContact.email === 'shared-current-contact23@example.org', '邮箱完成后未取当前地址')
    const lookup = (await viewer.api('/api/platform-accounts/lookup?platform_account=' + encodeURIComponent(currentContact.platform_account))).body.data.contact
    expect(['platform_account', 'research_group', 'email', 'member_disabled'].every(k => lookup[k] === currentContact[k]), '当前长资料P07/P08不一致')
    await refresh(owner)
    expect(await owner.evaluate("document.querySelectorAll('.shared-plans .status-tag').length===1"), '换邮箱/资料使我标识丢失')
    await viewer.screenshot('current-long-contact')
    mutate('reset-owner')
    await owner.evaluate("window.dispatchEvent(new Event('pagehide'));window.dispatchEvent(new Event('pageshow'))")
    await until(() => owner.evaluate("location.pathname==='/login' && !!document.querySelector('dialog[open]')"))
    await resetNotice(owner); await owner.login('shared-current-contact23@example.org', newPassword); await detail(owner)
    expect(JSON.stringify((await data(owner)).registration) === JSON.stringify(beforeIdentity), '身份维护改变原登记')
    // 另一个查询者密码重置时，合法旧快照的晚响应仍不可回填。
    await holdDetail(other); mutate('reset-other')
    await other.evaluate("window.dispatchEvent(new Event('pagehide'));window.dispatchEvent(new Event('pageshow'))")
    await until(() => other.evaluate("location.pathname==='/login' && !!document.querySelector('dialog[open]')"))
    await releaseDetail(other)
    expect(await other.evaluate("!document.querySelector('.shared-plans')"), '密码重置后旧响应回填')
    await zeroLeak(other, 'reset', 401)
    await resetNotice(other); await other.login('Review_乙', newPassword); await detail(other)
    expect((await data(other)).registration.id === second.id, '新密码未读回原登记')
    await refresh(viewer)
    const finalPlans = (await data(viewer)).plans
    expect(finalPlans[0].email === currentContact.email && finalPlans[0].id === own.id && finalPlans[1].id === second.id, '最终共享归属或联系不正确')
    checks.push('真实关联核对/邮箱验证前后/Mock找回→旧登录失效→新邮箱新密码原ID；密码重置晚响应保护和R22-02提醒等待')
    expect(await viewer.evaluate("localStorage.length===0 && sessionStorage.length===0 && !location.search && !location.hash && !window.badShared"), '持久存储/URL/转义失败')
    expect(await viewer.evaluate("(async()=>!(await navigator.serviceWorker.getRegistrations()).length && !(await caches.keys()).length)()"), '共享资料进入service worker或CacheStorage')
    const contrast = await viewer.evaluate(`(()=>{const rgb=h=>h.match(/[0-9a-f]{2}/gi).map(x=>parseInt(x,16)/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4);const l=h=>{const v=rgb(h);return .2126*v[0]+.7152*v[1]+.0722*v[2]};const ratio=(a,b)=>(Math.max(l(a),l(b))+.05)/(Math.min(l(a),l(b))+.05);return {text:ratio('f1f5fc','192338'),muted:ratio('b5c1d7','192338'),focus:ratio('b4b9ff','192338'),warning:ratio('ffd28a','493a28')}})()`)
    expect(contrast.text >= 4.5 && contrast.muted >= 4.5 && contrast.warning >= 4.5 && contrast.focus >= 3, '正式tokens相关对比度不符合目标')
    const positives = { third_member: positive, final_plans: finalPlans }
    await saveJSON('result', { version, checks, nfr1, positives, finalPlans, contrast, browser_timezone: 'America/Los_Angeles', passed: true, real_mail_attempts: 0, human_acceptance: null })
  }
} catch (error) {
  for (const [label, b] of [['viewer', viewer], ['owner', owner], ['other', other]]) if (b) await b.screenshot('failure-' + label)
  await saveJSON('failure', { checks, nfr1, error: error.message })
  throw error
} finally {
  for (const b of browsers.reverse()) await b.close()
}

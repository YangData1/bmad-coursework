// 2.4：实际稳定Edge/CDP，独立Cookie，真实页面创建与结束；只访问本机虚构环境。
import { readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { open, until, expect } from './usage_registration_edge_helpers.mjs'
const [base, output, workspace, python, restart] = process.argv.slice(2)
if (!path.resolve(workspace).startsWith(path.resolve('.analysis/review-isolated-')) || !process.env.END_TEST_PASSWORD) throw new Error('只允许2.4虚构隔离环境')
const password = process.env.END_TEST_PASSWORD
const targets = JSON.parse(await readFile(path.join(workspace, 'end-targets.json'), 'utf8'))
const browsers = [], checks = [], ended = [], opens = []
async function browser(label) { const b = await open(base, path.join(output, label)); browsers.push(b); return b }
async function detail(b, index) {
  await b.navigate(`/servers/${targets[index].id}`)
  await until(() => b.evaluate("!!document.querySelector('.shared-plans') && !document.documentElement.classList.contains('identity-unverified')"))
}
async function data(b, index) { const r = await b.api(`/api/servers/${targets[index].id}`); expect(r.status === 200 && r.cache === 'no-store', '有效成员应可读取且no-store'); return r.body.data }
async function create(b, index, kind = 'unknown') {
  await detail(b, index)
  if (kind === 'unknown') { await b.evaluate("document.querySelector('input[value=unknown]').focus()"); await b.key(' ', 'Space', 32) }
  else await b.evaluate("const input=document.getElementById('expected_end_at');input.value='2090-01-02T03:04';input.dispatchEvent(new Event('input',{bubbles:true}))")
  await b.clickText('保存本人使用登记')
  await until(() => b.evaluate("!!document.getElementById('ask-end') && !document.getElementById('ask-end').disabled"), '创建后应可结束')
  return (await data(b, index)).registration
}
async function ask(b) {
  await b.clickText('结束本人登记')
  await until(() => b.evaluate("!!document.querySelector('dialog[open]') && document.activeElement.id==='cancel-end'"), '焦点应进入确认弹窗取消按钮')
}
async function confirm(b) {
  await b.clickText('确认结束本人登记')
  await until(() => b.evaluate("!document.querySelector('dialog[open]') && !!document.querySelector('.shared-plans') && document.body.innerText.includes('原记录保留')"), '确认结束后明确保存反馈')
  expect(await b.evaluate("document.activeElement.id==='end-feedback'"), '成功后焦点应回本人结果区')
  expect(await b.evaluate("!document.getElementById('registration-feedback').innerText.includes('本人使用登记已保存')"), '结束后清除先前创建反馈')
}
const save = (name, value) => writeFile(path.join(output, name+'.json'), JSON.stringify(value, null, 2))
try {
  const owner = await browser('owner'), version = await owner.call('Browser.getVersion')
  await owner.login('Review_甲', password)
  if (restart) {
    const old = JSON.parse(await readFile(path.join(output, 'result.json'), 'utf8'))
    for (const record of old.ended) {
      const r = await owner.api(`/api/registrations/${record.id}`)
      expect(r.status === 200 && r.body.data.registration.ended_at === record.ended_at, '重启后原终态/时刻保持')
    }
    await detail(owner, 0)
    expect((await data(owner, 0)).registration.id === old.open[0].id, '重启后新登记仍存在')
    await owner.screenshot('restart-original-and-new')
    await save('restart', { version, passed: true })
  } else {
    const other = await browser('other'), viewer = await browser('viewer'), owner2 = await browser('owner-second'), head = await browser('head')
    await other.login('Review_乙', password); await viewer.login('Review_长资料', password)
    await owner2.login('Review_甲', password); await head.login('Review_主管', password)
    const r = await create(owner, 0, 'at'), otherR = await create(other, 0)
    await detail(viewer, 0); expect((await data(viewer, 0)).plans.length === 2, '第三人读取真实多人计划')
    await owner.evaluate(`window.endPosts=0;window.endFetch=window.fetch;window.fetch=(...args)=>{if(String(args[0]).endsWith('/end')&&args[1]?.method==='POST')window.endPosts++;return window.endFetch(...args)}`)
    await ask(owner)
    const modal = await owner.evaluate("document.querySelector('dialog[open]').innerText")
    expect(modal.includes(targets[0].name) && modal.includes('Review_甲') && modal.includes('2090') && modal.includes('实例／容器') && modal.includes('释放本人占用') && modal.includes('不能恢复'), '确认内容完整')
    expect(await owner.evaluate('window.badEnd!==true'), '用户文本必须转义')
    await owner.evaluate("window.endKeyTrace=[];document.querySelector('dialog[open]').addEventListener('keydown',e=>window.endKeyTrace.push({key:e.key,shift:e.shiftKey,prevented:e.defaultPrevented,active:document.activeElement.id}))")
    await owner.key('Tab', 'Tab', 9, 8)
    await save('keyboard-trace', await owner.evaluate('({trace:window.endKeyTrace,active:document.activeElement.id})'))
    await until(() => owner.evaluate("document.activeElement.id==='confirm-end'"), 'ShiftTab限制在弹窗')
    await owner.key('Tab', 'Tab', 9)
    expect(await owner.evaluate("document.activeElement.id==='cancel-end'"), 'Tab环回取消')
    await owner.screenshot('confirm-1280')
    for (const width of [1440, 900]) {
      await owner.call('Emulation.setDeviceMetricsOverride', { width, height: 720, deviceScaleFactor: 1, mobile: false })
      expect(await owner.evaluate("(()=>{let r=document.querySelector('dialog[open]').getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&r.height<=innerHeight})()"), '弹窗窄窗保持可操作')
      await owner.screenshot('confirm-'+width)
    }
    await owner.call('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false })
    await owner.key('Escape', 'Escape', 27)
    await until(() => owner.evaluate("!document.querySelector('dialog[open]') && document.activeElement.id==='ask-end'"))
    expect(await owner.evaluate('window.endPosts===0'), 'Escape取消零写')
    await ask(owner); await owner.clickText('取消'); expect(await owner.evaluate('window.endPosts===0'), '取消按钮零写')
    await ask(owner); await confirm(owner)
    expect(await owner.evaluate('window.endPosts===1'), '确认只写一次')
    const terminal = (await owner.api(`/api/registrations/${r.id}`)).body.data.registration; ended.push(terminal)
    expect((await data(viewer, 0)).plans.length === 1 && (await data(viewer, 0)).plans[0].id === otherR.id, '其他成员保持')
    await detail(viewer, 0); await viewer.screenshot('shared-after-end')
    const n = await create(owner, 0); opens.push(n, otherR)
    expect(n.id !== r.id, '再次创建必须新ID')
    const repeat = await owner.api(`/api/registrations/${r.id}/end`, {})
    expect(repeat.body.code === 'ALREADY_ENDED' && JSON.stringify(repeat.body.data.registration) === JSON.stringify(terminal), '重复不改终态')
    expect((await data(owner, 0)).registration.id === n.id, '旧请求不得结束新条')
    checks.push('AC01-06/13/14：两成员真实创建、第三人查看、长目标/at弹窗、Tab/取消零写/确认/共享移除/新建/旧ID')
    // 响应已提交后丢失：先给未知，再由原ID只读核对；不自动重放。
    const unknown = await create(owner, 2)
    await owner.evaluate(`window.unknownPosts=0;window.unknownFetch=window.fetch;window.fetch=async(...args)=>{const response=await window.unknownFetch(...args);if(String(args[0]).endsWith('/end')&&args[1]?.method==='POST'){window.unknownPosts++;throw new TypeError('虚构响应丢失')}return response}`)
    await ask(owner); await owner.clickText('确认结束本人登记')
    await until(() => owner.evaluate("document.body.innerText.includes('暂未确认提交结果') && !!document.querySelector('.shared-plans')"))
    await owner.screenshot('unknown-original-id')
    await owner.evaluate('window.fetch=window.unknownFetch')
    await owner.clickText('按原登记编号核对结束结果')
    await until(() => owner.evaluate("document.body.innerText.includes('原记录保留') && !!document.querySelector('.shared-plans')"))
    expect(await owner.evaluate('window.unknownPosts===1'), '不自动重放写')
    ended.push((await owner.api(`/api/registrations/${unknown.id}`)).body.data.registration)
    // 原结束响应晚到，新条从独立浏览器会话真实创建。
    const late = await create(owner, 3)
    await owner.evaluate(`window.lateFetch=window.fetch;window.heldEnd=false;window.fetch=async(...args)=>{const response=await window.lateFetch(...args);if(String(args[0]).endsWith('/end')&&args[1]?.method==='POST'){window.heldEnd=true;await new Promise(resolve=>window.releaseEnd=resolve)}return response}`)
    await ask(owner); await owner.clickText('确认结束本人登记')
    await until(() => owner.evaluate('window.heldEnd'))
    const newLate = await owner2.api(`/api/servers/${targets[3].id}/registrations`, { estimate_kind: 'unknown', expected_end_at: null })
    expect(newLate.status === 201, '旧结束已提交后另一独立本人会话可新建')
    await owner.evaluate('window.fetch=window.lateFetch;window.releaseEnd()')
    await until(() => owner.evaluate("document.body.innerText.includes('原记录保留') && !!document.getElementById('ask-end')"))
    expect((await data(owner, 3)).registration.id === newLate.body.data.registration.id, '晚R响应不移除N')
    opens.push(newLate.body.data.registration)
    ended.push((await owner.api(`/api/registrations/${late.id}`)).body.data.registration)
    // unknown计划/真实空表，弹窗不要求先补预计。
    const empty = await create(owner, 1)
    await ask(owner); expect(await owner.evaluate("document.querySelector('dialog[open]').innerText.includes('无法预计')"), 'unknown确认')
    await confirm(owner); expect((await data(owner, 1)).plans.length === 0, '真实空表')
    expect(await owner.evaluate("document.querySelector('.shared-plans').innerText.includes('暂无未结束登记')"), '空表只表达无登记')
    ended.push((await owner.api(`/api/registrations/${empty.id}`)).body.data.registration)
    await owner.screenshot('unknown-ended-empty')
    // 当前所有权及CSRF，即便head也不能代结束。
    for (const actor of [other, head]) {
      expect((await actor.api(`/api/registrations/${n.id}`)).status === 403, '他人不能核对原ID')
      expect((await actor.api(`/api/registrations/${n.id}/end`, {})).status === 403, 'head无代结束权')
    }
    const csrf = await owner.evaluate(`(async()=>{const r=await fetch('/api/registrations/${n.id}/end',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});return {status:r.status,body:await r.json()}})()`)
    expect(csrf.body.code === 'CSRF_INVALID' && csrf.status === 422, 'CSRF缺失拒绝')
    // 原弹窗遇资格撤销：切回清共享，旧确认不提交，无权核对零数据。
    await detail(owner, 0); await ask(owner)
    const revoked = await head.api(`/api/management/members/${n.account_id}/revoke`, {})
    expect(revoked.status === 200, '真实撤销API')
    await owner.evaluate("window.dispatchEvent(new Event('focus'))")
    await until(() => owner.evaluate("location.pathname==='/login' && !!document.querySelector('dialog[open]')"))
    expect(await owner.evaluate("!document.getElementById('confirm-end') && !document.querySelector('.shared-plans')"), '失权关闭操作及共享')
    for (const rid of [r.id, n.id]) {
      const denied = await owner.api(`/api/registrations/${rid}`)
      expect(denied.status === 403 && !denied.body.data, '撤销后原结果不泄露')
    }
    // 为重启检查通过真实原账号重申/审核恢复普通成员；不触及角色功能。
    expect((await owner.api('/api/me/membership-application', { platform_account: 'ReviewPlatform_A', research_group: '虚构2.4重新核对', expected_version: 2 })).status === 200, '真实重申')
    expect((await head.api(`/api/management/members/applications/${n.account_id}/review`, { decision: 'approved', expected_version: 3, reason: '' })).status === 200, '真实重审')
    checks.push('AC05/11：已提交丢响应→原ID只读核对；独立本人会话新建N→R响应晚到保持N；unknown真实空表')
    checks.push('AC06/07/13：当前本人/CSRF/head归属拒绝；真实撤销时关闭旧弹窗/清共享→原ID拒绝→真实重申重审')
    expect(await viewer.evaluate('localStorage.length===0 && sessionStorage.length===0'), '共享结果不入持久存储')
    await save('result', { version, viewport: '1280x720@1,1440x720@1,900x720@1', checks, ended, open: opens,
      real_business: true, real_mail_attempts: 0, autodl_operations: 0, human_acceptance: null, passed: true })
  }
} catch (error) {
  await save('failure', { error: error.message, checks, human_acceptance: null })
  for (let i = 0; i < browsers.length; i++) try { await browsers[i].screenshot('failure-'+i) } catch {}
  throw error
} finally { for (const b of browsers.reverse()) await b.close() }

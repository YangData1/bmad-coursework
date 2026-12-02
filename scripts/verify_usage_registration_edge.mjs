import { readFile, writeFile } from 'node:fs/promises'
import { execFileSync } from 'node:child_process'
import path from 'node:path'
import { open, until, expect, pause } from './usage_registration_edge_helpers.mjs'

const [base, output, workspace, python, restart] = process.argv.slice(2)
if (!path.resolve(workspace).startsWith(path.resolve('.analysis/review-isolated-')) || !process.env.USAGE_TEST_PASSWORD) throw new Error('只允许新虚构副本')
const password = process.env.USAGE_TEST_PASSWORD
const targets = JSON.parse(await readFile(path.join(workspace, 'usage-targets.json'), 'utf8'))
const checks = []
let member, other, head, restricted
const nfr1 = []
async function zeroLeak(browser, identity, expectedStatus) {
  const markers = ['review-fictional-1@example.org', '虚构课题组甲', '2090-01-01T19:04']
  for (const route of ['/servers', `/servers/${targets[0].id}`, '/platform-accounts']) {
    await browser.navigate(route)
    await until(() => browser.evaluate("!document.body.innerText.includes('正在核实当前身份') && (document.body.innerText.includes('当前无权') || document.body.innerText.includes('当前无共享查找权限') || location.pathname==='/login')"), '无资格页面未进入拒绝状态：' + identity + route)
    const text = await browser.evaluate('document.body.innerText')
    expect(markers.every(marker => !text.includes(marker)), '无资格页面泄露共享标记')
    nfr1.push({ identity, page: route, leaked_fields: 0 })
  }
  for (const route of ['/api/servers', `/api/servers/${targets[0].id}`, `/api/servers/${targets[0].id}/registrations/mine`, '/api/platform-accounts/lookup?platform_account=ReviewPlatform_A']) {
    const result = await browser.api(route)
    expect(result.status === expectedStatus && !result.body.data && markers.every(marker => !JSON.stringify(result.body).includes(marker)), '无资格API泄露或错误授权')
    nfr1.push({ identity, api: route, status: result.status, code: result.body.code, leaked_fields: 0 })
  }
}
async function detail(browser, index) {
  await browser.navigate(`/servers/${targets[index].id}`)
  await until(() => browser.evaluate("document.body.innerText.includes('我的登记') && !document.body.innerText.includes('正在核实当前身份')"), '详情未就绪')
}
async function saved(browser) { await until(() => browser.evaluate("document.body.innerText.includes('本人已保存的未结束登记')"), '未显示保存记录') }
async function unknown(browser) {
  await browser.evaluate("document.querySelector('input[value=unknown]').focus()")
  await browser.key(' ', 'Space', 32); await browser.key('Tab', 'Tab', 9)
  expect(await browser.evaluate("document.activeElement.type==='submit'"), '选择无法预计后Tab应到保存')
  await browser.key('Enter', 'Enter', 13)
  await saved(browser)
}
try {
  member = await open(base, output)
  const version = await member.call('Browser.getVersion')
  if (restart) {
    await member.login('Review_甲', '虚构重置Usage_22')
    await detail(member, 0); await saved(member)
    const result = await member.api(`/api/servers/${targets[0].id}`)
    expect(result.body.data.registration.estimate_kind === 'unknown', '重启未保持原登记')
    await member.screenshot('restart-persisted')
    await writeFile(path.join(output, 'restart.json'), JSON.stringify({ version, persisted: result.body.data, passed: true }, null, 2))
  } else {
    await member.login('Review_甲', password)
    // 列表以真实名称链接和键盘进入；长文本按Vue插值转义。
    await member.navigate('/servers')
    await until(() => member.evaluate(`!!document.querySelector('a[href="/servers/${targets[0].id}"]')`))
    await member.evaluate(`document.querySelector('a[href="/servers/${targets[0].id}"]').focus()`)
    await member.key('Enter', 'Enter', 13)
    await until(() => member.evaluate("!!document.getElementById('expected_end_at')"))
    expect(await member.evaluate("!window.badUsage && document.querySelector('h2').textContent.includes('<script>') && document.querySelector('a.navigation[href=\"/servers\"]').classList.contains('selected')"), '目标完整名、转义或导航异常')
    await member.clickText('保存本人使用登记')
    await until(() => member.evaluate("document.activeElement.id==='expected_end_at' && document.getElementById('expected_end_at-error')"))
    expect(await member.evaluate("document.getElementById('expected_end_at').getAttribute('aria-describedby').includes('expected_end_at-error')"), '错误未关联字段')
    await member.screenshot('field-error-1280')
    // 先以键盘选择无法预计并提交；具体日期段随后独立验证。
    await unknown(member)
    const first = (await member.api(`/api/servers/${targets[0].id}`)).body.data.registration
    // R22-01：与App真实focus/pageshow处理器交错，最新context先完成。
    for (const event of ['focus', 'pageshow']) {
      await member.evaluate(`window.overlapFetch=window.fetch;window.overlapContexts=0;window.overlapPosts=0;window.overlapHeld=false;
        window.fetch=async(...args)=>{const response=await window.overlapFetch(...args);
          if(args[1]?.method==='POST'&&args[0].endsWith('/registrations'))window.overlapPosts++;
          if(args[0]==='/api/auth/context'&&++window.overlapContexts===1){window.overlapHeld=true;await new Promise(resolve=>window.releaseOverlap=resolve)}
          return response};[...document.querySelectorAll('button')].find(b=>b.textContent==='核对已保存结果').click()`)
      await until(() => member.evaluate('window.overlapHeld'))
      await member.evaluate(`window.dispatchEvent(new Event(${JSON.stringify(event)}))`)
      await until(() => member.evaluate("window.overlapContexts>=2 && document.body.innerText.includes('当前登录：')"))
      await member.evaluate('window.releaseOverlap()')
      await until(() => member.evaluate("document.body.innerText.includes('本次读取已被新的身份核实打断') && [...document.querySelectorAll('button')].some(b=>b.textContent==='重试核对已保存结果')"), 'R22-01核实重叠后没有明确重试')
      expect(await member.evaluate("!document.body.innerText.includes('本人已保存的未结束登记') && !document.querySelector('button[type=submit]') && window.overlapPosts===0"), '过时内容泄露或重放POST')
      await member.screenshot('overlap-retry-' + event)
      await member.evaluate('window.fetch=window.overlapFetch')
      await member.clickText('重试核对已保存结果'); await saved(member)
      expect((await member.api(`/api/servers/${targets[0].id}`)).body.data.registration.id === first.id, '重试改变原登记')
    }
    checks.push('R22-01真实focus/pageshow重叠：过时响应丢弃→明确重试→读回原ID；无登记POST')
    const duplicate = await member.api(`/api/servers/${targets[0].id}/registrations`, { estimate_kind: 'at', expected_end_at: '2090-01-01T01:00+08:00' })
    expect(duplicate.status === 409 && duplicate.body.data.registration.id === first.id, '重复创建未指向原记录')
    checks.push('真实清单→完整目标/转义/导航；键盘字段错误焦点、unknown直接提交、重复原记录不覆盖')
    for (const [width, height] of [[1280, 720], [1440, 900], [900, 720], [640, 720]]) {
      await member.call('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false })
      expect(await member.evaluate(`innerWidth===${width} && devicePixelRatio===1 && document.documentElement.scrollWidth<=innerWidth`), '窗口溢出或缩放不符')
      await member.screenshot('saved-' + width)
    }
    await member.call('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false })
    await member.call('Page.reload'); await saved(member)
    expect((await member.api(`/api/servers/${targets[0].id}`)).body.data.registration.id === first.id, '刷新记录改变')
    other = await open(base, path.join(output, 'other')); await other.login('Review_乙', password)
    await detail(other, 0); await unknown(other)
    expect((await other.api(`/api/servers/${targets[0].id}`)).body.data.registration.account_id !== first.account_id, '不同成员串号')
    await detail(member, 1)
    await member.evaluate(`const input=document.getElementById('expected_end_at');input.value='2090-01-02T03:04';input.dispatchEvent(new Event('input',{bubbles:true}));input.focus()`)
    await member.key('ArrowUp', 'ArrowUp', 38)
    const typed = await member.evaluate("document.getElementById('expected_end_at').value")
    expect(typed !== '2090-01-02T03:04', '原生日期字段未响应键盘编辑')
    // datetime-local的Tab会遍历日期段和日历图标，不假定一次Tab就到提交。
    for (let i = 0; i < 10 && !(await member.evaluate("document.activeElement.type==='submit'")); i++) await member.key('Tab', 'Tab', 9)
    expect(await member.evaluate("document.activeElement.type==='submit'"), '日期段后Tab未到保存')
    await member.key('Enter', 'Enter', 13); await saved(member)
    const specific = (await member.api(`/api/servers/${targets[1].id}`)).body.data.registration
    expect(specific.expected_end_at === new Date(typed + '+08:00').toISOString(), '北京时间转换错误')
    checks.push('1280×720/100%、1440、900/640、长名完整；刷新同ID；独立成员同台成功；具体日期+08:00保存')
    // 明确已到的真实登记：页面真实创建短期预计，等待到时，不改库或浏览器时钟。
    await detail(member, 5)
    await member.evaluate(`const date=new Date(Date.now()+8000+8*3600000).toISOString().slice(0,19);const input=document.getElementById('expected_end_at');input.value=date;input.dispatchEvent(new Event('input',{bubbles:true}))`)
    await member.clickText('保存本人使用登记'); await saved(member)
    const beforeDue = (await member.api(`/api/servers/${targets[5].id}`)).body.data.registration
    await until(() => member.evaluate("document.body.innerText.includes('已过预计时间，待本人更新')"), '到时未派生提示')
    expect(JSON.stringify((await member.api(`/api/servers/${targets[5].id}`)).body.data.registration) === JSON.stringify(beforeDue), '到时修改登记')
    await member.screenshot('overdue')
    checks.push('真实短期具体预计到时提示，原ID/version/updated_at/结束字段完整不变')
    await detail(member, 2)
    await member.evaluate(`window.originalFetch=window.fetch;window.usagePosts=0;window.fetch=async(...args)=>{const response=await window.originalFetch(...args);if(args[0].endsWith('/registrations')&&args[1]?.method==='POST'){window.usagePosts++;throw new TypeError('虚构响应丢失')}return response}`)
    await unknown(member)
    expect(await member.evaluate("window.usagePosts===1 && document.body.innerText.includes('已核对到本人已保存登记')"), '未知未核对或自动重放')
    await member.screenshot('unknown-checked')
    await member.evaluate('window.fetch=window.originalFetch')
    // 创建仍在途时换目标，新目标不能接收旧保存结果。
    await detail(member, 3)
    await member.evaluate(`window.originalFetch=window.fetch;window.held=false;window.fetch=async(...args)=>{const response=await window.originalFetch(...args);if(args[0].endsWith('/registrations')&&args[1]?.method==='POST'){window.held=true;await new Promise(resolve=>window.releaseUsage=resolve)}return response};document.querySelector('input[value=unknown]').click()`)
    await member.clickText('保存本人使用登记'); await until(() => member.evaluate('window.held'))
    await member.evaluate(`document.querySelector('a[href="/servers"]').click()`)
    await until(() => member.evaluate(`!!document.querySelector('a[href="/servers/${targets[4].id}"]')`))
    await member.evaluate(`document.querySelector('a[href="/servers/${targets[4].id}"]').click();window.releaseUsage();window.fetch=window.originalFetch`)
    await until(() => member.evaluate("document.body.innerText.includes('虚构读取失败服务器') && !!document.getElementById('expected_end_at')"))
    expect(await member.evaluate("!document.body.innerText.includes('本人已保存的未结束登记')"), '旧保存结果回填新目标')
    // 同一新目标读取故障与身份核实故障分开，均不显示旧结果或放行提交。
    await member.evaluate(`window.originalFetch=window.fetch;window.fetch=async(...args)=>{if(args[0]==='/api/servers/${targets[4].id}')throw new TypeError('虚构读取失败');return window.originalFetch(...args)};[...document.querySelectorAll('button')].find(b=>b.textContent==='核对已保存结果').click()`)
    await until(() => member.evaluate("document.body.innerText.includes('未能完整读取服务器和各成员计划') && !document.querySelector('button[type=submit]')"))
    await member.screenshot('read-error')
    await member.evaluate("window.fetch=window.originalFetch;[...document.querySelectorAll('button')].find(b=>b.textContent==='重试核对已保存结果').click()")
    await until(() => member.evaluate("!!document.getElementById('expected_end_at')"))
    await member.evaluate(`window.originalFetch=window.fetch;window.fetch=async(...args)=>{if(args[0]==='/api/auth/context')throw new TypeError('虚构身份失败');return window.originalFetch(...args)};window.dispatchEvent(new Event('focus'))`)
    await until(() => member.evaluate("document.body.innerText.includes('未能核实当前身份') && !document.body.innerText.includes('我的登记')"))
    expect(await member.evaluate("!document.body.innerText.includes('资格已撤销')"), '身份网络故障误报撤销')
    await member.evaluate("window.fetch=window.originalFetch;[...document.querySelectorAll('button')].find(b=>b.textContent==='核对当前登录状态').click()")
    await until(() => member.evaluate("!!document.getElementById('expected_end_at')"))
    await unknown(member)
    await detail(member, 6)
    expect(await member.evaluate("document.body.innerText.includes('服务器清单项已停用') && !document.querySelector('button[type=submit]')"), '停用前置仍允许创建')
    checks.push('未知结果GET原目标且仅一次POST；保存晚响应不填新目标；读取/身份故障不报空、不报撤销、不放行创建；停用拒绝')
    // 真实撤销使另一独立成员旧详情清空并进入原提醒。
    head = await open(base, path.join(output, 'head')); await head.login('Review_主管', password)
    restricted = await open(base, path.join(output, 'restricted'))
    await zeroLeak(restricted, 'anonymous', 401)
    for (const account of JSON.parse(await readFile(path.join(workspace, 'usage-restricted.json'), 'utf8'))) {
      await restricted.login(account.name, password)
      await zeroLeak(restricted, account.state, 403)
      await restricted.api('/api/auth/logout', {})
    }
    const revoked = await head.api(`/api/management/members/${first.account_id + 1}/revoke`, {})
    expect(revoked.status === 200, '真实撤销失败')
    await other.evaluate("window.dispatchEvent(new Event('pagehide'));window.dispatchEvent(new Event('pageshow'))")
    await until(() => other.evaluate("location.pathname==='/login' && !!document.querySelector('dialog[open]')"))
    expect(await other.evaluate("!document.body.innerText.includes('本人已保存的未结束登记')"), '撤销后仍显示登记')
    await other.screenshot('revoked-old-page')
    await other.clickText('查看成员资格')
    await zeroLeak(other, 'revoked', 403)
    expect((await other.api('/api/me/membership-application', { platform_account: 'ReviewPlatform_B', research_group: '虚构重申组', expected_version: 2 })).status === 200, '真实重申失败')
    await zeroLeak(other, 'reapply_pending', 403)
    expect((await head.api(`/api/management/members/applications/${first.account_id + 1}/review`, { decision: 'rejected', expected_version: 3, reason: '虚构待核对' })).status === 200, '重申拒绝失败')
    await zeroLeak(other, 'reapply_rejected', 403)
    const history = await other.call('Page.getNavigationHistory')
    const oldDetail = history.entries.slice(0, history.currentIndex).reverse().find(entry => entry.url === base + `/servers/${targets[0].id}`)
    expect(!!oldDetail, '未找到真实详情历史记录')
    await other.call('Page.navigateToHistoryEntry', { entryId: oldDetail.id })
    await until(() => other.evaluate("document.body.innerText.includes('当前无权读取服务器及登记') && !document.body.innerText.includes('本人已保存的未结束登记')"), '后退旧详情未重新拒绝')
    await other.screenshot('back-after-reapplication-rejected')
    checks.push('真实浏览器历史后退至原详情，重申未获批仍核实并拒绝，无旧登记回填')
    // 真实找回业务使当前成员旧页失效，随后新密码回读原登记。
    execFileSync(python, [path.resolve('scripts/verify_usage_registration_runtime.py'), '--reset-member', '--workspace', workspace], { windowsHide: true, env: process.env })
    await member.evaluate("window.dispatchEvent(new Event('pagehide'));window.dispatchEvent(new Event('pageshow'))")
    await until(() => member.evaluate("location.pathname==='/login' && !!document.querySelector('dialog[open]')"))
    expect(await member.evaluate("document.body.innerText.includes('新密码') && !document.body.innerText.includes('本人已保存的未结束登记')"), '重置提醒或清理错误')
    await member.screenshot('reset-old-page')
    // R22-02：在真实退出响应上设置同步闸门，验证等待的是可观察状态而非固定时长。
    await member.evaluate(`window.noticeFetch=window.fetch;window.noticeHeld=false;
      window.fetch=async(...args)=>{const response=await window.noticeFetch(...args);
        if(args[0]==='/api/auth/logout'){window.noticeHeld=true;await new Promise(resolve=>window.releaseNotice=resolve)}return response}`)
    await member.clickText('使用当前密码登录')
    // closeNotice包含异步旧Cookie清理；键盘事件返回不等于提醒已经确认。
    let noticeReady = false
    const noticeConfirmation = until(() => member.evaluate("!document.querySelector('dialog[open]') && !!document.getElementById('identifier') && !document.querySelector('fieldset')?.disabled"), '身份提醒确认尚未完成').then(() => { noticeReady = true })
    await until(() => member.evaluate('window.noticeHeld'))
    expect(!noticeReady && await member.evaluate("location.pathname==='/login' && !!document.querySelector('fieldset')?.disabled"), '提醒确认仍在途时不应开始新登录')
    await member.screenshot('notice-confirmation-pending')
    await member.evaluate('window.releaseNotice()')
    await noticeConfirmation
    await member.evaluate('window.fetch=window.noticeFetch')
    checks.push('R22-02真实旧Cookie清理响应闸门：提醒未确认时不导航，弹窗关闭且表单可用后才重新登录')
    await member.login('Review_甲', '虚构重置Usage_22'); await detail(member, 0); await saved(member)
    expect((await member.api(`/api/servers/${targets[0].id}`)).body.data.registration.id === first.id, '重置后登记丢失')
    expect(await member.evaluate('localStorage.length===0 && sessionStorage.length===0 && !location.search'), '敏感数据写入持久存储或URL')
    checks.push('真实撤销/密码重置后的旧详情清理与提醒；新密码回原ID；持久存储和URL无共享内容')
    await writeFile(path.join(output, 'result.json'), JSON.stringify({ version, checks, nfr1, first, specific, passed: true, native_date_segment_typing: { initial: '2090-01-02T03:04', after_arrow_up: typed, tab_to_submit: true } }, null, 2))
  }
} catch (error) {
  if (restricted) await restricted.screenshot('failure-restricted')
  if (member) { await member.screenshot('failure'); await writeFile(path.join(output, 'failure.json'), JSON.stringify({ checks, nfr1, error: error.message }, null, 2)) }
  throw error
} finally { for (const browser of [restricted, head, other, member]) if (browser) await browser.close() }

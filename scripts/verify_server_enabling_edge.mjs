// 2.8真实Edge：原对象生命周期、确认键盘、未知/悬挂/晚响应及当前授权。
import { readFile, writeFile } from 'node:fs/promises'
import { spawnSync } from 'node:child_process'
import path from 'node:path'
import { open, until, expect, pause } from './usage_registration_edge_helpers.mjs'
const [base, output, workspace, python, branch] = process.argv.slice(2)
if (!path.resolve(workspace).startsWith(path.resolve('.analysis/review-isolated-'))) throw new Error('只允许虚构副本')
const privateLogin = JSON.parse(await readFile(path.join(workspace, 'private-login.json'), 'utf8'))
const targets = JSON.parse(await readFile(path.join(workspace, 'enabling-targets.json'), 'utf8'))
const [S, T, U, V] = targets.servers, browsers = [], checks = []
const save = (name, value) => writeFile(path.join(output, name + '.json'), JSON.stringify(value, null, 2) + '\n')
async function browser(label) { const b = await open(base, path.join(output, label)); browsers.push(b); return b }
function worker(args) {
  const r = spawnSync(python, ['scripts/verify_server_enabling_runtime.py', '--workspace', workspace, ...args], { cwd: process.cwd(), env: process.env, encoding: 'utf8', windowsHide: true })
  expect(r.status === 0, '隔离worker失败：' + r.stdout + r.stderr)
}
async function snapshot(name) { worker(['--snapshot-output', path.join(output, name + '.json')]); return JSON.parse(await readFile(path.join(output, name + '.json'), 'utf8')) }
async function management(b) { await b.navigate('/management/servers'); await until(() => b.evaluate("!!document.querySelector('[data-enable-server]') && !document.documentElement.classList.contains('identity-unverified')")) }
async function select(b, id) {
  await until(() => b.evaluate(`!!document.querySelector('[data-enable-server="${id}"]')`))
  await b.evaluate(`document.querySelector('[data-enable-server="${id}"]').focus()`); await b.key('Enter', 'Enter', 13)
  await until(() => b.evaluate(`document.getElementById('enable-heading').parentElement.innerText.includes('当前原服务器 ID：${id}') && document.getElementById('enable-heading').parentElement.getAttribute('aria-busy')==='false' && !!document.getElementById('ask-enable')`))
}
async function ask(b) { await b.clickText('重新启用已核对的原服务器'); await until(() => b.evaluate("!!document.querySelector('dialog[open] #enable-title')")) }
async function confirm(b) { await b.clickText('确认重新启用原服务器') }
async function saved(b) { await until(() => b.evaluate("document.getElementById('enable-feedback')?.innerText.includes('当前原清单项已启用，符合资格')")) }
async function current(b, id) { const r = await b.api(`/api/management/servers/${id}`); expect(r.status === 200 && r.cache === 'no-store', '管理当前原ID/no-store'); return r.body.data.server }
async function detail(b, id) { await b.navigate(`/servers/${id}`); await until(() => b.evaluate("!!document.querySelector('.shared-plans') && !document.documentElement.classList.contains('identity-unverified')")) }
async function patch(b, id, body) {
  return b.evaluate(`(async()=>{const csrf=(await(await fetch('/api/auth/csrf')).json()).data.csrf_token;const r=await fetch('/api/management/servers/${id}',{method:'PATCH',headers:{'Content-Type':'application/json','X-CSRFToken':csrf},body:JSON.stringify(${JSON.stringify(body)})});return {status:r.status,body:await r.json()}})()`)
}
async function createFromPage(b, id) {
  await detail(b, id)
  await b.evaluate("document.querySelector('input[value=unknown]').click()")
  await b.clickText('保存本人使用登记')
  await until(() => b.evaluate("!!document.getElementById('save-update')"))
  return (await b.api(`/api/servers/${id}`)).body.data.registration
}
try {
  const head = await browser('head'), version = await head.call('Browser.getVersion')
  await head.login('Review_主管', privateLogin.head_password || privateLogin.password)
  if (branch) {
    const original = JSON.parse(await readFile(path.join(output, 'final-state.json'), 'utf8'))
    expect(JSON.stringify(await snapshot(branch === '--restored' ? 'restored-source-state' : 'restart-state')) === JSON.stringify(original), '重启/恢复源库完整业务相等')
    expect((await current(head, S.id)).enabled, '原S启用持久化')
    await management(head); await select(head, S.id); await head.screenshot(branch === '--restored' ? 'restored-enabled' : 'restart-enabled')
    const owner = await browser('owner-' + branch); await owner.login('Review_甲', privateLogin.password)
    const r = await owner.api(`/api/servers/${S.id}`)
    expect(r.status === 200 && r.body.data.registration && r.body.data.registration.ended_at === null, '本人新N在同库重启/恢复后保持')
    for (const [item, kind] of [[targets.old, 'self'], [targets.own, 'server_disabled']]) expect((await owner.api(`/api/registrations/${item.id}`)).body.data.registration.end_kind === kind, '两旧终态恢复后保持')
    await save(branch === '--restored' ? 'restored' : 'restart', { passed: true, version, persistent: true, old_terminals: true })
  } else {
    const owner = await browser('owner'), viewer = await browser('viewer'), second = await browser('second')
    await owner.login('Review_甲', privateLogin.password); await viewer.login('Review_长资料', privateLogin.password); await second.login('Review_主管', privateLogin.password)
    const before = await snapshot('before-disable')
    // S由真实P11停用操作建立，不以SQL fixture代替生命周期。
    await management(head); await head.evaluate(`document.querySelector('[data-disable-server="${S.id}"]').focus()`); await head.key('Enter', 'Enter', 13)
    await until(() => head.evaluate("!!document.getElementById('ask-disable') && !document.getElementById('ask-disable').disabled"))
    await head.clickText('停用已核对的服务器'); await until(() => head.evaluate("!!document.querySelector('dialog[open] #disable-title')"))
    await head.clickText('确认停用并管理关闭'); await until(() => head.evaluate("document.getElementById('disable-feedback')?.innerText.includes('全部未结束登记已管理关闭')"))
    const closed = await snapshot('after-disable')
    expect(!closed.servers.find(r => r.id === S.id).enabled && closed.registrations.filter(r => r.server_id === S.id).every(r => r.ended_at !== null), '真实停用关闭所有本台旧条')
    await select(head, S.id)
    await head.evaluate("window.enableWrites=0;window.rawCount=window.fetch;window.fetch=(...args)=>{if(String(args[0]).endsWith('/enable')&&args[1]?.method==='POST')window.enableWrites++;return window.rawCount(...args)}")
    expect(await head.evaluate("document.activeElement.id==='enable-feedback'"), '核对后焦点到当前区域')
    await ask(head)
    expect(await head.evaluate(`document.activeElement.id==='cancel-enable' && document.querySelector('dialog[open]').innerText.includes(${JSON.stringify(S.name)})`), '完整目标/取消初始焦点')
    await head.key('Tab', 'Tab', 9); expect(await head.evaluate("document.activeElement.id==='confirm-enable'"), 'Tab到确认')
    await head.key('Tab', 'Tab', 9); expect(await head.evaluate("document.activeElement.id==='cancel-enable'"), 'Tab留弹窗')
    await head.key('Escape', 'Escape', 27); await until(() => head.evaluate("!document.querySelector('dialog[open]') && document.activeElement.id==='ask-enable'"))
    expect(await head.evaluate('window.enableWrites===0'), 'Escape零POST')
    await ask(head); await head.clickText('取消'); expect(await head.evaluate('window.enableWrites===0'), '按钮取消零POST')
    for (const width of [1280, 1440, 900, 640]) {
      await head.call('Emulation.setDeviceMetricsOverride', { width, height: 720, deviceScaleFactor: 1, mobile: false }); await ask(head)
      expect(await head.evaluate("document.documentElement.scrollWidth<=innerWidth && devicePixelRatio===1 && !window.badEnabling && document.querySelector('dialog[open]').innerText.includes('旧结束及管理关闭登记不恢复') && document.querySelector('dialog[open]').innerText.includes('AutoDL 核实') && document.querySelector('dialog[open]').innerText.includes('真实实验需本人另行处理') && !document.querySelector('dialog[open] input')"), '布局/转义/核实/影响/无额外证明')
      await head.screenshot('confirmation-' + width); await head.key('Escape', 'Escape', 27)
    }
    await head.call('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false })
    await ask(head); await confirm(head); await saved(head)
    expect(await head.evaluate("document.activeElement.id==='enable-feedback'"), '成功焦点到管理区')
    const enabled = await snapshot('after-enable')
    expect(JSON.stringify(enabled.registrations) === JSON.stringify(closed.registrations), '启用全部旧登记整行保持')
    expect(enabled.servers.length === before.servers.length && enabled.servers[0].id === S.id && enabled.servers[0].version === 3, '原ID/数量/版本')
    const repeated = await head.api(`/api/management/servers/${S.id}/enable`, { expected_version: 2 })
    expect(repeated.body.code === 'ALREADY_ENABLED', '重复仅现状')
    expect(JSON.stringify(await snapshot('after-repeat')) === JSON.stringify(enabled), '重复全部业务不改')
    await detail(owner, S.id); expect(await owner.evaluate("document.body.innerText.includes('暂无未结束登记')"), '启用不复活旧表')
    const n = await createFromPage(owner, S.id)
    expect(n.id !== targets.old.id && n.id !== targets.own.id, '新N不同ID')
    const stable = await snapshot('after-new-N')
    for (const item of [targets.old, targets.own]) {
      expect((await patchRegistration(owner, item.id)).body.code === 'REGISTRATION_ENDED', '旧R更新拒绝')
      expect((await owner.api(`/api/registrations/${item.id}/end`, {})).body.code === 'ALREADY_ENDED', '旧R结束只现状')
    }
    expect((await owner.api(`/api/servers/${S.id}/registrations`, { estimate_kind: 'unknown', expected_end_at: null })).body.code === 'REGISTRATION_EXISTS', '同人唯一')
    expect(JSON.stringify(await snapshot('after-old-requests')) === JSON.stringify(stable), '旧请求不伤N完整字段')
    const other = await createFromPage(viewer, S.id); expect(other.id !== n.id, '另一有效成员同台新建')
    await detail(owner, S.id); expect((await owner.api(`/api/servers/${S.id}`)).body.data.plans.length === 2, '两人共享正确')
    expect((await head.api(`/api/management/servers/${S.id}/disable`, { expected_version: 1 })).body.code === 'VERSION_CONFLICT', '跨周期旧停用409')
    expect((await patch(head, S.id, { name: '虚构2.8启用后原ID修正', description: '当前说明', expected_version: 3 })).status === 200, '真实启用后修正')
    expect((await head.api(`/api/management/servers/${S.id}/disable`, { expected_version: 4 })).status === 200, '再次真实停用')
    expect((await head.api(`/api/management/servers/${S.id}/enable`, { expected_version: 2 })).body.code === 'VERSION_CONFLICT', '跨周期旧启用409')
    expect((await head.api(`/api/management/servers/${S.id}/enable`, { expected_version: 5 })).status === 200, '重新核对当前版本后新启用')
    const lastN = await createFromPage(owner, S.id)
    expect(lastN.id !== n.id, '再停用/启用后新条另ID')
    const latest = await snapshot('after-cycle')
    expect(JSON.stringify(latest.registrations.slice(0, closed.registrations.length)) === JSON.stringify(closed.registrations), '多周期原self及管理关闭保持')
    for (const r of [await owner.api(`/api/management/servers/${S.id}`), await owner.api(`/api/management/servers/${S.id}/enable`, { expected_version: 6, role: 'head' })]) expect(r.status === 403 && !r.body.data, '普通成员管理读取/启用零内容')
    const csrf = await head.evaluate(`(async()=>{const r=await fetch('/api/management/servers/${S.id}/enable',{method:'POST',headers:{'Content-Type':'application/json'},body:'{"expected_version":6}'});return(await r.json()).code})()`)
    expect(csrf === 'CSRF_INVALID', '启用CSRF拒绝')
    checks.push('真实停用→确认取消→原ID启用→新N/多人共享→旧请求/重复/跨周期→修正→再停用/启用/新条；全部旧终态保持')
    // 真正提交已保存但响应丢失；身份核实网络失败后恢复也只GET核对。
    await management(head); await select(head, U.id)
    await head.evaluate(`window.rawUnknown=window.fetch;window.unknownWrites=0;window.fetch=async(...args)=>{const r=await window.rawUnknown(...args);if(String(args[0])==='/api/management/servers/${U.id}/enable'&&args[1]?.method==='POST'){window.unknownWrites++;throw new TypeError('虚构提交响应丢失')}return r}`)
    await ask(head); await confirm(head)
    await until(() => head.evaluate("document.getElementById('enable-feedback')?.innerText.includes('暂未确认提交结果') && document.getElementById('ask-enable').disabled"))
    expect((await current(second, U.id)).enabled, '未知但实际已启用')
    await head.evaluate("window.fetch=(...args)=>String(args[0])==='/api/auth/context'?Promise.reject(new TypeError('虚构身份核实网络失败')):window.rawUnknown(...args);window.dispatchEvent(new Event('focus'))")
    await until(() => head.evaluate("document.body.innerText.includes('未能核实当前身份') && !document.querySelector('[data-enable-server]')"))
    await head.evaluate("window.fetch=window.rawUnknown;window.dispatchEvent(new Event('focus'))")
    await until(() => head.evaluate(`!!document.querySelector('[data-enable-server]') && document.getElementById('enable-heading').parentElement.innerText.includes('当前原服务器 ID：${U.id}')`))
    await head.clickText('按原服务器核对启用的当前结果')
    await until(() => head.evaluate("document.getElementById('enable-feedback')?.innerText.includes('不能据此确定')"))
    expect(await head.evaluate('window.unknownWrites===1'), '未知不重放')
    await head.screenshot('unknown-current-facts')
    await head.evaluate(`window.rawRead=window.fetch;window.fetch=(...args)=>String(args[0])==='/api/management/servers/${V.id}'?Promise.reject(new TypeError('虚构读取失败')):window.rawRead(...args)`)
    await select(head, V.id)
    expect(await head.evaluate("document.getElementById('enable-feedback').innerText.includes('未能核对原服务器') && document.getElementById('ask-enable').disabled"), '加载失败不放行')
    await head.evaluate('window.fetch=window.rawRead'); await head.clickText('按原服务器核对启用的当前结果'); await until(() => head.evaluate("!document.getElementById('ask-enable').disabled"))
    checks.push('已提交丢响应/身份网络失败恢复/原ID当前事实/读取失败可重试；零自动重放')
    for (const method of ['GET', 'POST']) for (const failure of [false, true]) for (const back of [false, true]) {
      const a = (await head.api('/api/management/servers', { name: `虚构2.8晚响应S-${method}-${failure}-${back}` })).body.data.server
      const b = (await head.api('/api/management/servers', { name: `虚构2.8晚响应T-${method}-${failure}-${back}` })).body.data.server
      for (const target of [a, b]) expect((await head.api(`/api/management/servers/${target.id}/disable`, { expected_version: 1 })).status === 200, '专用晚响应目标真实停用')
      await management(head); if (method === 'POST') await select(head, a.id)
      await head.evaluate(`window.lateRaw=window.fetch;window.oldStarted=false;window.oldDone=false;window.newStarted=false;window.oldSeen=false;
        window.fetch=async(...args)=>{const r=await window.lateRaw(...args);const url=String(args[0]),verb=args[1]?.method||'GET';
        if(!window.oldSeen&&url==='/api/management/servers/${a.id}${method === 'POST' ? '/enable' : ''}'&&verb==='${method}'){
          window.oldSeen=true;window.oldStarted=true;await new Promise(resolve=>window.releaseOld=resolve);window.oldDone=true;${failure ? "throw new TypeError('虚构旧响应失败')" : 'return r'}}
        if(url==='/api/management/servers/${b.id}/enable'&&verb==='POST'){window.newStarted=true;await new Promise(resolve=>window.releaseNew=resolve)}return r}`)
      if (method === 'POST') { await ask(head); await confirm(head) }
      else { await head.evaluate(`document.querySelector('[data-enable-server="${a.id}"]').focus()`); await head.key('Enter', 'Enter', 13) }
      await until(() => head.evaluate('window.oldStarted'))
      await select(head, b.id)
      if (back) { await select(head, a.id); await head.fill('name', '返回原ID后新输入') }
      else { await ask(head); await confirm(head); await until(() => head.evaluate('window.newStarted')); await head.fill('name', '新目标处理中后续输入') }
      const inspect = "({active:document.activeElement.id,value:document.getElementById('name').value,content:document.getElementById('enable-heading').parentElement.innerText,busy:document.getElementById('enable-heading').parentElement.getAttribute('aria-busy')})"
      const beforeFocus = await head.evaluate(inspect)
      await head.evaluate('window.focusEvents=[];window.focusListener=e=>window.focusEvents.push(e.target.id);document.addEventListener("focusin",window.focusListener,true);window.releaseOld()')
      await until(() => head.evaluate('window.oldDone')); await pause(160)
      const afterFocus = await head.evaluate(inspect)
      expect(JSON.stringify(beforeFocus) === JSON.stringify(afterFocus), '旧响应不碰新目标/内容/busy/焦点')
      expect(await head.evaluate('window.focusEvents.length===0'), '旧收尾零focusin')
      if (!back) { await head.evaluate('window.releaseNew()'); await saved(head); expect(await head.evaluate("document.activeElement.id==='name'"), '当前请求成功也不抢后续输入焦点') }
      await head.call('Input.insertText', { text: '继续输入' }); expect(await head.evaluate("document.getElementById('name').value.endsWith('继续输入')"), '键盘可继续')
      await save(`late-${method}-${failure}-${back}`, { method, failure, back, before: beforeFocus, after: afterFocus, passed: true })
      await head.evaluate('document.removeEventListener("focusin",window.focusListener,true);window.fetch=window.lateRaw')
    }
    checks.push('8项持续悬挂/切S或T/返回原ID/旧成功失败/新busy/DOM焦点与键盘继续')
    // 旧停用响应在已核实启用后到达，不得倒退清单或当前启用区域。
    const cross = (await head.api('/api/management/servers', { name: '虚构2.8交叉响应原对象' })).body.data.server
    await management(head); await head.evaluate(`document.querySelector('[data-disable-server="${cross.id}"]').focus()`); await head.key('Enter', 'Enter', 13)
    await until(() => head.evaluate("!!document.getElementById('ask-disable') && !document.getElementById('ask-disable').disabled"))
    await head.evaluate(`window.crossRaw=window.fetch;window.crossHeld=false;window.fetch=async(...args)=>{const r=await window.crossRaw(...args);if(String(args[0])==='/api/management/servers/${cross.id}/disable'&&args[1]?.method==='POST'){window.crossHeld=true;await new Promise(resolve=>window.releaseCross=resolve)}return r}`)
    await head.clickText('停用已核对的服务器'); await head.clickText('确认停用并管理关闭'); await until(() => head.evaluate('window.crossHeld'))
    await select(head, cross.id); await ask(head); await confirm(head); await saved(head)
    await head.fill('name', '启用后后续输入'); await head.evaluate('window.releaseCross()'); await pause(200)
    expect(await head.evaluate("document.activeElement.id==='name' && document.getElementById('enable-feedback').innerText.includes('当前原清单项已启用')"), '旧停用不能倒退或夺焦点')
    expect((await current(head, cross.id)).enabled, '数据库原对象当前启用')
    await head.evaluate('window.fetch=window.crossRaw')
    checks.push('旧停用响应晚于启用不倒退当前清单/版本或夺焦点')
    worker(['--role', 'promote']); const admin = await browser('admin'); await admin.login('Review_普通管理员', privateLogin.password)
    await management(admin); await select(admin, V.id); await ask(admin); worker(['--role', 'demote'])
    await confirm(admin); await until(() => admin.evaluate("location.pathname==='/login' && !document.querySelector('[data-enable-server]')"))
    expect(!(await current(head, V.id)).enabled, '失管理权先发生则无启用')
    expect(await viewer.evaluate('localStorage.length===0 && sessionStorage.length===0'), '敏感内容无持久存储')
    worker(['--reset-head']); await head.evaluate("window.dispatchEvent(new Event('focus'))")
    await until(() => head.evaluate("location.pathname==='/login' && !document.querySelector('[data-enable-server]')"))
    expect((await head.api(`/api/management/servers/${S.id}`)).status === 401, '真实Mock找回后旧登录拒绝')
    checks.push('显式隔离角色fixture失权/真实1.9找回清旧页与401；不冒称史诗3已实现')
    await snapshot('final-state'); await save('result', { passed: true, version, checks, late_scenarios: 8, human_acceptance: null })
  }
} catch (error) {
  for (const b of browsers) { try { await b.screenshot('failure') } catch {} }
  await save('failure', { message: error.message, checks }); throw error
} finally { for (const b of browsers) await b.close() }

async function patchRegistration(b, id) {
  return b.evaluate(`(async()=>{const csrf=(await(await fetch('/api/auth/csrf')).json()).data.csrf_token;const r=await fetch('/api/registrations/${id}',{method:'PATCH',headers:{'Content-Type':'application/json','X-CSRFToken':csrf},body:JSON.stringify({estimate_kind:'unknown',expected_end_at:null,change_note:'旧请求',expected_version:1})});return {status:r.status,body:await r.json()}})()`)
}

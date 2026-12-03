// 2.7真实Edge：限定关闭、键盘/焦点、原ID未知核对、悬挂晚响应和失权。
import { readFile, writeFile } from 'node:fs/promises'
import { spawnSync } from 'node:child_process'
import path from 'node:path'
import { open, until, expect, pause } from './usage_registration_edge_helpers.mjs'
const [base, output, workspace, python, restart] = process.argv.slice(2)
if (!path.resolve(workspace).startsWith(path.resolve('.analysis/review-isolated-'))) throw new Error('只允许虚构副本')
const privateLogin = JSON.parse(await readFile(path.join(workspace, 'private-login.json'), 'utf8'))
const password = privateLogin.password
const targets = JSON.parse(await readFile(path.join(workspace, 'disabling-targets.json'), 'utf8'))
const [S, T, U, V] = targets.servers, browsers = [], checks = []
const save = (name, value) => writeFile(path.join(output, name + '.json'), JSON.stringify(value, null, 2) + '\n')
async function browser(label) { const b = await open(base, path.join(output, label)); browsers.push(b); return b }
function worker(args) {
  const r = spawnSync(python, ['scripts/verify_server_disabling_runtime.py', '--workspace', workspace, ...args], { cwd: process.cwd(), env: process.env, encoding: 'utf8', windowsHide: true })
  expect(r.status === 0, '隔离worker失败：' + r.stdout + r.stderr)
}
async function snapshot(name) { worker(['--snapshot-output', path.join(output, name + '.json')]); return JSON.parse(await readFile(path.join(output, name + '.json'), 'utf8')) }
async function management(b) { await b.navigate('/management/servers'); await until(() => b.evaluate("!!document.querySelector('[data-disable-server]') && !document.documentElement.classList.contains('identity-unverified')")) }
async function select(b, id) {
  await until(() => b.evaluate(`!!document.querySelector('[data-disable-server="${id}"]')`))
  await b.evaluate(`document.querySelector('[data-disable-server="${id}"]').focus()`); await b.key('Enter', 'Enter', 13)
  await until(() => b.evaluate(`document.getElementById('disable-heading').parentElement.innerText.includes('当前原服务器 ID：${id}') && !document.getElementById('disable-heading').parentElement.getAttribute('aria-busy').includes('true') && !!document.getElementById('ask-disable')`))
}
async function ask(b) { await b.clickText('停用已核对的服务器'); await until(() => b.evaluate("!!document.querySelector('dialog[open]')")) }
async function confirm(b) { await b.clickText('确认停用并管理关闭') }
async function saved(b) { await until(() => b.evaluate("document.getElementById('disable-feedback')?.innerText.includes('全部未结束登记已管理关闭')")) }
async function current(b, id) { const r = await b.api(`/api/management/servers/${id}/disable-result`); expect(r.status === 200 && r.cache === 'no-store', '管理结果当前权限/no-store'); return r.body.data }
async function patch(b, id, body) { return b.evaluate(`(async()=>{const csrf=(await(await fetch('/api/auth/csrf')).json()).data.csrf_token;const r=await fetch('/api/management/servers/${id}',{method:'PATCH',headers:{'Content-Type':'application/json','X-CSRFToken':csrf},body:JSON.stringify(${JSON.stringify(body)})});return {status:r.status,body:await r.json()}})()`) }
async function detail(b, id) { await b.navigate(`/servers/${id}`); await until(() => b.evaluate("!!document.querySelector('.shared-plans') && !document.documentElement.classList.contains('identity-unverified')")) }
try {
  const head = await browser('head'); const version = await head.call('Browser.getVersion')
  await head.login('Review_主管', privateLogin.head_password || password)
  if (restart) {
    const original = JSON.parse(await readFile(path.join(output, 'final-state.json'), 'utf8'))
    expect(JSON.stringify(await snapshot('restart-state')) === JSON.stringify(original), '重启完整业务相等')
    const r = await current(head, S.id); expect(!r.server.enabled && r.open_count === 0, '重启清单停用/无未结束持久')
    await management(head); await select(head, S.id); await head.screenshot('restart-disabled')
    await save('restart', { passed: true, version, persistent: true })
  } else {
    const owner = await browser('owner'), viewer = await browser('viewer'), second = await browser('second')
    await owner.login('Review_甲', password); await viewer.login('Review_长资料', password); await second.login('Review_主管', password)
    await detail(owner, S.id)
    await management(head)
    await head.evaluate(`window.disableWrites=0;window.rawCount=window.fetch;window.fetch=(...args)=>{if(String(args[0]).endsWith('/disable')&&args[1]?.method==='POST')window.disableWrites++;return window.rawCount(...args)}`)
    const before = await snapshot('before-disable'); await select(head, S.id)
    expect(await head.evaluate("document.activeElement.id==='disable-feedback'"), '选中后焦点到已核对管理区')
    await ask(head)
    expect(await head.evaluate(`document.activeElement.id==='cancel-disable' && document.querySelector('dialog[open]').innerText.includes(${JSON.stringify(S.name)})`), '弹窗完整目标/初始取消焦点')
    await head.key('Tab', 'Tab', 9); expect(await head.evaluate("document.activeElement.id==='confirm-disable'"), 'Tab到确认')
    await head.key('Tab', 'Tab', 9); expect(await head.evaluate("document.activeElement.id==='cancel-disable'"), 'Tab限制弹窗内')
    await head.key('Escape', 'Escape', 27); await until(() => head.evaluate("!document.querySelector('dialog[open]') && document.activeElement.id==='ask-disable'"))
    expect(await head.evaluate('window.disableWrites===0'), 'Escape取消零POST')
    await ask(head); await head.clickText('取消'); expect(await head.evaluate('window.disableWrites===0'), '按钮取消零POST')
    for (const width of [1280, 1440, 900, 640]) {
      await head.call('Emulation.setDeviceMetricsOverride', { width, height: 720, deviceScaleFactor: 1, mobile: false })
      await ask(head)
      expect(await head.evaluate("document.documentElement.scrollWidth<=innerWidth && devicePixelRatio===1 && document.querySelector('dialog[open]').innerText.includes('实际停用由管理员在 AutoDL') && !window.badDisabling"), '布局/完整影响/转义/100%')
      await head.screenshot('confirmation-' + width); await head.key('Escape', 'Escape', 27)
    }
    await head.call('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false })
    await ask(head); await confirm(head); await saved(head)
    expect(await head.evaluate("document.activeElement.id==='disable-feedback'"), '成功焦点回可用管理区')
    const closed = await snapshot('after-disable')
    const now = closed.servers.find(r => r.id === S.id).updated_at
    for (const old of before.registrations) {
      const row = closed.registrations.find(r => r.id === old.id)
      if (old.server_id !== S.id || old.ended_at !== null) expect(JSON.stringify(old) === JSON.stringify(row), 'self/他台整行保持')
      else expect(row.end_kind === 'server_disabled' && row.end_reason === '服务器停用' && row.ended_at === now && row.updated_at === now && row.version === old.version + 1 && row.change_note === old.change_note && row.expected_end_at === old.expected_end_at && row.ended_by === before.head[0].account_id, '全台含遗留/head/更新原条共同关闭')
    }
    expect(JSON.stringify(before.profiles) === JSON.stringify(closed.profiles) && JSON.stringify(before.head) === JSON.stringify(closed.head), '资料/head保持')
    const repeated = await head.api(`/api/management/servers/${S.id}/disable`, { expected_version: 1 })
    expect(repeated.body.code === 'ALREADY_DISABLED', '重复旧版仅现状')
    expect(JSON.stringify(await snapshot('after-repeat')) === JSON.stringify(closed), '重复无版本/时间/操作者变化')
    // 成员保持本人资格，旧原ID更新拒绝，结果区分管理关闭与self，T仍可使用。
    await owner.clickText('保存本人计划更新')
    await until(() => owner.evaluate("document.getElementById('update-feedback')?.innerText.includes('已结束')"))
    await owner.clickText('刷新最新计划后手动修改')
    await until(() => owner.evaluate("document.body.innerText.includes('服务器清单项已停用') && !document.getElementById('save-update')"))
    for (const [item, kind] of [[targets.old, 'self'], [targets.own, 'server_disabled']]) {
      const r = await owner.api(`/api/registrations/${item.id}`); expect(r.status === 200 && r.body.data.registration.end_kind === kind, '本人原ID核对真实终态')
    }
    await detail(viewer, S.id); expect(await viewer.evaluate("document.body.innerText.includes('暂无未结束登记')"), '停用后共享真实空结果不保证空闲')
    expect((await owner.api(`/api/servers/${S.id}/registrations`, { estimate_kind: 'unknown', expected_end_at: null })).body.code === 'SERVER_DISABLED', '旧创建直请求拒绝')
    await detail(owner, T.id); expect(await owner.evaluate("!!document.getElementById('save-update')"), '其他服务器本人登记可维护')
    const latest = (await current(head, S.id)).server
    expect((await patch(head, S.id, { name: '虚构停用后原ID修正', description: '', expected_version: latest.version })).status === 200, '停用后实际2.6修正')
    expect((await current(head, S.id)).server.enabled === false, '修正保持停用')
    expect(JSON.stringify((await snapshot('after-disabled-correction')).registrations) === JSON.stringify(closed.registrations), '修正全部终态保持')
    for (const r of [await owner.api(`/api/management/servers/${S.id}/disable-result`), await owner.api(`/api/management/servers/${S.id}/disable`, { expected_version: 2, role: 'head' })]) expect(r.status === 403 && !r.body.data, '成员管理结果/停用直请求零越权内容')
    const missingCsrf = await head.evaluate(`(async()=>{const r=await fetch('/api/management/servers/${T.id}/disable',{method:'POST',headers:{'Content-Type':'application/json'},body:'{"expected_version":1}'});return(await r.json()).code})()`)
    expect(missingCsrf === 'CSRF_INVALID', 'CSRF拒绝')
    checks.push('真实全台关闭/保留self和T/统一时刻版本/撤销遗留及head/重复/成员原ID及旧写拒绝/停用后修正/权限CSRF')
    // 实际提交丢响应，GET核对当前事实，不自动重放。
    await management(head); await select(head, U.id)
    await head.evaluate(`window.rawUnknown=window.fetch;window.unknownWrites=0;window.fetch=async(...args)=>{const r=await window.rawUnknown(...args);if(String(args[0])==='/api/management/servers/${U.id}/disable'&&args[1]?.method==='POST'){window.unknownWrites++;throw new TypeError('虚构提交响应丢失')}return r}`)
    await ask(head); await confirm(head)
    await until(() => head.evaluate("document.getElementById('disable-feedback')?.innerText.includes('暂未确认提交结果') && document.getElementById('ask-disable').disabled"))
    expect((await current(second, U.id)).server.enabled === false, '丢响应但已实际提交')
    await head.evaluate("window.fetch=(...args)=>String(args[0])==='/api/auth/context'?Promise.reject(new TypeError('虚构身份核实网络失败')):window.rawUnknown(...args);window.dispatchEvent(new Event('focus'))")
    await until(() => head.evaluate("document.body.innerText.includes('未能核实当前身份') && !document.querySelector('[data-disable-server]')"))
    await head.evaluate("window.fetch=window.rawUnknown;window.dispatchEvent(new Event('focus'))")
    await until(() => head.evaluate(`!!document.querySelector('[data-disable-server]') && document.getElementById('disable-heading').parentElement.innerText.includes('当前原服务器 ID：${U.id}')`))
    await head.clickText('按原服务器核对当前已保存结果')
    await until(() => head.evaluate("document.getElementById('disable-feedback')?.innerText.includes('不能据此确定')"))
    expect(await head.evaluate('window.unknownWrites===1'), '未知只GET核对，不重放')
    await head.screenshot('unknown-current-facts')
    await head.evaluate(`window.rawRead=window.fetch;window.fetch=(...args)=>String(args[0])==='/api/management/servers/${V.id}/disable-result'?Promise.reject(new TypeError('虚构读取失败')):window.rawRead(...args)`)
    await head.evaluate(`document.querySelector('[data-disable-server="${V.id}"]').focus()`); await head.key('Enter', 'Enter', 13)
    await until(() => head.evaluate("document.getElementById('disable-feedback')?.innerText.includes('未能核对原服务器') && document.getElementById('ask-disable').disabled"))
    await head.evaluate('window.fetch=window.rawRead'); await head.clickText('按原服务器核对当前已保存结果'); await until(() => head.evaluate("!document.getElementById('ask-disable').disabled"))
    checks.push('未知已提交/原ID核对当前事实/读取失败非空/不重放')
    // 新建专用虚构目标，逐场景检查持续悬挂、切目标、新busy、旧成功/失败与真实DOM焦点。
    for (const method of ['GET', 'POST']) for (const failure of [false, true]) for (const back of [false, true]) {
      const a = (await head.api('/api/management/servers', { name: `虚构晚响应S-${method}-${failure}-${back}` })).body.data.server
      const b = (await head.api('/api/management/servers', { name: `虚构晚响应T-${method}-${failure}-${back}` })).body.data.server
      await management(head)
      if (method === 'POST') await select(head, a.id)
      await head.evaluate(`window.lateRaw=window.fetch;window.oldStarted=false;window.oldDone=false;window.newStarted=false;window.newDone=false;window.oldSeen=false;
        window.fetch=async(...args)=>{const r=await window.lateRaw(...args);const url=String(args[0]),verb=args[1]?.method||'GET';
        if(!window.oldSeen&&url==='/api/management/servers/${a.id}/${method === 'POST' ? 'disable' : 'disable-result'}'&&verb==='${method}'){
          window.oldSeen=true;window.oldStarted=true;await new Promise(resolve=>window.releaseOld=resolve);window.oldDone=true;${failure ? "throw new TypeError('虚构废弃响应异常')" : 'return r'}}
        if(url==='/api/management/servers/${b.id}/disable'&&verb==='POST'){window.newStarted=true;await new Promise(resolve=>window.releaseNew=resolve);window.newDone=true}return r}`)
      if (method === 'POST') { await ask(head); await confirm(head) }
      else { await head.evaluate(`document.querySelector('[data-disable-server="${a.id}"]').focus()`); await head.key('Enter', 'Enter', 13) }
      await until(() => head.evaluate('window.oldStarted'))
      await select(head, b.id)
      if (back) { await select(head, a.id); await head.fill('name', '返回原ID后的普通输入') }
      else { await ask(head); await confirm(head); await until(() => head.evaluate('window.newStarted')); await head.fill('name', '新目标处理中后续输入') }
      const beforeFocus = await head.evaluate("({active:document.activeElement.id,value:document.getElementById('name').value,content:document.getElementById('disable-heading').parentElement.innerText,busy:document.getElementById('disable-heading').parentElement.getAttribute('aria-busy')})")
      await head.evaluate('window.focusEvents=[];window.focusListener=e=>window.focusEvents.push(e.target.id);document.addEventListener("focusin",window.focusListener,true);window.releaseOld()')
      await until(() => head.evaluate('window.oldDone')); await pause(160)
      const afterFocus = await head.evaluate("({active:document.activeElement.id,value:document.getElementById('name').value,content:document.getElementById('disable-heading').parentElement.innerText,busy:document.getElementById('disable-heading').parentElement.getAttribute('aria-busy')})")
      expect(JSON.stringify(beforeFocus) === JSON.stringify(afterFocus), '旧响应不能改新目标/内容/busy或夺焦点')
      expect(await head.evaluate('window.focusEvents.length===0'), '旧收尾零焦点事件')
      if (!back) { await head.evaluate('window.releaseNew()'); await saved(head); expect(await head.evaluate("document.activeElement.id==='name'"), '当前请求成功也保留用户后续输入焦点') }
      await head.call('Input.insertText', { text: '继续输入' }); expect(await head.evaluate("document.getElementById('name').value.endsWith('继续输入')"), '晚响应后仍可键盘输入')
      await save(`late-${method}-${failure}-${back}`, { method, failure, back, before: beforeFocus, after: afterFocus, passed: true })
      await head.evaluate('document.removeEventListener("focusin",window.focusListener,true);window.fetch=window.lateRaw')
    }
    checks.push('8项GET/POST持续悬挂/旧成功失败/新目标busy或返回同ID/DOM焦点/键盘继续，均真实写路径')
    // 暂无正式角色任免：只用显式fixture准备当前权限，降级前后清内容不冒称史诗3。
    worker(['--role', 'promote']); const admin = await browser('admin'); await admin.login('Review_普通管理员', password)
    await management(admin); await select(admin, V.id); await ask(admin); worker(['--role', 'demote'])
    await confirm(admin); await until(() => admin.evaluate("location.pathname==='/login' && !document.body.innerText.includes('确认停用并管理关闭')"))
    expect((await current(head, V.id)).server.enabled, '确认期间失权无停用')
    expect(await viewer.evaluate('localStorage.length===0 && sessionStorage.length===0'), '敏感内容不持久存储')
    worker(['--reset-head']); await head.evaluate("window.dispatchEvent(new Event('focus'))")
    await until(() => head.evaluate("location.pathname==='/login' && !document.querySelector('[data-disable-server]')"))
    expect((await head.api(`/api/management/servers/${S.id}/disable-result`)).status === 401, '真实Mock找回后旧登录拒绝')
    checks.push('显式权限fixture失权清管理内容；真实1.9密码重置清旧页/401；无持久存储')
    await snapshot('final-state'); await save('result', { passed: true, version, checks, modes: '本次入口模式见runtime', late_scenarios: 8, human_acceptance: null })
  }
} catch (error) {
  for (const b of browsers) { try { await b.screenshot('failure') } catch {} }
  await save('failure', { message: error.message, checks }); throw error
} finally { for (const b of browsers) await b.close() }

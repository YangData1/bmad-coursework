// Y本阶段专用Edge/CDP辅助器；路径重写为本Y目录，绝不跟随原评审绝对路径。
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { randomBytes } from 'node:crypto'
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..')
const STAGE = path.join(ROOT, 'runtime')
const OUT = path.join(ROOT, 'review-output/round-03/edge')
fs.mkdirSync(OUT, { recursive: true })
const phase = process.argv[2]
if (!['demo', 'development', 'restart', 'boundary'].includes(phase)) throw Error('explicit local phase required')
const base = phase === 'development' ? 'http://127.0.0.1:5141' : 'http://127.0.0.1:8041'
const run = phase + '-' + new Date().toISOString().replace(/[:.]/g, '-')
const privateData = JSON.parse(fs.readFileSync(path.join(STAGE, 'private-login.json'), 'utf8'))
if (privateData.fictional !== true) throw Error('new stage fictional data required')
const report = { at: new Date().toISOString(), phase, checks: [], requests: [], screenshots: [], tool_errors: [],
  limitations: ['Edge headless=new经CDP真实键盘/DOM/网络；不是A亲手验收', '请求延迟/断开由CDP拦截注入，合成生命周期事件单列'], independent_recheck: true, human_acceptance: null }
const pause = ms => new Promise(resolve => setTimeout(resolve, ms))
class CDP {
  constructor(ws) {
    this.ws = ws; this.id = 0; this.pending = new Map(); this.handlers = new Map()
    ws.addEventListener('message', ({ data }) => {
      const m = JSON.parse(data)
      if (m.id) {
        const p = this.pending.get(m.id)
        if (p) { this.pending.delete(m.id); m.error ? p.reject(Error(m.error.message)) : p.resolve(m.result) }
      } else for (const fn of this.handlers.get(m.method) || []) Promise.resolve(fn(m.params)).catch(() => report.tool_errors.push({ event: m.method, error: 'CDP handler failed; private parameters omitted' }))
    })
  }
  static async connect(url) {
    const ws = new WebSocket(url)
    await new Promise((resolve, reject) => { ws.addEventListener('open', resolve, { once: true }); ws.addEventListener('error', () => reject(Error('CDP connection failed')), { once: true }) })
    return new CDP(ws)
  }
  send(method, params = {}) {
    const id = ++this.id
    return new Promise((resolve, reject) => { this.pending.set(id, { resolve, reject }); this.ws.send(JSON.stringify({ id, method, params })) })
  }
  on(event, fn) { const handlers = this.handlers.get(event) || []; handlers.push(fn); this.handlers.set(event, handlers) }
  close() { this.ws.close() }
}
function check(id, passed, actual) {
  report.checks.push({ id, passed: !!passed, actual })
  if (!passed) throw Error('Check failed: ' + id)
}
async function js(c, expression) {
  const r = await c.send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true })
  if (r.exceptionDetails) throw Error('Browser expression failed (' + (r.exceptionDetails.exception?.className || r.exceptionDetails.text) + '); private expression omitted')
  return r.result?.value
}
async function until(c, expression, label, timeout = 12000) {
  const end = Date.now() + timeout
  while (Date.now() < end) { if (await js(c, expression)) return; await pause(70) }
  throw Error('Timeout: ' + label)
}
async function key(c, key, code, keyCode, modifiers = 0) {
  await c.send('Input.dispatchKeyEvent', { type: key === 'Enter' ? 'keyDown' : 'rawKeyDown', key, code,
    windowsVirtualKeyCode: keyCode, nativeVirtualKeyCode: keyCode, modifiers, ...(key === 'Enter' ? { text: '\r', unmodifiedText: '\r' } : {}) })
  await c.send('Input.dispatchKeyEvent', { type: 'keyUp', key, code, windowsVirtualKeyCode: keyCode, nativeVirtualKeyCode: keyCode, modifiers })
}
async function focus(c, selector) { await js(c, `document.querySelector(${JSON.stringify(selector)})?.focus()`) }
async function text(c, selector, value) { await focus(c, selector); await key(c, 'a', 'KeyA', 65, 2); await c.send('Input.insertText', { text: value }) }
async function button(c, label) {
  const found = await js(c, `(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.innerText.trim()===${JSON.stringify(label)});if(!b||b.disabled)return false;b.focus();return true})()`)
  if (!found) throw Error('Button not ready: ' + label)
  await key(c, 'Enter', 'Enter', 13)
}
async function navigate(c, route) { await c.send('Page.navigate', { url: base + route }); await until(c, '!!document.querySelector("h1")', 'page mount') }
async function shot(c, name) {
  const data = await c.send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false })
  const filename = run + '-' + name + '.png'
  fs.writeFileSync(path.join(OUT, filename), Buffer.from(data.data, 'base64')); report.screenshots.push(filename)
}
async function api(c, route, body) {
  return js(c, `(async()=>{const headers={Accept:'application/json'};${body === undefined ? '' : "headers['Content-Type']='application/json';headers['X-CSRFToken']=(await(await fetch('/api/auth/csrf',{cache:'no-store'})).json()).data.csrf_token;"}const r=await fetch(${JSON.stringify(route)},{cache:'no-store',headers${body === undefined ? '' : `,method:'POST',body:JSON.stringify(${JSON.stringify(body)})`}});return {status:r.status,body:await r.json()}})()`)
}
async function arm(c, route, stage = 'Request') {
  let resolve
  const hit = new Promise(r => { resolve = r })
  c.rule = { route, stage, resolve, used: false }
  await c.send('Fetch.enable', { patterns: [{ urlPattern: '*' + route, requestStage: stage }] })
  return hit
}
async function release(c, event, fail = false) {
  await c.send(fail ? 'Fetch.failRequest' : 'Fetch.continueRequest', { requestId: event.requestId, ...(fail ? { errorReason: 'Failed' } : {}) })
  await c.send('Fetch.disable'); c.rule = null
}
const actionEvents = (start, actor) => report.requests.slice(start).filter(x => x.actor === actor && !x.path.endsWith('/csrf'))
// 从ISO的UTC分量推导北京时间，独立于产品展示函数；保留毫秒。
function beijing(iso) {
  const local = new Date(Date.parse(iso) + 8 * 60 * 60 * 1000).toISOString()
  return local.slice(0, 10).replaceAll('-', '/') + ' ' + local.slice(11, 23) + '（北京时间）'
}
const hasContextBefore = (events, method) => events.findIndex(x => x.path === '/api/auth/context') >= 0 &&
  events.findIndex(x => x.path === '/api/auth/context') < events.findIndex(x => x.path === (method === 'POST' ? '/api/management/servers' : '/api/servers') && x.method === method)
let browser, pages = [], contexts = []
try {
  const version = await (await fetch('http://127.0.0.1:9241/json/version')).json()
  browser = await CDP.connect(version.webSocketDebuggerUrl)
  report.browser = await browser.send('Browser.getVersion')
  async function page(index) {
    const { browserContextId } = await browser.send('Target.createBrowserContext', { disposeOnDetach: true }); contexts.push(browserContextId)
    const { targetId } = await browser.send('Target.createTarget', { url: 'about:blank', browserContextId })
    const list = await (await fetch('http://127.0.0.1:9241/json/list')).json()
    const c = await CDP.connect(list.find(x => x.id === targetId).webSocketDebuggerUrl); pages.push(c)
    await c.send('Page.enable'); await c.send('Network.enable'); await c.send('Runtime.enable')
    await c.send('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false })
    c.on('Network.requestWillBeSent', event => {
      const url = new URL(event.request.url)
      if (url.origin === base && url.pathname.startsWith('/api/')) report.requests.push({ actor: index, method: event.request.method, path: url.pathname, at: event.timestamp })
    })
    c.on('Fetch.requestPaused', async event => {
      const rule = c.rule
      if (rule && !rule.used && new URL(event.request.url).pathname === rule.route &&
        ((rule.stage === 'Response') === (event.responseStatusCode != null))) { rule.used = true; rule.resolve(event) }
      else await c.send('Fetch.continueRequest', { requestId: event.requestId })
    })
    await navigate(c, '/login'); await until(c, '!!document.querySelector("#identifier") && !document.querySelector("fieldset").disabled', 'login fields')
    await text(c, '#identifier', privateData.accounts[index].login_name)
    await key(c, 'Tab', 'Tab', 9); await c.send('Input.insertText', { text: privateData.password })
    await key(c, 'Tab', 'Tab', 9); await key(c, 'Enter', 'Enter', 13)
    await until(c, 'location.pathname === "/account"', 'login completed')
    return c
  }
  const head = await page(0), member = await page(1)
  if (phase === 'boundary') {
    await navigate(member, '/servers'); await until(member, '!!document.querySelector(".server-list")', 'boundary list')
    const values = (await api(member, '/api/servers')).body.data.servers
    const files = fs.readdirSync(path.join(ROOT, 'review-output/round-03')).filter(x => /^http-.*\.json$/.test(x))
    const boundaries = files.map(x => JSON.parse(fs.readFileSync(path.join(ROOT,'review-output/round-03',x),'utf8'))).filter(x => x.fixed_fictional_ms != null)
    check('six-fixed-fictional-boundaries', boundaries.length === 6, { count: boundaries.length, actual_cross_day_execution: false })
    for (const b of boundaries) {
      const expected = b.create_response.body.data.server, actual = values.find(x => x.id === expected.id)
      check('boundary-api-' + b.fixed_fictional_ms, JSON.stringify(actual) === JSON.stringify(expected) && Date.parse(actual.updated_at) === b.fixed_fictional_ms, { actual, fixed_fictional_ms: b.fixed_fictional_ms })
      const expectedLocal = beijing(expected.updated_at)
      const dom = await js(member, `(()=>{const row=[...document.querySelectorAll('.server-list li')].find(x=>x.querySelector('h3').innerText===${JSON.stringify(expected.name)});row?.scrollIntoView();return row?.innerText})()`)
      check('boundary-dom-' + b.fixed_fictional_ms, dom.includes(expectedLocal), { fixed_fictional_ms: b.fixed_fictional_ms, expectedLocal, dom })
      await shot(member, 'fixed-ms-' + b.fixed_fictional_ms)
    }
  } else if (phase === 'restart') {
    const expected = JSON.parse(fs.readFileSync(path.join(STAGE, 'edge-expected.json'), 'utf8'))
    await navigate(member, '/servers'); await until(member, '!!document.querySelector(".server-list")', 'restart list')
    const actual = await api(member, '/api/servers')
    check('Y21-F01-process-restart-all-fields', actual.body.data.servers.some(x => JSON.stringify(x) === JSON.stringify(expected)), { expected, actual: actual.body.data.servers })
    check('Y21-F03-restart-api-iso', typeof expected.updated_at === 'string' && new Date(expected.updated_at).toISOString() === expected.updated_at, { iso: expected.updated_at })
    check('Y21-F03-restart-beijing-milliseconds', await js(member, `document.querySelector('.server-list').innerText.includes(${JSON.stringify(beijing(expected.updated_at))})`), { expected: beijing(expected.updated_at) })
    await shot(member, 'persisted-state')
    await navigate(head, '/management/servers'); await until(head, '!!document.querySelector(".server-list")', 'restart management list')
    await js(head, 'document.querySelector(".server-list").scrollIntoView()')
    check('Y21-F01-restarted-management-state-display', await js(head, 'document.querySelector(".server-list").innerText.includes("清单状态：已启用") && document.querySelector(".server-list").innerText.includes("版本：1")'), { sameId: expected.id })
    await shot(head, 'management-persisted-state')
  } else {
    await navigate(head, '/management'); await until(head, "!!document.querySelector('a[href=\"/management/servers\"]')", 'management navigation')
    await focus(head, 'a[href="/management/servers"]'); await key(head, 'Enter', 'Enter', 13)
    await until(head, '!!document.querySelector("#name") && !!document.querySelector(".server-panel:last-child button") && !document.querySelector(".server-panel:last-child button").disabled', 'management ready')
    const suffix = randomBytes(4).toString('hex'), name = `修复 ${phase} 原平台 A  B ${suffix}`
    const description = '明确虚构识别说明\n<script>显示为文本</script>'
    let start = report.requests.length
    await text(head, '#name', ' \u0085' + name + '\u3000')
    await key(head, 'Tab', 'Tab', 9); await head.send('Input.insertText', { text: description })
    await key(head, 'Tab', 'Tab', 9); await key(head, 'Enter', 'Enter', 13)
    await until(head, 'document.querySelector("#server-save-feedback")?.innerText.includes("已保存服务器") && !!document.querySelector(".server-list")', 'saved result')
    let events = actionEvents(start, 0)
    check('Y21-F02-save-context-before-post', hasContextBefore(events, 'POST'), events)
    const listed = await api(member, '/api/servers')
    const saved = listed.body.data.servers.find(x => x.name === name)
    check('Y21-F01-initial-fields-read', saved?.enabled === true && saved.version === 1 && typeof saved.updated_at === 'string' && /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$/.test(saved.updated_at) && Number.isFinite(Date.parse(saved.updated_at)) && saved.description === description, saved)
    fs.writeFileSync(path.join(STAGE, 'edge-expected.json'), JSON.stringify(saved, null, 2))
    check('Y21-F03-api-iso-roundtrip', new Date(saved.updated_at).toISOString() === saved.updated_at, { iso: saved.updated_at, epoch_ms: Date.parse(saved.updated_at) })
    check('Y21-F03-management-beijing-milliseconds', await js(head, `document.querySelector('.server-list').innerText.includes(${JSON.stringify(beijing(saved.updated_at))})`), { expected: beijing(saved.updated_at) })
    check('Y21-F01-management-state-display', await js(head, 'document.querySelector(".server-list").innerText.includes("清单状态：已启用") && document.querySelector(".server-list").innerText.includes("版本：1") && document.querySelector(".server-list").innerText.includes("北京时间")'), { id: saved.id, enabled: saved.enabled, version: saved.version, updated_at: saved.updated_at })
    await shot(head, 'saved-state-1280')
    await navigate(member, '/servers'); await until(member, '!!document.querySelector(".server-list")', 'member list')
    check('Y21-F03-member-beijing-milliseconds', await js(member, `document.querySelector('.server-list').innerText.includes(${JSON.stringify(beijing(saved.updated_at))})`), { expected: beijing(saved.updated_at) })
    check('Y21-F01-member-same-item-state', await js(member, `document.querySelector('.server-list').innerText.includes(${JSON.stringify(name)}) && document.querySelector('.server-list').innerText.includes('清单状态：已启用') && !document.querySelector('#name')`), { sameId: saved.id })
    await shot(member, 'member-state-1280')
    start = report.requests.length; await button(member, '刷新清单')
    await until(member, '!!document.querySelector(".server-list")', 'member refresh')
    events = actionEvents(start, 1)
    check('Y21-F02-read-context-before-get', hasContextBefore(events, 'GET'), events)
    // 在Request阶段真正暂停context请求，核对核实期间DOM和业务请求。
    let intercepted = arm(head, '/api/auth/context'); await pause(20)
    start = report.requests.length; await button(head, '刷新清单')
    let event = await intercepted
    await until(head, 'document.querySelector("main").innerText.includes("正在核实当前身份")', 'verification hidden')
    check('Y21-F02-verifying-conceals-sensitive-dom', await js(head, '!document.querySelector(".server-list") && !document.querySelector("#name")'), actionEvents(start, 0))
    check('Y21-F02-verifying-no-business', !actionEvents(start, 0).some(x => x.path === '/api/servers' || x.path === '/api/management/servers'), actionEvents(start, 0))
    await shot(head, 'verifying'); await release(head, event)
    await until(head, '!!document.querySelector(".server-list")', 'verified list restored')
    // 网络核实失败不给资格撤销结论，也不发清单GET。
    intercepted = arm(head, '/api/auth/context'); await pause(20)
    start = report.requests.length; await button(head, '刷新清单'); event = await intercepted; await release(head, event, true)
    await until(head, 'document.querySelector("main").innerText.includes("未能核实当前身份")', 'context error retry')
    check('Y21-F02-context-network-failure', await js(head, '!document.querySelector(".server-list") && !document.querySelector("dialog[open]") && !document.querySelector("#name")'), actionEvents(start, 0))
    check('Y21-F02-context-failure-no-business', !actionEvents(start, 0).some(x => x.path === '/api/servers' || x.path === '/api/management/servers'), actionEvents(start, 0))
    await shot(head, 'context-error'); await button(head, '核对当前登录状态')
    await until(head, '!!document.querySelector(".server-list") && !!document.querySelector("#name")', 'context retry restored')
    await text(head, '#name', name); await button(head, '保存服务器')
    await until(head, '!!document.querySelector("#name-error")', 'duplicate field error')
    check('Y21-F01-duplicate-no-overwrite', (await api(member, '/api/servers')).body.data.servers.find(x => x.id === saved.id)?.updated_at === saved.updated_at, { id: saved.id, updated_at: saved.updated_at })
    // 服务端提交后Response阶段断开；仅一次POST，不宣称未保存。
    const unknownName = name + ' 响应丢失'
    await text(head, '#name', unknownName); await text(head, '#description', description)
    intercepted = arm(head, '/api/management/servers', 'Response'); await pause(20)
    start = report.requests.length; await button(head, '保存服务器'); event = await intercepted
    await release(head, event, true)
    await until(head, 'document.querySelector("#server-save-feedback")?.innerText.includes("保存结果未确认")', 'unknown submit')
    check('Y21-F02-unknown-retains-draft-one-post', await js(head, `document.querySelector('#name').value===${JSON.stringify(unknownName)}`) && actionEvents(start, 0).filter(x => x.method === 'POST' && x.path === '/api/management/servers').length === 1, actionEvents(start, 0))
    await shot(head, 'unknown-submit'); await button(head, '刷新清单')
    await until(head, `document.querySelector('.server-list')?.innerText.includes(${JSON.stringify(unknownName)})`, 'unknown read reconciliation')
    check('Y21-F02-unknown-reconcile-no-replay', actionEvents(start, 0).filter(x => x.method === 'POST' && x.path === '/api/management/servers').length === 1, actionEvents(start, 0))
    // 延迟GET完成时先触发合成挂起/重核，旧响应不能复活清单。
    intercepted = arm(member, '/api/servers', 'Response'); await pause(20)
    await button(member, '刷新清单'); event = await intercepted
    await js(member, 'window.dispatchEvent(new Event("pagehide"))')
    await release(member, event); await pause(150)
    check('Y21-F02-synthetic-suspend-discards-late-list', await js(member, '!document.querySelector(".server-list")'), { lifecycle: 'synthetic pagehide', pausedStage: 'GET Response' })
    await js(member, 'window.dispatchEvent(new Event("pageshow"))')
    await until(member, '!!document.querySelector(".server-list")', 'pageshow verify')
    // 真实撤销普通成员；保持旧前台页面，刷新必须先context并按既有契约提醒。
    const target = privateData.accounts[1].account_id
    check('real-revoke-fixture', (await api(head, `/api/management/members/${target}/revoke`, {})).status === 200, { target, business: 'existing real revoke' })
    start = report.requests.length; await button(member, '刷新清单')
    await until(member, 'location.pathname==="/login" && !!document.querySelector("dialog[open]")', 'revocation notice')
    check('Y21-F02-preflight-revoked-no-business', !actionEvents(start, 1).some(x => x.path === '/api/servers' || x.path === '/api/management/servers') && await js(member, '!document.querySelector(".server-list")'), actionEvents(start, 1))
    await shot(member, 'real-revocation')
    const own = await api(member, '/api/me/membership-application')
    const applied = await api(member, '/api/me/membership-application', { platform_account: 'FictionalPlatform1', research_group: '明确虚构课题组1', expected_version: own.body.data.application.version })
    check('restore-fixture-real-reapply', applied.status === 200, { status: applied.status })
    const latest = await api(member, '/api/me/membership-application')
    check('restore-fixture-real-review', (await api(head, `/api/management/members/applications/${target}/review`, { decision: 'approved', expected_version: latest.body.data.application.version, reason: '' })).status === 200, { target })
    await api(member, '/api/auth/notices/ack', {})
    await navigate(member, '/servers'); await until(member, '!!document.querySelector(".server-list")', 'member restored')
    for (const width of [1440, 900, 640]) {
      await member.send('Emulation.setDeviceMetricsOverride', { width, height: 720, deviceScaleFactor: 1, mobile: false })
      check('window-' + width + '-no-page-overflow', await js(member, 'document.documentElement.scrollWidth<=innerWidth'), { width, height: 720, deviceScaleFactor: 1 })
      await shot(member, 'window-' + width)
    }
    const restored = (await api(member, '/api/servers')).body.data.servers.find(x => x.id === saved.id)
    check('Y21-F01-reads-and-revocation-preserve-fields', JSON.stringify(restored) === JSON.stringify(saved), restored)
  }
  report.result = 'passed'
} catch (error) {
  report.result = 'failed'; report.failure = error.message; report.failure_stack = error.stack
  process.exitCode = 1
} finally {
  for (const c of pages) { try { await c.send('Fetch.disable') } catch {} c.close() }
  if (browser) { for (const id of contexts) { try { await browser.send('Target.disposeBrowserContext', { browserContextId: id }) } catch {} } browser.close() }
  fs.writeFileSync(path.join(OUT, run + '.json'), JSON.stringify(report, null, 2))
  console.log(JSON.stringify({ phase, result: report.result, checks: report.checks.length, failed: report.checks.filter(x => !x.passed).length, failure: report.failure || null, report: 'edge/' + run + '.json' }))
}

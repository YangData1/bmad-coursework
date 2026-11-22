// 独立评审探针：仅连接调用者启动的临时库/MockSMTP服务。
import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import { mkdtemp, readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import os from 'node:os'
import assert from 'node:assert/strict'

const [base, output] = process.argv.slice(2)
const executable = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe'].find(existsSync)
const profile = await mkdtemp(path.join(os.tmpdir(), 'review-1-1-idna-'))
const browser = spawn(executable, ['--headless=new', '--no-first-run', '--no-default-browser-check', '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank'], { windowsHide: true, stdio: 'ignore' })
const pending = new Map()
let socket, sequence = 0, startRequests = 0
const pause = ms => new Promise(resolve => setTimeout(resolve, ms))
async function until(operation) {
  for (let i = 0; i < 150; i++) {
    try { const value = await operation(); if (value) return value } catch { /* 等待初始化 */ }
    await pause(100)
  }
  throw new Error('评审探针超时')
}
function call(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = ++sequence
    const timer = setTimeout(() => { pending.delete(id); reject(new Error(`${method}超时`)) }, 15000)
    pending.set(id, { resolve: value => { clearTimeout(timer); resolve(value) }, reject })
    socket.send(JSON.stringify({ id, method, params }))
  })
}
async function evaluate(expression) {
  const result = await call('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true })
  assert.ok(!result.exceptionDetails, '浏览器执行探针失败')
  return result.result.value
}
try {
  const port = await until(() => readFile(path.join(profile, 'DevToolsActivePort'), 'utf8'))
  const target = await (await fetch(`http://127.0.0.1:${port.split('\n')[0]}/json/new?about:blank`, { method: 'PUT' })).json()
  socket = new WebSocket(target.webSocketDebuggerUrl)
  await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject })
  socket.onmessage = event => {
    const message = JSON.parse(event.data)
    if (message.method === 'Network.requestWillBeSent' && message.params.request.url.endsWith('/api/auth/register/start')) startRequests++
    const operation = pending.get(message.id)
    if (!operation) return
    pending.delete(message.id)
    if (message.error) operation.reject(new Error(message.error.message))
    else operation.resolve(message.result)
  }
  const version = await call('Browser.getVersion')
  await call('Network.enable')
  await call('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false })
  await call('Page.navigate', { url: base + '/register' })
  await until(() => evaluate("!!document.getElementById('email')"))
  const cases = []
  for (const email of ['Test@例子。中国', 'Test@例子．中国', 'Test@例子｡中国']) {
    await evaluate(`(() => {
      const values = ${JSON.stringify({ login_name: 'IDNA_User', email, password: 'FictionalPassword' })};
      for (const [id, value] of Object.entries(values)) { const input = document.getElementById(id); input.value = value; input.dispatchEvent(new Event('input', { bubbles: true })); }
    })()`)
    await evaluate("document.querySelector('form').requestSubmit()")
    await until(() => evaluate("document.getElementById('email').getAttribute('aria-invalid') === 'true'"))
    const observed = await evaluate("({error:document.getElementById('email-error').textContent,step2:!!document.getElementById('code'),focused:document.activeElement.id})")
    assert.equal(startRequests, 0)
    cases.push({ email, ...observed, start_requests: startRequests })
  }
  await writeFile(path.join(output, 'idna-rejected.png'), Buffer.from((await call('Page.captureScreenshot', { format: 'png' })).data, 'base64'))
  // 同一服务、同一虚构输入直接走真实CSRF/API；只返回状态，不输出流程能力或码。
  const api = await evaluate(`(async () => {
    const csrf = await (await fetch('/api/auth/csrf')).json();
    const response = await fetch('/api/auth/register/start', { method: 'POST', headers: {'Content-Type':'application/json','X-CSRFToken':csrf.data.csrf_token}, body: JSON.stringify(${JSON.stringify({ login_name: 'IDNA_User', email: 'Test@例子。中国', password: 'FictionalPassword' })}) });
    const payload = await response.json();
    return { status:response.status, code:payload.code, state:payload.data?.send_state };
  })()`)
  assert.deepEqual(api, { status: 200, code: 'MAIL_ACCEPTED', state: 'accepted' })
  // 普通ASCII点号正向对照，使用不同本地部分避免同一scope冷却。
  await evaluate("document.getElementById('email').value='Control@例子.中国'; document.getElementById('email').dispatchEvent(new Event('input',{bubbles:true}))")
  await evaluate("document.querySelector('form').requestSubmit()")
  await until(() => evaluate("!!document.getElementById('code')"))
  const report = { recorded_at: new Date().toISOString(), version, cases, direct_api: api, ascii_dot_control_reached_step2: true, classification: '已复现当前缺陷，以上是观察断言；不表示AC通过', boundary: '仅自动化、临时库、MockSMTP、虚构地址；没有真实邮件或A人工操作' }
  await writeFile(path.join(output, 'idna-browser.json'), JSON.stringify(report, null, 2))
  console.log(JSON.stringify(report, null, 2))
} finally {
  if (socket?.readyState === WebSocket.OPEN) { try { await call('Browser.close') } catch {} socket.close() }
  if (browser.exitCode === null) browser.kill()
}

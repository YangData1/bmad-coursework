// 仅连接verify_idna.py启动的test/MockSMTP进程；不输出密码、流程能力或码。
import assert from 'node:assert/strict'
import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import { mkdtemp, readFile, writeFile } from 'node:fs/promises'
import os from 'node:os'
import path from 'node:path'

const [base, output] = process.argv.slice(2)
const executable = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe'].find(existsSync)
assert.ok(executable, '必须使用实际安装的Edge')
const profile = await mkdtemp(path.join(os.tmpdir(), 's11-idna-fix-edge-'))
const browser = spawn(executable, ['--headless=new', '--no-first-run', '--no-default-browser-check', '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank'], { windowsHide: true, stdio: 'ignore' })
const pending = new Map(), requests = [], responses = [], cases = []
let socket, sequence = 0, fillSequence = 0
async function until(operation) {
  for (let i = 0; i < 150; i++) {
    try { const result = await operation(); if (result) return result } catch { /* 等待页面/进程 */ }
    await new Promise(resolve => setTimeout(resolve, 100))
  }
  throw new Error('页面回归等待超时')
}
function call(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = ++sequence
    const timeout = setTimeout(() => { pending.delete(id); reject(new Error(`${method}超时`)) }, 15000)
    pending.set(id, { resolve: value => { clearTimeout(timeout); resolve(value) }, reject })
    socket.send(JSON.stringify({ id, method, params }))
  })
}
async function evaluate(expression) {
  const result = await call('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true })
  assert.ok(!result.exceptionDetails, '浏览器断言脚本失败')
  return result.result.value
}
async function fill(email) {
  await call('Page.navigate', { url: base + '/register' })
  await until(() => evaluate("!!document.getElementById('email')"))
  await evaluate(`(() => {
    const values = ${JSON.stringify({ login_name: `IDNA_User_${++fillSequence}`, email, password: 'FictionalPassword' })};
    for (const [id, value] of Object.entries(values)) {
      const input = document.getElementById(id);
      input.value = value; input.dispatchEvent(new Event('input', { bubbles: true }));
    }
  })()`)
}
async function submit() { await evaluate("document.querySelector('form').requestSubmit()") }
try {
  const port = await until(() => readFile(path.join(profile, 'DevToolsActivePort'), 'utf8'))
  const target = await (await fetch(`http://127.0.0.1:${port.split('\n')[0]}/json/new?about:blank`, { method: 'PUT' })).json()
  socket = new WebSocket(target.webSocketDebuggerUrl)
  await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject })
  socket.onmessage = event => {
    const message = JSON.parse(event.data)
    if (message.method === 'Network.requestWillBeSent' && message.params.request.url.endsWith('/api/auth/register/start')) {
      // 故意只取email字段，绝不记录完整postData。
      requests.push({ email: JSON.parse(message.params.request.postData).email, request_id: message.params.requestId })
    }
    if (message.method === 'Network.responseReceived' && message.params.response.url.endsWith('/api/auth/register/start')) {
      responses.push({ status: message.params.response.status, request_id: message.params.requestId })
    }
    const operation = pending.get(message.id)
    if (!operation) return
    pending.delete(message.id)
    if (message.error) operation.reject(new Error(message.error.message))
    else operation.resolve(message.result)
  }
  const version = await call('Browser.getVersion')
  await call('Page.enable')
  await call('Network.enable')
  await call('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false })
  for (const email of ['Bad@例子', 'Bad@@例子。中国', 'Bad@例子。中 国']) {
    await fill(email)
    const before = requests.length
    await submit()
    await until(() => evaluate("document.getElementById('email').getAttribute('aria-invalid') === 'true'"))
    assert.equal(requests.length, before)
    assert.equal(await evaluate("!!document.getElementById('code')"), false)
    cases.push({ email, kind: 'frontend_rejection', start_requests: 0, step2: false })
  }
  // 预校验并不代替后端：结构像邮箱但IDNA标签非法，真实API仍须独立拒绝。
  await fill('Bad@例子。。中国')
  let before = requests.length
  await submit()
  await until(() => evaluate("!!document.getElementById('email-error') && !document.querySelector('fieldset').disabled"))
  await until(() => responses.length === requests.length)
  assert.equal(requests.length - before, 1)
  assert.equal(responses.at(-1).status, 422)
  assert.equal(await evaluate("!!document.getElementById('code')"), false)
  cases.push({ email: 'Bad@例子。。中国', kind: 'independent_backend_rejection', start_requests: 1, status: 422, step2: false })
  await writeFile(path.join(output, 'invalid-domain.png'), Buffer.from((await call('Page.captureScreenshot', { format: 'png' })).data, 'base64'))
  const valid = ['Test@例子。中国', 'ASCII@例子.中国', 'Fullwidth@例子．中国', 'Halfwidth@例子｡中国', 'A。B+Tag@例子。中国']
  for (const [index, email] of valid.entries()) {
    await fill(email)
    before = requests.length
    await submit()
    await until(() => evaluate("!!document.getElementById('code') && !document.querySelector('fieldset').disabled"))
    await until(() => responses.length === requests.length)
    assert.equal(requests.length - before, 1)
    assert.equal(requests.at(-1).email, email)
    assert.equal(responses.at(-1).status, 200)
    const displayed = await evaluate("[...document.querySelectorAll('.identity dd')].at(-1).textContent")
    assert.equal(displayed, email)
    cases.push({ email, kind: 'accepted', start_requests: 1, status: 200, step2: true, displayed_email: displayed, submitted_email: requests.at(-1).email })
    await writeFile(path.join(output, `idna-step2-${index}.png`), Buffer.from((await call('Page.captureScreenshot', { format: 'png' })).data, 'base64'))
    if (index === 0) {
      await evaluate("const input=document.getElementById('code'); input.value='001234'; input.dispatchEvent(new Event('input',{bubbles:true}))")
      await submit()
      await until(() => evaluate("location.pathname === '/login' && document.body.innerText.includes('注册成功')"))
      cases.at(-1).completed_registration = true
      await writeFile(path.join(output, 'idna-registration-success.png'), Buffer.from((await call('Page.captureScreenshot', { format: 'png' })).data, 'base64'))
    }
  }
  const safety = await evaluate('({persistent_storage:localStorage.length+sessionStorage.length,viewport:[innerWidth,innerHeight],ratio:devicePixelRatio})')
  assert.equal(safety.persistent_storage, 0)
  await writeFile(path.join(output, 'idna-browser.json'), JSON.stringify({ recorded_at: new Date().toISOString(), version, cases, requests, responses, safety, scope: 'test临时库/MockSMTP，仅自动化；不是A人工或独立评审' }, null, 2))
  console.log(JSON.stringify({ version, cases, safety }, null, 2))
} catch (error) {
  if (socket?.readyState === WebSocket.OPEN) {
    await writeFile(path.join(output, 'failure.png'), Buffer.from((await call('Page.captureScreenshot', { format: 'png' })).data, 'base64'))
    await writeFile(path.join(output, 'failure.json'), JSON.stringify({ error: error.message, cases, requests, responses }, null, 2))
  }
  throw error
} finally {
  if (socket?.readyState === WebSocket.OPEN) { try { await call('Browser.close') } catch { /* 退出可能先断开 */ } socket.close() }
  if (browser.exitCode === null) browser.kill()
}

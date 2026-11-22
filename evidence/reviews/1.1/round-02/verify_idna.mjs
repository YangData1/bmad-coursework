// 评审复验：只连接run_idna.py启动的test/MockSMTP服务；不保存完整请求或能力。
import assert from 'node:assert/strict'
import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import { mkdtemp, readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import os from 'node:os'

const [base, output] = process.argv.slice(2)
const executable = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe'].find(existsSync)
assert.ok(executable)
const profile = await mkdtemp(path.join(os.tmpdir(), 's11-review-retest-'))
const browser = spawn(executable, ['--headless=new', '--no-first-run', '--no-default-browser-check', '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank'], { windowsHide: true, stdio: 'ignore' })
let socket, sequence = 0, formSequence = 0
const pending = new Map(), requests = [], responses = [], cases = []
async function until(operation) {
  for (let i = 0; i < 150; i++) {
    try { const value = await operation(); if (value) return value } catch {}
    await new Promise(resolve => setTimeout(resolve, 100))
  }
  throw new Error('复验等待超时')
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
  assert.ok(!result.exceptionDetails, '浏览器探针执行失败')
  return result.result.value
}
async function fill(email) {
  await call('Page.navigate', { url: base + '/register' })
  await until(() => evaluate("!!document.getElementById('email')"))
  await evaluate(`(() => {
    const values = ${JSON.stringify({ login_name: `Recheck_${++formSequence}`, email, password: 'FictionalPassword' })};
    for (const [id,value] of Object.entries(values)) {
      const element = document.getElementById(id); element.value = value; element.dispatchEvent(new Event('input',{bubbles:true}));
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
      requests.push({ id: message.params.requestId, email: JSON.parse(message.params.request.postData).email })
    }
    if (message.method === 'Network.responseReceived' && message.params.response.url.endsWith('/api/auth/register/start')) {
      responses.push({ id: message.params.requestId, status: message.params.response.status })
    }
    const task = pending.get(message.id)
    if (!task) return
    pending.delete(message.id)
    if (message.error) task.reject(new Error(message.error.message)); else task.resolve(message.result)
  }
  const version = await call('Browser.getVersion')
  await call('Page.enable'); await call('Network.enable')
  await call('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false })
  for (const email of ['', 'Bad@例子', 'Bad@@例子。中国', 'Bad@例子。中 国', 'Bad@。中国', 'Bad@例子。']) {
    await fill(email)
    const before = requests.length
    await submit()
    await until(() => evaluate("!!document.getElementById('email-error')"))
    assert.equal(requests.length, before)
    assert.equal(await evaluate("!!document.getElementById('code')"), false)
    cases.push({ kind: 'frontend_rejection', email, start_requests: 0, step2: false })
  }
  for (const email of ['Bad@例子。。中国', 'Bad@-例子。中国', 'Bad@例子。-中国']) {
    await fill(email)
    const before = requests.length
    await submit()
    await until(() => evaluate("!!document.getElementById('email-error') && !document.querySelector('fieldset').disabled"))
    await until(() => responses.length === requests.length)
    assert.equal(requests.length - before, 1)
    assert.equal(responses.at(-1).status, 422)
    assert.equal(await evaluate("!!document.getElementById('code')"), false)
    cases.push({ kind: 'backend_rejection', email, start_requests: 1, status: 422, step2: false })
  }
  await writeFile(path.join(output, 'invalid-input.png'), Buffer.from((await call('Page.captureScreenshot', { format: 'png' })).data, 'base64'))
  // 四种域分隔符、保留本地符号/大小写/加号、首尾空白和混合域标签。
  const valid = ['Test@例子。中国', 'ASCII@例子.中国', 'Fullwidth@例子．中国', 'Halfwidth@例子｡中国', 'A。B+Tag@例子。中国', '  A．B+Case@例子｡中国  ', 'Mixed@sub。例子．中国']
  for (const [index, email] of valid.entries()) {
    await fill(email)
    const before = requests.length
    await submit()
    await until(() => evaluate("!!document.getElementById('code') && !document.querySelector('fieldset').disabled"))
    await until(() => responses.length === requests.length)
    assert.equal(requests.length - before, 1)
    assert.equal(requests.at(-1).email, email)
    assert.equal(responses.at(-1).status, 200)
    const displayed = await evaluate("[...document.querySelectorAll('.identity dd')].at(-1).textContent")
    assert.equal(displayed, email.trim())
    await evaluate("const input=document.getElementById('code');input.value='001234';input.dispatchEvent(new Event('input',{bubbles:true}))")
    await submit()
    await until(() => evaluate("location.pathname === '/login' && document.body.innerText.includes('注册成功')"))
    cases.push({ kind: 'valid_completed', input_email: email, submitted_email: requests.at(-1).email, displayed_email: displayed, status: 200, completed: true })
    if (index === 0) await writeFile(path.join(output, 'idna-registration-success.png'), Buffer.from((await call('Page.captureScreenshot', { format: 'png' })).data, 'base64'))
  }
  const safety = await evaluate('({storage:localStorage.length+sessionStorage.length,viewport:[innerWidth,innerHeight],ratio:devicePixelRatio})')
  assert.equal(safety.storage, 0)
  const report = { recorded_at: new Date().toISOString(), version, cases, requests, responses, safety, result: '通过', scope: '本轮评审自动复验；test临时库/MockSMTP；不是A人工接受或真实投递' }
  await writeFile(path.join(output, 'browser-result.json'), JSON.stringify(report, null, 2))
  console.log(JSON.stringify({ version: version.product, frontend_rejections: 6, backend_rejections: 3, completed: 7, safety }))
} catch (error) {
  await writeFile(path.join(output, 'browser-failure.json'), JSON.stringify({ error: error.message, cases, requests, responses }, null, 2))
  throw error
} finally {
  if (socket?.readyState === WebSocket.OPEN) { try { await call('Browser.close') } catch {} socket.close() }
  if (browser.exitCode === null) browser.kill()
}

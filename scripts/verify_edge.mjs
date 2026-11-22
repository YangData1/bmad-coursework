// 使用已安装Edge和原生CDP，无全局工具安装。仅验证T-01基础页。
import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import { mkdir, mkdtemp, readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'

const [base, output] = process.argv.slice(2)
const executable = [
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
].find(existsSync)
if (!executable) throw new Error('未找到已安装Edge；不能计作浏览器通过')
await mkdir('.analysis', { recursive: true })
const profile = await mkdtemp(path.resolve('.analysis/edge-t01-'))
const browser = spawn(executable, [
  '--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check',
  '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank',
], { windowsHide: true, stdio: 'ignore' })
let socket
let nextId = 0
const pending = new Map()
const pause = ms => new Promise(resolve => setTimeout(resolve, ms))
async function until(operation) {
  const deadline = Date.now() + 20000
  while (Date.now() < deadline) {
    try { const result = await operation(); if (result) return result } catch { /* 等待进程/页面 */ }
    await pause(100)
  }
  throw new Error('Edge检查等待超时')
}
function call(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = ++nextId
    const timeout = setTimeout(() => { pending.delete(id); reject(new Error(`${method}超时`)) }, 15000)
    pending.set(id, { resolve: value => { clearTimeout(timeout); resolve(value) }, reject })
    socket.send(JSON.stringify({ id, method, params }))
  })
}
async function evaluate(expression) {
  const result = await call('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })
  if (result.exceptionDetails) throw new Error('浏览器脚本执行失败')
  return result.result.value
}
async function connected() {
  return until(() => evaluate("document.body.innerText.includes('应用基础已连接') && !document.querySelector('button')?.disabled"))
}
try {
  const portText = await until(() => readFile(path.join(profile, 'DevToolsActivePort'), 'utf8'))
  const debuggingBase = `http://127.0.0.1:${portText.split('\n')[0]}`
  const target = await (await fetch(`${debuggingBase}/json/new?${encodeURIComponent(base + '/setup')}`, { method: 'PUT' })).json()
  socket = new WebSocket(target.webSocketDebuggerUrl)
  await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject })
  socket.onmessage = event => {
    const message = JSON.parse(event.data)
    const operation = pending.get(message.id)
    if (!operation) return
    pending.delete(message.id)
    if (message.error) operation.reject(new Error(message.error.message))
    else operation.resolve(message.result)
  }
  const version = await call('Browser.getVersion')
  await call('Page.enable')
  await call('Network.enable')
  await connected()
  const checks = []
  for (const [width, height] of [[1280, 720], [1440, 900], [640, 720]]) {
    await call('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false })
    const dimensions = await evaluate('({width:innerWidth,height:innerHeight,overflow:document.documentElement.scrollWidth > innerWidth,ratio:devicePixelRatio})')
    if (dimensions.width !== width || dimensions.overflow || dimensions.ratio !== 1) throw new Error('窗口尺寸或布局检查失败')
    const shot = await call('Page.captureScreenshot', { format: 'png' })
    await writeFile(path.join(output, `edge-${width}.png`), Buffer.from(shot.data, 'base64'))
    checks.push(`${width}×${height} CSS像素、100%设备比例、无整页横向溢出`)
  }
  await evaluate("document.querySelector('button').focus()")
  await call('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13 })
  await call('Input.dispatchKeyEvent', { type: 'keyUp', key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13 })
  await connected()
  if (!await evaluate("document.activeElement.tagName === 'BUTTON'")) throw new Error('键盘焦点丢失')
  await call('Network.setBlockedURLs', { urls: [base + '/api/system/status'] })
  await evaluate("document.querySelector('button').click()")
  await until(() => evaluate("!!document.querySelector('[role=alert]') && !document.body.innerText.includes('应用基础已连接')"))
  await call('Network.setBlockedURLs', { urls: [] })
  await evaluate("document.querySelector('button').click()")
  await connected()
  checks.push('键盘Enter重新检查、网络失败提示、清除旧成功状态及恢复重试通过')
  const api = await evaluate(`(async () => {
    const csrf = await (await fetch('/api/auth/csrf', {cache:'no-store'})).json();
    const missing = await fetch('/api/not-delivered', {method:'POST'});
    const valid = await fetch('/api/not-delivered', {method:'POST',headers:{'X-CSRFToken':csrf.data.csrf_token}});
    return {missing:missing.status,valid:valid.status,storage:localStorage.length+sessionStorage.length};
  })()`)
  if (api.missing !== 422 || api.valid !== 404 || api.storage !== 0) throw new Error('浏览器CSRF或存储边界失败')
  checks.push('真实浏览器Cookie/CSRF有效与缺失路径通过；无localStorage/sessionStorage内容')
  await writeFile(path.join(output, 'edge-results.json'), JSON.stringify({
    version, checks, api, mode: 'headless Edge 开发自检，不替代A实际操作或新评审',
  }, null, 2))
  console.log(JSON.stringify({ version, checks, api }, null, 2))
} finally {
  if (socket?.readyState === WebSocket.OPEN) {
    try { await call('Browser.close') } catch { /* 退出可能先断开连接 */ }
    socket.close()
  }
  if (browser.exitCode === null) browser.kill()
}

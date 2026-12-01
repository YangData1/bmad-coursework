// 稳定Edge原生CDP；每次独立临时浏览器配置，只允许本机隔离应用。
import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import { mkdir, mkdtemp, readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'

export const pause = ms => new Promise(resolve => setTimeout(resolve, ms))
export function expect(value, message) { if (!value) throw new Error(message) }
export async function until(fn, message = '等待页面状态超时') {
  const deadline = Date.now() + 15000
  while (Date.now() < deadline) { try { if (await fn()) return } catch {} await pause(100) }
  throw new Error(message)
}
export async function open(base, output) {
  if (!/^http:\/\/127\.0\.0\.1:\d+$/.test(base)) throw new Error('仅允许本机隔离地址')
  const executable = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe'].find(existsSync)
  if (!executable) throw new Error('未找到稳定Edge')
  await mkdir(output, { recursive: true })
  const profile = await mkdtemp(path.resolve('.analysis/edge-usage-'))
  const child = spawn(executable, ['--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check', '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank'], { windowsHide: true, stdio: 'ignore' })
  let port
  await until(async () => { port = (await readFile(path.join(profile, 'DevToolsActivePort'), 'utf8')).split('\n')[0]; return !!port })
  const target = await (await fetch(`http://127.0.0.1:${port}/json/new?${encodeURIComponent(base + '/login')}`, { method: 'PUT' })).json()
  const socket = new WebSocket(target.webSocketDebuggerUrl)
  await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject })
  let sequence = 0; const pending = new Map()
  socket.onmessage = event => {
    const response = JSON.parse(event.data), entry = pending.get(response.id)
    if (!entry) return
    pending.delete(response.id); clearTimeout(entry.timer)
    if (response.error) entry.reject(new Error(response.error.message)); else entry.resolve(response.result)
  }
  function call(method, params = {}) {
    return new Promise((resolve, reject) => {
      const id = ++sequence, timer = setTimeout(() => { pending.delete(id); reject(new Error(method + '超时')) }, 15000)
      pending.set(id, { resolve, reject, timer }); socket.send(JSON.stringify({ id, method, params }))
    })
  }
  async function evaluate(expression) {
    const result = await call('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true })
    if (result.exceptionDetails) throw new Error('浏览器表达式失败：' + JSON.stringify(result.exceptionDetails.exception?.description || result.exceptionDetails.text))
    return result.result.value
  }
  async function key(key, code = key, windowsVirtualKeyCode = 13, modifiers = 0) {
    const fields = { key, code, windowsVirtualKeyCode, modifiers }
    await call('Input.dispatchKeyEvent', { type: 'keyDown', ...fields, ...(key === 'Enter' ? { text: '\r' } : {}) })
    await call('Input.dispatchKeyEvent', { type: 'keyUp', ...fields })
  }
  async function fill(id, value) {
    await evaluate(`document.getElementById(${JSON.stringify(id)}).focus()`)
    await key('a', 'KeyA', 65, 2); await call('Input.insertText', { text: value })
  }
  async function clickText(text, tag = 'button') {
    await evaluate(`[...document.querySelectorAll(${JSON.stringify(tag)})].find(node=>node.textContent.trim()===${JSON.stringify(text)}).focus()`)
    await key('Enter', 'Enter', 13)
  }
  async function navigate(route) {
    // Page.navigate返回不保证新文档/SPA已就绪，不能让上一页的拒绝文字满足下一页断言。
    const marker = 'usage-navigation-' + (++sequence)
    await evaluate(`window.usageNavigationMarker=${JSON.stringify(marker)}`)
    const result = await call('Page.navigate', { url: base + route })
    if (result.errorText) throw new Error('页面导航失败：' + result.errorText)
    await until(() => evaluate(`window.usageNavigationMarker!==${JSON.stringify(marker)} && document.readyState==='complete' && !!document.querySelector('#app h1')`), '新页面文档尚未就绪：' + route)
  }
  async function login(identifier, password) {
    await navigate('/login')
    await until(() => evaluate("!!document.getElementById('identifier') && !document.querySelector('fieldset').disabled"))
    await fill('identifier', identifier); await key('Tab', 'Tab', 9)
    expect(await evaluate("document.activeElement.id==='password'"), 'Tab应到密码')
    await call('Input.insertText', { text: password }); await key('Tab', 'Tab', 9)
    expect(await evaluate("document.activeElement.type==='submit'"), 'Tab应到登录按钮')
    await key('Enter', 'Enter', 13)
    await until(() => evaluate("location.pathname==='/account' && !!document.querySelector('[data-account=email]')"))
  }
  async function api(route, body) {
    return evaluate(`(async()=>{
      const headers={'Content-Type':'application/json'};
      ${body === undefined ? '' : "const csrf=await(await fetch('/api/auth/csrf')).json();headers['X-CSRFToken']=csrf.data.csrf_token;"}
      const response=await fetch(${JSON.stringify(route)},{headers,${body === undefined ? '' : `method:'POST',body:JSON.stringify(${JSON.stringify(body)}),`}cache:'no-store'});
      return {status:response.status,body:await response.json(),cache:response.headers.get('cache-control')};})()`)
  }
  async function screenshot(name) {
    await writeFile(path.join(output, name + '.png'), Buffer.from((await call('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true })).data, 'base64'))
  }
  await call('Page.enable'); await call('Network.enable')
  await call('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false })
  return { call, evaluate, key, fill, clickText, navigate, login, api, screenshot, async close() {
    try { await call('Browser.close') } catch {} socket.close(); if (child.exitCode === null) child.kill()
  } }
}

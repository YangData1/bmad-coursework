// 已安装Edge、独立临时配置、CDP真实输入事件。仅连接强制MockSMTP验证进程。
import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import { mkdir, mkdtemp, readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'

const [base, output] = process.argv.slice(2)
const executable = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe'].find(existsSync)
if (!executable) throw new Error('未找到稳定Edge')
await mkdir(output, { recursive: true })
const profile = await mkdtemp(path.resolve('.analysis/edge-registration-'))
const browser = spawn(executable, ['--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check', '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank'], { windowsHide: true, stdio: 'ignore' })
let socket, nextId = 0
let dropped = false
const pending = new Map()
const pause = ms => new Promise(resolve => setTimeout(resolve, ms))
async function until(operation) {
  const end = Date.now() + 20000
  while (Date.now() < end) {
    try { const value = await operation(); if (value) return value } catch { /* 等待页面 */ }
    await pause(100)
  }
  throw new Error('Edge页面检查超时')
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
  if (result.exceptionDetails) throw new Error('浏览器断言脚本错误')
  return result.result.value
}
async function key(key, code, windowsVirtualKeyCode) {
  await call('Input.dispatchKeyEvent', { type: 'keyDown', key, code, windowsVirtualKeyCode, ...(key === 'Enter' ? { text: '\r', unmodifiedText: '\r' } : {}) })
  await call('Input.dispatchKeyEvent', { type: 'keyUp', key, code, windowsVirtualKeyCode })
}
async function text(value) { await call('Input.insertText', { text: value }) }
async function fill(name, email) {
  await evaluate("document.getElementById('login_name').focus()")
  await text(name)
  await key('Tab', 'Tab', 9)
  if (!await evaluate("document.activeElement.id === 'email'")) throw new Error('Tab未到邮箱')
  await text(email)
  await key('Tab', 'Tab', 9)
  if (!await evaluate("document.activeElement.id === 'password'")) throw new Error('Tab未到密码')
  await text('FictionalPassword甲')
}
async function readyStep2() { await until(() => evaluate("!!document.getElementById('code') && !document.querySelector('fieldset').disabled")) }
try {
  const port = await until(() => readFile(path.join(profile, 'DevToolsActivePort'), 'utf8'))
  const target = await (await fetch(`http://127.0.0.1:${port.split('\n')[0]}/json/new?${encodeURIComponent(base + '/register')}`, { method: 'PUT' })).json()
  socket = new WebSocket(target.webSocketDebuggerUrl)
  await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject })
  socket.onmessage = async event => {
    const message = JSON.parse(event.data)
    if (message.method === 'Fetch.requestPaused') {
      if (!dropped && message.params.request.url.endsWith('/complete')) {
        dropped = true
        await call('Fetch.failRequest', { requestId: message.params.requestId, errorReason: 'Aborted' })
      } else await call('Fetch.continueRequest', { requestId: message.params.requestId })
      return
    }
    const operation = pending.get(message.id)
    if (!operation) return
    pending.delete(message.id)
    if (message.error) operation.reject(new Error(message.error.message))
    else operation.resolve(message.result)
  }
  const version = await call('Browser.getVersion')
  await call('Page.enable'); await call('Network.enable')
  await call('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false })
  await until(() => evaluate("!!document.getElementById('login_name')"))
  await evaluate("document.getElementById('login_name').focus()")
  await key('Tab', 'Tab', 9); await key('Tab', 'Tab', 9); await key('Tab', 'Tab', 9)
  await key('Enter', 'Enter', 13)
  await until(() => evaluate("document.activeElement.id === 'login_name' && document.activeElement.getAttribute('aria-invalid') === 'true'"))
  await fill('Edge_甲', 'edge-fictional@example.org')
  await writeFile(path.join(output, 'edge-step1-1280.png'), Buffer.from((await call('Page.captureScreenshot', { format: 'png' })).data, 'base64'))
  await key('Tab', 'Tab', 9)
  if (!await evaluate("document.activeElement.type === 'submit'")) throw new Error('Tab未到提交按钮')
  // 1.2新增身份核实后，公共注册的在途响应不能因普通切回被丢弃。
  await evaluate(`window.originalFetch=window.fetch;window.registerHeld=false;window.contextChecked=false;
    window.fetch=async (...args)=>{const r=await window.originalFetch(...args);if(args[0]==='/api/auth/register/start'){window.registerHeld=true;await new Promise(resolve=>window.releaseRegistration=resolve)}if(args[0]==='/api/auth/context')window.contextChecked=true;return r}`)
  await key('Enter', 'Enter', 13)
  await until(() => evaluate('window.registerHeld'))
  await evaluate("window.dispatchEvent(new Event('focus'))")
  await until(() => evaluate('window.contextChecked'))
  await evaluate('window.releaseRegistration();window.fetch=window.originalFetch')
  await readyStep2()
  const checks = ['键盘Tab依次资料输入、Enter提交、字段错误关联和首错误聚焦','公共注册发码响应在途时切回核实身份，注册流程仍正常继续']
  if (!await evaluate("document.getElementById('password').value === '' && [...document.querySelectorAll('button')].find(b => b.textContent.includes('重新获取验证码')).disabled")) throw new Error('密码未清空或未限制重发')
  for (const [width, height] of [[1280, 720], [1440, 900], [640, 720]]) {
    await call('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false })
    const layout = await evaluate('({width:innerWidth,overflow:document.documentElement.scrollWidth>innerWidth,ratio:devicePixelRatio,minInput:Math.min(...[...document.querySelectorAll("input")].map(i=>i.getBoundingClientRect().height))})')
    if (layout.width !== width || layout.overflow || layout.ratio !== 1 || layout.minInput < 44) throw new Error('布局/控件基线失败')
    await writeFile(path.join(output, `edge-step2-${width}.png`), Buffer.from((await call('Page.captureScreenshot', { format: 'png' })).data, 'base64'))
    checks.push(`${width}×${height}/100%无整页横向溢出，输入至少44px`)
  }
  await evaluate("document.getElementById('code').focus()")
  await text('999999'); await key('Enter', 'Enter', 13)
  await until(() => evaluate("document.body.innerText.includes('剩余4次') && !document.querySelector('fieldset').disabled"))
  await evaluate("document.getElementById('code').focus()")
  await text('001234'); await key('Enter', 'Enter', 13)
  await until(() => evaluate("location.pathname === '/login' && document.body.innerText.includes('注册成功')"))
  checks.push('错误码反馈和计数、前导零正确码完成、回登录提示；1.2已接入密码登录表单')
  await writeFile(path.join(output, 'edge-success.png'), Buffer.from((await call('Page.captureScreenshot', { format: 'png' })).data, 'base64'))
  await call('Page.navigate', { url: base + '/register' })
  await until(() => evaluate("!!document.getElementById('login_name')"))
  await fill('Edge_乙', 'edge-second@example.org'); await key('Enter', 'Enter', 13)
  await readyStep2()
  await call('Fetch.enable', { patterns: [{ urlPattern: '*api/auth/register/complete', requestStage: 'Response' }] })
  await text('001234'); await key('Enter', 'Enter', 13)
  await until(() => evaluate("document.body.innerText.includes('暂未确认提交结果')"))
  if (!dropped) throw new Error('未实际丢弃提交响应')
  await call('Fetch.disable')
  await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent.includes('核对注册结果')).focus()")
  await key('Enter', 'Enter', 13)
  await until(() => evaluate("location.pathname === '/login' && document.body.innerText.includes('注册成功')"))
  checks.push('真实提交响应在接收阶段丢失→结果不明→手动核对→成功提示；无自动重放')
  await call('Page.navigate', { url: base + '/register' })
  await until(() => evaluate("!!document.getElementById('login_name')"))
  const safety = await evaluate("({storage:localStorage.length+sessionStorage.length,inputs:[...document.querySelectorAll('input')].map(i=>i.value),shared:document.body.innerText.includes('服务器列表')})")
  if (safety.storage || safety.inputs.some(Boolean) || safety.shared) throw new Error('刷新状态/共享导航边界失败')
  checks.push('刷新无流程/密码恢复、浏览器持久存储空、无共享导航')
  await writeFile(path.join(output, 'edge-results.json'), JSON.stringify({ version, checks, safety, mode: '无界面稳定Edge开发自检，不代替A人工操作/真实邮件/新聊天评审' }, null, 2))
  console.log(JSON.stringify({ version, checks, safety }, null, 2))
} catch (error) {
  if (socket?.readyState === WebSocket.OPEN) {
    await writeFile(path.join(output, 'edge-failure.png'), Buffer.from((await call('Page.captureScreenshot', { format: 'png' })).data, 'base64'))
    await writeFile(path.join(output, 'edge-failure.json'), JSON.stringify({ error: error.message, page: await evaluate('({url:location.pathname,text:document.body.innerText,focused:document.activeElement.id,tag:document.activeElement.tagName})') }, null, 2))
  }
  throw error
} finally {
  if (socket?.readyState === WebSocket.OPEN) {
    try { await call('Browser.close') } catch { /* 退出可能先断开 */ }
    socket.close()
  }
  if (browser.exitCode === null) browser.kill()
}

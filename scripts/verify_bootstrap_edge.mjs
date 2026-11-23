// T-02：仅连接隔离工具，实际稳定Edge、原账号密码及当前角色/能力。
import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import { mkdir, mkdtemp, readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
const [base, output, expectedId] = process.argv.slice(2)
if (!/^http:\/\/127\.0\.0\.1:\d+$/.test(base) || !process.env.T02_TEST_PASSWORD) throw new Error('只支持隔离本机运行前置')
const executable = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe'].find(existsSync)
if (!executable) throw new Error('未找到稳定Edge')
await mkdir(output, { recursive: true })
const profile = await mkdtemp(path.resolve('.analysis/edge-t02-'))
const edge = spawn(executable, ['--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check', '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank'], { windowsHide: true, stdio: 'ignore' })
const pause = ms => new Promise(r => setTimeout(r, ms))
async function until(fn) {
  const end = Date.now() + 15000
  while (Date.now() < end) { try { if (await fn()) return } catch {} await pause(100) }
  throw new Error('等待页面状态超时')
}
function expect(value, message) { if (!value) throw new Error(message) }
let socket, call
try {
  let port
  await until(async () => { try { port = (await readFile(path.join(profile, 'DevToolsActivePort'), 'utf8')).split('\n')[0]; return !!port } catch { return false } })
  const target = await (await fetch(`http://127.0.0.1:${port}/json/new?${encodeURIComponent(base + '/login')}`, { method: 'PUT' })).json()
  socket = new WebSocket(target.webSocketDebuggerUrl)
  await new Promise((r, j) => { socket.onopen = r; socket.onerror = j })
  let next = 0; const pending = new Map()
  socket.onmessage = event => {
    const result = JSON.parse(event.data), entry = pending.get(result.id)
    if (!entry) return
    pending.delete(result.id); clearTimeout(entry.timer)
    if (result.error) entry.reject(new Error(result.error.message)); else entry.resolve(result.result)
  }
  call = (method, params = {}) => new Promise((resolve, reject) => {
    const id = ++next, timer = setTimeout(() => { pending.delete(id); reject(new Error(method + '超时')) }, 15000)
    pending.set(id, { resolve, reject, timer }); socket.send(JSON.stringify({ id, method, params }))
  })
  async function evaluate(expression) {
    const result = await call('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true })
    if (result.exceptionDetails) throw new Error('浏览器检查失败')
    return result.result.value
  }
  async function key(key, code, windowsVirtualKeyCode) {
    await call('Input.dispatchKeyEvent', { type: 'keyDown', key, code, windowsVirtualKeyCode, ...(key === 'Enter' ? { text: '\r' } : {}) })
    await call('Input.dispatchKeyEvent', { type: 'keyUp', key, code, windowsVirtualKeyCode })
  }
  const version = await call('Browser.getVersion')
  await call('Page.enable'); await call('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false })
  await until(() => evaluate("!!document.getElementById('identifier') && !document.querySelector('fieldset').disabled"))
  await evaluate("document.getElementById('identifier').focus()")
  await call('Input.insertText', { text: 'T02_虚构演示' }); await key('Tab', 'Tab', 9)
  expect(await evaluate("document.activeElement.id==='password'"), '密码焦点不符')
  await call('Input.insertText', { text: process.env.T02_TEST_PASSWORD }); await key('Tab', 'Tab', 9); await key('Enter', 'Enter', 13)
  await until(() => evaluate("location.pathname==='/account' && document.body.innerText.includes('主管理员')"))
  const identity = await evaluate("fetch('/api/auth/context').then(r=>r.json()).then(r=>r.data)")
  expect(identity.account.account_id === Number(expectedId) && identity.account.role === 'head', '稳定ID/角色不符')
  expect(Object.values(identity.permissions).every(Boolean), '当前角色能力不符')
  expect(await evaluate("document.body.innerText.includes('尚未交付')"), '未交付管理功能边界缺失')
  expect(await evaluate("document.body.innerText.includes('主管理员同时具备有效成员和管理员能力')"), '角色能力说明缺失')
  for (const width of [1280, 1440, 640]) {
    await call('Emulation.setDeviceMetricsOverride', { width, height: 720, deviceScaleFactor: 1, mobile: false })
    await writeFile(path.join(output, `account-${width}.png`), Buffer.from((await call('Page.captureScreenshot', { format: 'png' })).data, 'base64'))
  }
  await evaluate("[...document.querySelectorAll('a')].find(a=>a.textContent.includes('查看或办理')).click()")
  await until(() => evaluate("location.pathname==='/membership' && document.querySelector('.status-tag')?.textContent.trim()==='通过'"))
  await writeFile(path.join(output, 'approved.png'), Buffer.from((await call('Page.captureScreenshot', { format: 'png' })).data, 'base64'))
  await call('Page.navigate', { url: base + '/account' })
  await until(() => evaluate("!![...document.querySelectorAll('button')].find(b=>b.textContent==='退出登录')"))
  await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='退出登录').focus()")
  await key('Enter', 'Enter', 13)
  await until(() => evaluate("location.pathname==='/login' && !!document.getElementById('identifier')"))
  expect(await evaluate("fetch('/api/auth/context').then(r=>r.status)") === 401, '退出未收回会话')
  await writeFile(path.join(output, 'results.json'), JSON.stringify({ version, account_id: Number(expectedId), role: 'head', keyboard_login_original_password: true, current_permissions: identity.permissions, application_approved: true, logout: true, widths: [1280, 1440, 640], human_acceptance: null }, null, 2))
  console.log('Edge：原密码登录原ID、主管理员/有效成员/当前角色能力、未交付说明、申请已通过及退出通过。')
} catch (error) {
  try {
    if (call) await writeFile(path.join(output, 'failure.png'), Buffer.from((await call('Page.captureScreenshot', { format: 'png' })).data, 'base64'))
  } catch {}
  throw error
} finally {
  try { if (call) await call('Browser.close') } catch {}
  socket?.close()
  if (edge.exitCode === null) edge.kill()
}

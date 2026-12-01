// 可见的专用Edge及响应闸门。用户亲自登录/点击；不读取任何口令文件。
import { spawn, execFileSync } from 'node:child_process'
import { existsSync } from 'node:fs'
import { readFile, writeFile, mkdir } from 'node:fs/promises'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const here = path.dirname(fileURLToPath(import.meta.url))
const root = path.resolve(here, '../../../..')
const stateFile = path.join(root, '.analysis/usage-manual-supplement.json')
const action = process.argv[2]
const python = path.join(root, '.venv/Scripts/python.exe')
function checked() {
  const code = `import sys,json;sys.path.insert(0,${JSON.stringify(path.join(root, 'scripts'))});import usage_registration_manual as m;p=m.workspace();v=m.own_process(p);assert v and v['port']==8022;print(json.dumps({'workspace':str(p),'port':v['port']}))`
  return JSON.parse(execFileSync(python, ['-c', code], { cwd: root, encoding: 'utf8', windowsHide: true }))
}
const current = checked()
const base = `http://127.0.0.1:${current.port}`
const pause = ms => new Promise(resolve => setTimeout(resolve, ms))
async function until(fn) {
  const deadline = Date.now() + 15000
  while (Date.now() < deadline) { try { const value = await fn(); if (value) return value } catch {} await pause(100) }
  throw Error('等待指定隔离浏览器状态超时')
}
async function connect(saved) {
  if (saved.workspace !== current.workspace || !saved.profile.startsWith(path.join(current.workspace, 'edge-supplement-'))) throw Error('不是当前虚构副本的辅助浏览器')
  const [port] = (await readFile(path.join(saved.profile, 'DevToolsActivePort'), 'utf8')).split('\n')
  if (!/^\d+$/.test(port)) throw Error('调试端口无效')
  const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()
  const target = targets.find(value => value.type === 'page' && value.url.startsWith(base + '/'))
  if (!target) throw Error('专用浏览器中没有当前隔离页面')
  if (!target.webSocketDebuggerUrl.startsWith(`ws://127.0.0.1:${port}/`)) throw Error('调试地址不符')
  const socket = new WebSocket(target.webSocketDebuggerUrl)
  await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject })
  let seq = 0; const pending = new Map()
  socket.onmessage = event => { const value = JSON.parse(event.data); const entry = pending.get(value.id); if (!entry) return; pending.delete(value.id); clearTimeout(entry.timer); value.error ? entry.reject(Error(value.error.message)) : entry.resolve(value.result) }
  const call = (method, params) => new Promise((resolve, reject) => { const id = ++seq; const timer = setTimeout(() => { pending.delete(id); reject(Error('CDP请求超时')) }, 15000); pending.set(id, { resolve, reject, timer }); socket.send(JSON.stringify({ id, method, params })) })
  async function evaluate(expression) {
    const result = await call('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })
    if (result.exceptionDetails) throw Error(result.exceptionDetails.exception?.description || '辅助表达式失败')
    return result.result.value
  }
  return { socket, call, evaluate }
}
if (action === 'preflight') {
  console.log('已核对本轮虚构副本、运行进程、8022端口及产品/构建指纹；未打开浏览器、未读取口令。')
} else if (action === 'open') {
  if (existsSync(stateFile)) {
    let existing
    try { existing = await connect(JSON.parse(await readFile(stateFile, 'utf8'))) } catch {}
    if (existing) { existing.socket.close(); throw Error('辅助窗口已经运行，请使用原窗口；不要重复打开') }
  }
  const executable = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe'].find(existsSync)
  if (!executable) throw Error('未找到Edge')
  const profile = path.join(current.workspace, 'edge-supplement-' + Date.now()); await mkdir(profile)
  const child = spawn(executable, ['--no-first-run', '--no-default-browser-check', '--remote-debugging-port=0', `--user-data-dir=${profile}`, base + '/login'], { cwd: root, stdio: 'ignore', detached: true })
  child.unref()
  const saved = { workspace: current.workspace, profile, pid: child.pid }
  await writeFile(stateFile, JSON.stringify(saved), 'utf8')
  const browser = await until(() => connect(saved)); browser.socket.close()
  console.log('已打开补查专用可见Edge。请亲自登录Review_甲，进入长名称服务器，确认编号1；不要创建新登记。')
} else {
  const saved = JSON.parse(await readFile(stateFile, 'utf8'))
  const browser = await connect(saved)
  try {
    if (['arm-overlap', 'arm-notice'].includes(action)) {
      if (!(await browser.evaluate('!!window.usageManualGate'))) await browser.evaluate(await readFile(path.join(here, 'manual-gates.js'), 'utf8'))
      await browser.evaluate(action === 'arm-overlap' ? 'window.usageManualGate.armOverlap()' : 'window.usageManualGate.armNotice()')
      console.log(action === 'arm-overlap' ? '已准备。切回补查窗口，点击产品“核对已保存结果”，按黄色辅助框提示释放，再观察重试。' : '已准备真实退出响应闸门。')
    } else if (action === 'status') {
      const value = await browser.evaluate('window.usageManualGate?.status() || {phase:"not-armed",path:location.pathname}')
      const name = 'supplement-observation-' + Date.now()
      await writeFile(path.join(here, name + '.json'), JSON.stringify({ observedAt: new Date().toISOString(), evidenceType: 'machine observation, not human acceptance', ...value }, null, 2))
      console.log(JSON.stringify(value, null, 2))
    } else if (action === 'reset-member') {
      if (!(await browser.evaluate('window.usageManualGate?.status().phase === "notice-armed"'))) throw Error('先准备提醒闸门')
      execFileSync(python, [path.join(root, 'scripts/verify_usage_registration_runtime.py'), '--reset-member', '--workspace', current.workspace], { cwd: root, windowsHide: true, stdio: 'pipe' })
      console.log('已仅在本轮虚构库经Mock找回流程重置甲；真实邮件0。切回补查Edge观察身份提醒。甲的新虚构密码为：虚构重置Usage_22。乙与主管不变。')
    } else if (action === 'close') {
      await browser.call('Browser.close'); console.log('已关闭补查专用Edge；原甲/乙窗口及服务保持。')
    } else throw Error('用法：open / arm-overlap / arm-notice / reset-member / status / close')
  } finally { browser.socket.close() }
}

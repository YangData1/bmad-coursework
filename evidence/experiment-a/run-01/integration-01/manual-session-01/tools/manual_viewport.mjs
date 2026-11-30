// 仅调整本次专用浏览器窗口、读取视口尺寸；不读取应用状态或执行验收操作。
import fs from 'node:fs/promises'
import path from 'node:path'

const [label, widthText, heightText] = process.argv.slice(2)
if (!/^[a-z0-9-]+$/.test(label || '')) throw Error('需要明确记录标签')
const desired = { width: Number(widthText), height: Number(heightText) }
if (![desired.width, desired.height].every(Number.isInteger) || desired.width < 700 || desired.width > 1600 || desired.height < 500 || desired.height > 900) throw Error('视口范围错误')
const out = path.resolve('evidence/manual-session-01', `viewport-${label}.json`)
try { await fs.access(out); throw Error('记录已存在，不覆盖') } catch (error) { if (error.code !== 'ENOENT') throw error }
const observations = []
const measurement = '({innerWidth:window.innerWidth,innerHeight:window.innerHeight,outerWidth:window.outerWidth,outerHeight:window.outerHeight,devicePixelRatio:window.devicePixelRatio,visualScale:window.visualViewport?.scale,screenAvailWidth:window.screen.availWidth,screenAvailHeight:window.screen.availHeight})'
for (const port of [9241, 9242]) {
  const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`, { signal: AbortSignal.timeout(3000) })).json()
  const page = targets.find(t => t.type === 'page' && t.url.startsWith('http://127.0.0.1:8041/'))
  if (!page) throw Error(`专用窗口${port}缺少本轮页面`)
  const address = new URL(page.webSocketDebuggerUrl)
  if (address.hostname !== '127.0.0.1' || Number(address.port) !== port) throw Error('调试地址超出本轮边界')
  const socket = new WebSocket(address)
  await new Promise((resolve, reject) => { socket.addEventListener('open', resolve, { once: true }); socket.addEventListener('error', reject, { once: true }) })
  let sequence = 0
  const pending = new Map()
  socket.addEventListener('message', event => {
    const message = JSON.parse(event.data)
    const handler = pending.get(message.id)
    if (!handler) return
    pending.delete(message.id)
    clearTimeout(handler.timer)
    if (message.error) handler.reject(Error(JSON.stringify(message.error)))
    else handler.resolve(message.result)
  })
  function call(method, params = {}) {
    const id = ++sequence
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => { pending.delete(id); reject(Error(`超时:${method}`)) }, 5000)
      pending.set(id, { resolve, reject, timer })
      socket.send(JSON.stringify({ id, method, params }))
    })
  }
  try {
    const original = await call('Browser.getWindowForTarget', { targetId: page.id })
    const before = (await call('Runtime.evaluate', { expression: measurement, returnByValue: true })).result.value
    if (original.bounds.windowState !== 'normal') await call('Browser.setWindowBounds', { windowId: original.windowId, bounds: { windowState: 'normal' } })
    let measured = before
    for (let i = 0; i < 4 && (measured.innerWidth !== desired.width || measured.innerHeight !== desired.height); i++) {
      const { bounds } = await call('Browser.getWindowForTarget', { targetId: page.id })
      await call('Browser.setWindowBounds', { windowId: original.windowId, bounds: { left: port === 9241 ? 0 : 50, top: 0, width: bounds.width + desired.width - measured.innerWidth, height: bounds.height + desired.height - measured.innerHeight } })
      await new Promise(resolve => setTimeout(resolve, 200))
      measured = (await call('Runtime.evaluate', { expression: measurement, returnByValue: true })).result.value
    }
    observations.push({ port, role: port === 9241 ? 'manager' : 'member', page_url: page.url, before, after: measured, exact_desired_viewport: measured.innerWidth === desired.width && measured.innerHeight === desired.height, recorded_at_utc: new Date().toISOString() })
  } finally { socket.close() }
}
const record = { label, requested_css_viewport: desired, observations, browser_methods: ['Browser.getWindowForTarget', 'Browser.setWindowBounds', 'Runtime.evaluate(window dimensions only)'], application_state_read: false, application_input_or_submission: false, human_result: null, note: '仅尺寸准备证据，不代替本人键盘/视觉检查；Full access与专用浏览器不构成OS强隔离。' }
await fs.writeFile(out, JSON.stringify(record, null, 2), { flag: 'wx' })
console.log(JSON.stringify(record, null, 2))
if (!observations.every(x => x.exact_desired_viewport)) process.exitCode = 1

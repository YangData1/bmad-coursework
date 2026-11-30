// 仅本轮两个专用页面的短暂网络故障；保持恢复控制，不读取请求头/正文/应用状态。
import fs from 'node:fs'
import path from 'node:path'

const runId = process.argv[2]
if (!/^identity-\d{2}$/.test(runId || '')) throw Error('运行编号错误')
const root = path.resolve('.')
if (root.toLowerCase() !== String.raw`D:\CourseLabs\ExperimentA\run-01\integration\manual-session-01`.toLowerCase()) throw Error('只能在本次人工环境运行')
const stateFile = path.join(root, 'evidence/manual-session-01', `offline-${runId}.json`)
const eventsFile = path.join(root, 'evidence/manual-session-01', `offline-${runId}-events.jsonl`)
const restoreFile = path.join(root, 'runtime', `offline-${runId}-restore.json`)
for (const file of [stateFile, eventsFile, restoreFile]) if (fs.existsSync(file)) throw Error('已有同编号记录，禁止覆盖历史运行')
fs.writeFileSync(eventsFile, '', { flag: 'wx' })
const record = { run_id: runId, pid: process.pid, status: 'preparing', started_at_utc: new Date().toISOString(), automatic_restore_after_ms: 900000, restore_control: restoreFile, targets: [], recovery: [], human_result: null, product_modified: false, database_modified: false, windows_network_modified: false, request_headers_or_bodies_recorded: false, application_state_read: false }
const clients = []
let requestStop = null
let auditFailure = null
function save() {
  const temp = stateFile + '.tmp'
  fs.writeFileSync(temp, JSON.stringify(record, null, 2))
  fs.renameSync(temp, stateFile)
}
function event(kind, fields = {}) {
  try { fs.appendFileSync(eventsFile, JSON.stringify({ at_utc: new Date().toISOString(), kind, ...fields }) + '\n') }
  catch (error) { auditFailure = 'audit_write_failed'; requestStop?.('audit_write_failed') }
}
save()

async function connect(spec) {
  const response = await fetch(`http://127.0.0.1:${spec.port}/json/list`, { signal: AbortSignal.timeout(3000) })
  const targets = await response.json()
  const pages = targets.filter(t => t.type === 'page' && t.url.startsWith('http://127.0.0.1:8041/'))
  if (pages.length !== 1 || new URL(pages[0].url).pathname !== spec.expectedPath) throw Error(`专用页面${spec.port}未处在已确认的准备路径`)
  const page = pages[0]
  const address = new URL(page.webSocketDebuggerUrl)
  if (address.hostname !== '127.0.0.1' || Number(address.port) !== spec.port || !address.pathname.startsWith('/devtools/page/')) throw Error('调试地址超出本轮范围')
  const socket = new WebSocket(address)
  await new Promise((resolve, reject) => {
    const timer = setTimeout(() => { socket.close(); reject(Error('调试连接超时')) }, 5000)
    socket.addEventListener('open', () => { clearTimeout(timer); resolve() }, { once: true })
    socket.addEventListener('error', () => { clearTimeout(timer); reject(Error('调试连接失败')) }, { once: true })
  })
  const client = { spec, socket, pending: new Map(), contextRequests: new Set(), sequence: 0, closed: false, offlineApplied: false, networkEnabled: false }
  socket.addEventListener('close', () => {
    client.closed = true
    for (const handler of client.pending.values()) { clearTimeout(handler.timer); handler.reject(Error('调试连接已关闭')) }
    client.pending.clear()
    if (client.offlineApplied) requestStop?.('debug_connection_closed')
  })
  socket.addEventListener('error', () => requestStop?.('debug_connection_error'))
  socket.addEventListener('message', message => {
    const data = JSON.parse(message.data)
    if (data.id) {
      const handler = client.pending.get(data.id)
      if (!handler) return
      client.pending.delete(data.id); clearTimeout(handler.timer)
      if (data.error) handler.reject(Error(`CDP请求失败:${data.error.code}:${data.error.message}`))
      else handler.resolve(data.result)
      return
    }
    const info = data.params
    if (data.method === 'Network.requestWillBeSent') {
      const url = new URL(info.request.url)
      if (url.origin === 'http://127.0.0.1:8041' && url.pathname === '/api/auth/context' && info.request.method === 'GET') {
        client.contextRequests.add(info.requestId)
        event('identity_context_request', { port: spec.port, request_id: info.requestId })
      }
    } else if (data.method === 'Network.loadingFailed' && client.contextRequests.has(info.requestId)) {
      event('identity_context_loading_failed', { port: spec.port, request_id: info.requestId, error: info.errorText, canceled: Boolean(info.canceled) })
      client.contextRequests.delete(info.requestId)
    } else if (data.method === 'Network.responseReceived' && client.contextRequests.has(info.requestId)) {
      event('identity_context_http_status', { port: spec.port, request_id: info.requestId, status: info.response.status })
      client.contextRequests.delete(info.requestId)
    }
  })
  client.call = (method, params = {}) => new Promise((resolve, reject) => {
    if (client.closed) { reject(Error('调试连接已关闭')); return }
    const id = ++client.sequence
    const timer = setTimeout(() => { client.pending.delete(id); reject(Error(`CDP请求超时:${method}`)) }, 5000)
    client.pending.set(id, { resolve, reject, timer })
    socket.send(JSON.stringify({ id, method, params }))
  })
  record.targets.push({ role: spec.role, port: spec.port, target_id: page.id, page_url: page.url })
  return client
}

let stopReason = 'setup_failure'
try {
  // 两个目标均核实完成后才施加故障，顺序执行。
  for (const spec of [{ role: 'manager', port: 9241, expectedPath: '/management/members' }, { role: 'member', port: 9242, expectedPath: '/platform-accounts' }]) clients.push(await connect(spec))
  for (const client of clients) {
    await client.call('Network.enable'); client.networkEnabled = true
    await client.call('Network.emulateNetworkConditions', { offline: true, latency: 0, downloadThroughput: -1, uploadThroughput: -1, connectionType: 'none' })
    client.offlineApplied = true
    event('offline_applied', { port: client.spec.port })
  }
  if (auditFailure) throw Error(auditFailure)
  record.status = 'active'
  record.activated_at_utc = new Date().toISOString()
  record.auto_restore_deadline_utc = new Date(Date.now() + record.automatic_restore_after_ms).toISOString()
  save()
  event('all_targets_active', { deadline_utc: record.auto_restore_deadline_utc })
  stopReason = await new Promise(resolve => {
    let done = false
    let timer, poll
    requestStop = reason => {
      if (done) return
      done = true; clearTimeout(timer); clearInterval(poll); resolve(reason)
    }
    timer = setTimeout(() => requestStop('automatic_restore_deadline'), record.automatic_restore_after_ms)
    poll = setInterval(() => {
      if (!fs.existsSync(restoreFile)) return
      try {
        const control = JSON.parse(fs.readFileSync(restoreFile, 'utf8'))
        record.restore_control_received_at_utc = new Date().toISOString()
        requestStop(typeof control.reason === 'string' ? control.reason.slice(0, 100) : 'restore_control_received')
      } catch { requestStop('restore_control_read_error') }
    }, 400)
    process.once('SIGINT', () => requestStop('SIGINT'))
    process.once('SIGTERM', () => requestStop('SIGTERM'))
  })
} catch (error) {
  record.setup_or_runtime_error = String(error.message).slice(0, 500)
  event('helper_error', { message: record.setup_or_runtime_error })
} finally {
  record.status = 'restoring'
  record.stop_reason = stopReason
  record.restore_started_at_utc = new Date().toISOString()
  try { save() } catch { auditFailure = 'state_write_failed' }
  for (const client of clients) {
    const recovery = { port: client.spec.port, had_offline_override: client.offlineApplied, online_override_acknowledged: false, network_domain_disabled: false }
    try {
      if (client.closed) throw Error('连接关闭，需协调另核恢复')
      await client.call('Network.emulateNetworkConditions', { offline: false, latency: 0, downloadThroughput: -1, uploadThroughput: -1, connectionType: 'other' })
      recovery.online_override_acknowledged = true; client.offlineApplied = false
      if (client.networkEnabled) { await client.call('Network.disable'); recovery.network_domain_disabled = true }
      event('online_restored', { port: client.spec.port })
    } catch (error) { recovery.error = String(error.message).slice(0, 300); event('restore_unverified', { port: client.spec.port, message: recovery.error }) }
    record.recovery.push(recovery)
    client.socket.close()
  }
  record.restored_at_utc = new Date().toISOString()
  record.status = record.recovery.length === clients.length && record.recovery.every(x => x.online_override_acknowledged) ? 'restored' : 'restore_unverified'
  if (record.setup_or_runtime_error && clients.length === 0) record.status = 'setup_failed_no_targets_changed'
  if (auditFailure) record.audit_error = auditFailure
  save()
  event('helper_finished', { status: record.status, stop_reason: stopReason })
  if (record.status !== 'restored' || record.setup_or_runtime_error || auditFailure) process.exitCode = 1
}

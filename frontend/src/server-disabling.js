import { reactive, watch } from 'vue'
import { request } from './api.js'

const denied = code => ['LOGIN_REQUIRED', 'SESSION_RESET', 'FORBIDDEN', 'HEAD_INVALID'].includes(code)
const definite = code => denied(code) || ['VALIDATION_ERROR', 'VERSION_CONFLICT', 'CSRF_INVALID',
  'DATABASE_BUSY', 'SERVER_NOT_FOUND', 'BAD_REQUEST', 'UNSUPPORTED_MEDIA_TYPE', 'REQUEST_TOO_LARGE'].includes(code)
const unknown = '暂未确认提交结果，请先核对已保存结果，再决定是否重试。'
const valid = (result, id) => result?.server?.id === id && typeof result.server.name === 'string' &&
  typeof result.server.description === 'string' && typeof result.server.enabled === 'boolean' &&
  Number.isSafeInteger(result.server.version) && result.server.version > 0 &&
  Number.isFinite(Date.parse(result.server.updated_at)) && Number.isSafeInteger(result.open_count) && result.open_count >= 0

export function createServerDisabling(auth, send = request, { onSaved = () => {}, refreshList = async () => {}, latestServer = () => null } = {}) {
  const state = reactive({ targetId: null, saved: null, openCount: null, confirmation: null,
    busy: false, verifying: false, status: 'idle', feedback: 'idle', message: '', needsCheck: true })
  let operation = 0, epoch = 0, verifying = 0, disposed = false, owner = auth.state.account?.account_id
  const pending = new Set()
  const allowed = () => !disposed && auth.state.status === 'authenticated' && auth.state.account && auth.state.permissions?.management === true
  const same = (run, id, account) => run === operation && id === state.targetId && allowed() && auth.state.account.account_id === account
  function clear() {
    ++operation; state.targetId = null; state.saved = null; state.openCount = null; state.confirmation = null
    state.busy = false; state.verifying = false; state.status = 'idle'; state.feedback = 'idle'
    state.message = ''; state.needsCheck = true; pending.clear()
  }
  const stop = watch(() => [auth.state.status, auth.state.account?.account_id, auth.state.permissions?.management], () => {
    ++epoch; state.confirmation = null
    const next = auth.state.account?.account_id
    if (auth.state.status === 'error') {
      // 核实网络失败不等于失权；清内容，但保留本次数字原ID和未知标记供恢复后核对。
      ++operation; state.busy = false; state.verifying = false; state.saved = null; state.openCount = null
      state.needsCheck = true; state.status = 'error'; state.feedback = pending.has(state.targetId) ? 'unknown' : 'error'
      state.message = pending.has(state.targetId) ? unknown : '未能核实当前身份，请先重试身份核实，再按原ID核对。'
    } else if (auth.state.status === 'anonymous' || (next != null && owner != null && next !== owner) ||
        (auth.state.status === 'authenticated' && next != null && !auth.state.permissions?.management)) clear()
    else if (!verifying) {
      ++operation; state.busy = false; state.verifying = false; state.saved = null; state.openCount = null
      state.needsCheck = true; state.status = 'idle'
      state.feedback = pending.has(state.targetId) ? 'unknown' : 'idle'
      state.message = pending.has(state.targetId) ? unknown : '请重新核对原服务器当前状态。'
    }
    if (next != null) owner = next
  }, { flush: 'sync' })
  async function verify(run, id, account) {
    ++verifying; state.verifying = true
    try { return await auth.check() && same(run, id, account) }
    finally { --verifying; if (run === operation) state.verifying = false }
  }
  async function load() {
    if (!allowed() || state.busy || state.targetId == null) return false
    const run = ++operation, id = state.targetId, account = auth.state.account.account_id
    state.busy = true; state.confirmation = null; state.saved = null; state.openCount = null
    state.status = 'loading'; state.needsCheck = true
    try {
      if (!(await verify(run, id, account))) return false
      const stamp = epoch
      try {
        await refreshList()
        if (!same(run, id, account) || stamp !== epoch) return false
        const result = await send(`/api/management/servers/${id}/disable-result`)
        if (!same(run, id, account) || stamp !== epoch) return false
        if (!valid(result, id)) throw new Error('原服务器核对响应无效')
        if ((latestServer(id)?.version || 0) > result.server.version) throw new Error('旧服务器版本响应已忽略')
        const wasPending = pending.has(id); pending.delete(id)
        state.saved = result.server; state.openCount = result.open_count; state.status = 'ready'; state.needsCheck = false
        state.feedback = 'checked'
        state.message = `当前清单${result.server.enabled ? '已启用' : '已停用'}，未结束登记 ${result.open_count} 条。` +
          (wasPending ? '这是当前已保存事实，不能据此确定某次未确认请求的经过；需要时请重新明确确认。' : '请核对目标和影响。')
        onSaved(result.server)
        return true
      } catch (error) {
        if (!same(run, id, account) || stamp !== epoch) return false
        state.status = 'error'; state.feedback = pending.has(id) ? 'unknown' : 'error'
        state.message = '未能核对原服务器当前状态，不能判断提交结果或未结束登记数量，请重试核对。'
        if (denied(error.code)) await verify(run, id, account)
        return false
      }
    } finally {
      if (run === operation) {
        state.busy = false; state.verifying = false
        if (state.status === 'loading') { state.status = 'error'; state.message = '核对被身份变化打断，请重新核对原服务器。' }
      }
    }
  }
  async function select(id) {
    if (!allowed() || !Number.isSafeInteger(id) || id < 1) return false
    ++operation; state.busy = false; state.verifying = false; state.confirmation = null
    state.targetId = id; state.saved = null; state.openCount = null; state.status = 'idle'; state.needsCheck = true
    state.feedback = pending.has(id) ? 'unknown' : 'idle'; state.message = pending.has(id) ? unknown : ''
    return load()
  }
  function ask() {
    const latest = latestServer(state.targetId)
    if (latest && state.saved && latest.version > state.saved.version) { observeServer(latest); return false }
    if (!allowed() || state.busy || state.needsCheck || !state.saved?.enabled || pending.has(state.targetId)) return false
    state.confirmation = { ...state.saved, account_id: auth.state.account.account_id }
    return true
  }
  function cancel() { state.confirmation = null }
  async function confirm() {
    const base = state.confirmation
    if (!base || !allowed() || state.busy || state.needsCheck || base.id !== state.targetId ||
        base.account_id !== auth.state.account.account_id) return false
    const run = ++operation, id = base.id, account = base.account_id
    state.confirmation = null; state.busy = true; state.feedback = 'verifying'; state.message = ''
    try {
      if (!(await verify(run, id, account))) return false
      const stamp = epoch
      await refreshList()
      if (!same(run, id, account) || stamp !== epoch) return false
      const latest = latestServer(id)
      if (latest && latest.version > base.version) { observeServer(latest); return false }
      pending.add(id); state.needsCheck = true; state.feedback = 'saving'; state.message = unknown
      try {
        const result = await send(`/api/management/servers/${id}/disable`, { method: 'POST', body: { expected_version: base.version } })
        if (!same(run, id, account) || stamp !== epoch) return false
        if (!valid(result, id) || result.server.enabled || result.open_count !== 0 || result.server.version < base.version) throw new Error('停用响应未确认完整结果')
        if ((latestServer(id)?.version || 0) > result.server.version) throw new Error('旧服务器版本响应已忽略')
        pending.delete(id); state.saved = result.server; state.openCount = 0; state.status = 'ready'; state.needsCheck = false
        state.feedback = 'saved'; state.message = '当前清单已停用，该台全部未结束登记已管理关闭；已本人结束及其他服务器保持。实际停用由管理员在 AutoDL 处理。'
        onSaved(result.server)
        return true
      } catch (error) {
        if (!same(run, id, account) || stamp !== epoch) return false
        if (definite(error.code)) pending.delete(id)
        state.feedback = definite(error.code) ? 'error' : 'unknown'; state.message = definite(error.code) ? error.message : unknown
        if (denied(error.code)) await verify(run, id, account)
        return false
      }
    } catch {
      if (same(run, id, account)) {
        state.needsCheck = true; state.feedback = 'error'; state.message = '未能完成当前身份或清单核对，本次未发送停用，请重新核对。'
      }
      return false
    } finally { if (run === operation) { state.busy = false; state.verifying = false } }
  }
  function observeServer(row) {
    if (!allowed() || row.id !== state.targetId || row.version <= (state.saved?.version ?? latestServer(row.id)?.version ?? 0)) return
    ++operation; state.busy = false; state.verifying = false; state.confirmation = null
    state.saved = row; state.status = 'ready'; state.needsCheck = true
    state.openCount = null
    state.feedback = pending.has(row.id) ? 'unknown' : 'checked'
    state.message = '已核实到其他操作的新管理版本，请按原ID重新核对后明确确认；旧请求不自动重放。'
  }
  function captureOperation() {
    const run = operation, id = state.targetId, account = owner
    return () => same(run, id, account)
  }
  function dispose() { disposed = true; stop(); clear() }
  return { state, select, load, ask, cancel, confirm, captureOperation, dispose, observeServer }
}

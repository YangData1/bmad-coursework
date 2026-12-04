import { reactive, watch } from 'vue'
import { request } from './api.js'

// 与后端 str.strip() 使用相同的 Unicode 空白集合；不改内部字符及大小写。
const edgeSpace = '[\\u0009-\\u000d\\u001c-\\u0020\\u0085\\u00a0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000]'
export const serverName = value => value.replace(new RegExp(`^${edgeSpace}+|${edgeSpace}+$`, 'gu'), '')
// API的Z字符串是UTC瞬间，仅在此格式化为北京时间；保留三位毫秒，不手动加8小时。
export const serverUpdatedAt = value => new Date(value).toLocaleString('zh-CN', {
  timeZone: 'Asia/Shanghai', hour12: false, year: 'numeric', month: '2-digit', day: '2-digit',
  hour: '2-digit', minute: '2-digit', second: '2-digit', fractionalSecondDigits: 3,
}) + '（北京时间）'

const denied = code => ['LOGIN_REQUIRED', 'SESSION_RESET', 'FORBIDDEN', 'HEAD_INVALID'].includes(code)
const knownFailure = code => ['VALIDATION_ERROR', 'SERVER_NAME_EXISTS', 'CSRF_INVALID', 'DATABASE_BUSY',
  'LOGIN_REQUIRED', 'SESSION_RESET', 'FORBIDDEN', 'HEAD_INVALID', 'BAD_REQUEST', 'UNSUPPORTED_MEDIA_TYPE', 'REQUEST_TOO_LARGE'].includes(code)

const unknownMessage = '保存结果未确认，请刷新清单核对后再决定是否重试。'

export function createServers(auth, send = request, { managing = false } = {}) {
  const state = reactive({ servers: [], listStatus: 'idle', listError: '', name: '', description: '',
    saving: false, verifying: false, saveStatus: 'idle', saveMessage: '', fields: {} })
  let epoch = 0, command = 0, reads = 0, disposed = false, postPending = false
  let owner = auth.state.account?.account_id
  const knownServers = new Map()
  function observeServer(row) {
    const old = knownServers.get(row.id)
    const current = old && old.version > row.version ? old : row
    knownServers.set(row.id, current)
    state.servers = state.servers.map(item => item.id === row.id ? current : item)
    return current
  }
  const managementPage = () => typeof managing === 'function' ? managing() : managing
  const allowed = () => !disposed && auth.state.status === 'authenticated' &&
    auth.state.account != null && auth.state.permissions?.shared === true &&
    (!managementPage() || auth.state.permissions?.management === true)
  const canSave = () => allowed() && auth.state.permissions?.management === true
  const current = (run, generation, account) => run === command && generation === epoch &&
    allowed() && auth.state.account.account_id === account
  function clearDraft() { state.name = ''; state.description = ''; state.fields = {} }
  function clearList() { ++reads; state.servers = []; state.listStatus = 'idle'; state.listError = '' }
  const stop = watch(() => [auth.state.status, auth.state.account?.account_id,
    auth.state.permissions?.shared, auth.state.permissions?.management], () => {
    ++epoch; clearList()
    // 操作前核实同样清清单；同一管理者的普通草稿和确定反馈可以保留。
    if (!state.verifying) {
      state.fields = {}
      if (postPending || state.saveStatus === 'unknown') {
        state.saveStatus = 'unknown'; state.saveMessage = unknownMessage
      } else { state.saveStatus = 'idle'; state.saveMessage = '' }
    }
    const nextOwner = auth.state.account?.account_id
    if ((nextOwner != null && nextOwner !== owner) || ['anonymous', 'error'].includes(auth.state.status) ||
      (auth.state.status === 'authenticated' && auth.state.account && auth.state.permissions?.management === false)) {
      clearDraft(); state.saveStatus = 'idle'; state.saveMessage = ''
      knownServers.clear()
    }
    if (nextOwner != null) owner = nextOwner
  }, { flush: 'sync' })

  async function verify(run, account, management = false) {
    state.verifying = true; clearList()
    try {
      const verified = await auth.check()
      return verified && run === command && allowed() && auth.state.account.account_id === account &&
        (!management || canSave())
    } finally { state.verifying = false }
  }

  async function read(run, account, verifyIdentity = true) {
    if (verifyIdentity && !(await verify(run, account))) return false
    const generation = epoch, id = ++reads
    state.listStatus = 'loading'; state.listError = ''
    try {
      const result = await send(managementPage() ? '/api/management/servers' : '/api/servers')
      if (!current(run, generation, account) || id !== reads) return false
      if (!Array.isArray(result.servers)) throw new Error('清单响应无效')
      state.servers = result.servers.map(row => {
        const old = knownServers.get(row.id)
        const current = old && old.version > row.version ? old : row
        knownServers.set(row.id, current)
        return current
      })
      state.listStatus = result.servers.length ? 'ready' : 'empty'
      return true
    } catch (error) {
      if (!current(run, generation, account) || id !== reads) return false
      state.servers = []; state.listStatus = 'error'
      state.listError = '未能读取服务器清单，请重试；尚不能判断清单是否为空。'
      if (denied(error.code)) await verify(run, account)
      return false
    }
  }

  async function load() {
    if (state.saving || state.verifying || !allowed()) return false
    const run = ++command, account = auth.state.account.account_id
    return read(run, account)
  }

  async function loadVerified() {
    if (!allowed() || state.saving || state.verifying) return false
    return read(++command, auth.state.account.account_id, false)
  }

  async function save() {
    if (state.saving || state.verifying || !canSave()) return false
    const run = ++command, account = auth.state.account.account_id
    state.fields = {}; state.saveMessage = ''; state.saveStatus = 'idle'
    state.saving = true
    try {
      if (!(await verify(run, account, true))) return false
      const name = serverName(state.name)
      if (!name) { state.fields = { name: '请填写原平台完整名称，不能全为空白。' }; return false }
      const generation = epoch, body = { name, description: state.description }
      state.saveStatus = 'saving'; postPending = true
      try {
        const result = await send('/api/management/servers', { method: 'POST', body })
        if (!current(run, generation, account) || !canSave()) return false
        if (!result.server || result.server.name !== name || result.server.description !== body.description) throw new Error('保存响应无效')
        postPending = false
        state.saveStatus = 'saved'; state.saveMessage = `已保存服务器“${result.server.name}”。有效成员可在服务器列表查看。`
        clearDraft()
        await read(run, account)
        return true
      } catch (error) {
        if (!current(run, generation, account) || !canSave()) return false
        postPending = false
        state.fields = error.fieldErrors || {}
        state.saveStatus = knownFailure(error.code) ? 'error' : 'unknown'
        state.saveMessage = knownFailure(error.code) ? error.message : unknownMessage
        if (denied(error.code)) await verify(run, account, true)
        return false
      }
    } finally { postPending = false; state.saving = false }
  }
  function dispose() {
    disposed = true; ++command; ++epoch; stop(); clearDraft(); clearList()
    state.saveMessage = ''; state.saveStatus = 'idle'; knownServers.clear()
  }
  return { state, load, loadVerified, save, dispose, observeServer, latestServer: id => knownServers.get(id) }
}

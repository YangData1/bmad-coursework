import { reactive, watch } from 'vue'
import { request } from './api.js'

// 与后端 str.strip() 使用相同的 Unicode 空白集合；不改内部字符及大小写。
const edgeSpace = '[\\u0009-\\u000d\\u001c-\\u0020\\u0085\\u00a0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000]'
export const serverName = value => value.replace(new RegExp(`^${edgeSpace}+|${edgeSpace}+$`, 'gu'), '')

const denied = code => ['LOGIN_REQUIRED', 'SESSION_RESET', 'FORBIDDEN', 'HEAD_INVALID'].includes(code)
const knownFailure = code => ['VALIDATION_ERROR', 'SERVER_NAME_EXISTS', 'CSRF_INVALID', 'DATABASE_BUSY',
  'LOGIN_REQUIRED', 'SESSION_RESET', 'FORBIDDEN', 'HEAD_INVALID', 'BAD_REQUEST', 'UNSUPPORTED_MEDIA_TYPE', 'REQUEST_TOO_LARGE'].includes(code)

export function createServers(auth, send = request) {
  const state = reactive({ servers: [], listStatus: 'idle', listError: '', name: '', description: '',
    saving: false, saveStatus: 'idle', saveMessage: '', fields: {} })
  let epoch = 0, reads = 0, disposed = false
  let owner = auth.state.account?.account_id
  const allowed = () => !disposed && auth.state.status === 'authenticated' &&
    auth.state.account != null && auth.state.permissions?.shared === true
  const canSave = () => allowed() && auth.state.permissions?.management === true
  const current = (generation, account) => generation === epoch && allowed() && auth.state.account.account_id === account
  function clearDraft() { state.name = ''; state.description = ''; state.fields = {} }
  const stop = watch(() => [auth.state.status, auth.state.account?.account_id,
    auth.state.permissions?.shared, auth.state.permissions?.management], () => {
    ++epoch; ++reads
    state.servers = []; state.listStatus = 'idle'; state.listError = ''; state.fields = {}
    state.saveStatus = state.saving ? 'unknown' : 'idle'
    state.saveMessage = state.saving ? '保存结果未确认，请刷新清单核对后再决定是否重试。' : ''
    const nextOwner = auth.state.account?.account_id
    if ((nextOwner != null && nextOwner !== owner) || ['anonymous', 'error'].includes(auth.state.status) ||
      (auth.state.status === 'authenticated' && auth.state.account && auth.state.permissions?.management === false)) clearDraft()
    if (nextOwner != null) owner = nextOwner
  }, { flush: 'sync' })

  async function load() {
    if (!allowed()) return false
    const generation = epoch, account = auth.state.account.account_id, id = ++reads
    state.servers = []; state.listStatus = 'loading'; state.listError = ''
    try {
      const result = await send('/api/servers')
      if (!current(generation, account) || id !== reads) return false
      if (!Array.isArray(result.servers)) throw new Error('清单响应无效')
      state.servers = result.servers
      state.listStatus = result.servers.length ? 'ready' : 'empty'
      return true
    } catch (error) {
      if (!current(generation, account) || id !== reads) return false
      state.servers = []; state.listStatus = 'error'
      state.listError = '未能读取服务器清单，请重试；尚不能判断清单是否为空。'
      if (denied(error.code)) await auth.check()
      return false
    }
  }

  async function save() {
    if (state.saving || !canSave()) return false
    state.fields = {}; state.saveMessage = ''; state.saveStatus = 'idle'
    const name = serverName(state.name)
    if (!name) { state.fields = { name: '请填写原平台完整名称，不能全为空白。' }; return false }
    const generation = epoch, account = auth.state.account.account_id
    const body = { name, description: state.description }
    state.saving = true; state.saveStatus = 'saving'
    try {
      const result = await send('/api/management/servers', { method: 'POST', body })
      if (!current(generation, account) || !canSave()) return false
      if (!result.server || result.server.name !== name || result.server.description !== body.description) throw new Error('保存响应无效')
      state.saveStatus = 'saved'; state.saveMessage = `已保存服务器“${result.server.name}”。有效成员可在服务器列表查看。`
      clearDraft()
      await load()
      return true
    } catch (error) {
      if (!current(generation, account) || !canSave()) return false
      state.fields = error.fieldErrors || {}
      state.saveStatus = knownFailure(error.code) ? 'error' : 'unknown'
      state.saveMessage = knownFailure(error.code) ? error.message : '保存结果未确认，请刷新清单核对后再决定是否重试。'
      if (denied(error.code)) await auth.check()
      return false
    } finally {
      state.saving = false
    }
  }
  function dispose() {
    disposed = true; ++epoch; ++reads; stop(); clearDraft()
    state.servers = []; state.listStatus = 'idle'; state.saveMessage = ''; state.saveStatus = 'idle'
  }
  return { state, load, save, dispose }
}

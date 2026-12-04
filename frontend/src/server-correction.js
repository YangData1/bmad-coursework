import { reactive, watch } from 'vue'
import { request } from './api.js'
import { serverName } from './servers.js'

const denied = code => ['LOGIN_REQUIRED', 'SESSION_RESET', 'FORBIDDEN', 'HEAD_INVALID'].includes(code)
const definite = code => denied(code) || ['VALIDATION_ERROR', 'VERSION_CONFLICT', 'SERVER_NAME_EXISTS',
  'CSRF_INVALID', 'DATABASE_BUSY', 'SERVER_NOT_FOUND', 'BAD_REQUEST', 'UNSUPPORTED_MEDIA_TYPE', 'REQUEST_TOO_LARGE'].includes(code)
const unknown = '暂未确认提交结果，请先核对已保存结果，再决定是否重试。'
const valid = (row, id) => row && row.id === id && typeof row.name === 'string' &&
  typeof row.description === 'string' && Number.isSafeInteger(row.version) && row.version > 0 &&
  typeof row.enabled === 'boolean' && Number.isFinite(Date.parse(row.updated_at))

// 每次操作独立拥有busy和收尾；旧请求仍可在服务端完成，切换不承诺取消。
export function createServerCorrection(auth, send = request, { refreshList = async () => {}, onSaved = () => {}, latestServer = () => null } = {}) {
  const state = reactive({ targetId: null, saved: null, name: '', description: '', fields: {},
    status: 'idle', busy: false, verifying: false, feedback: 'idle', message: '', needsRefresh: true })
  let operation = 0, epoch = 0, disposed = false, verifying = 0
  let owner = auth.state.account?.account_id
  const uncertain = new Set()
  const allowed = () => !disposed && auth.state.status === 'authenticated' && auth.state.account &&
    auth.state.permissions?.management === true
  const same = (run, id, account) => run === operation && state.targetId === id && allowed() && auth.state.account.account_id === account
  function clear() {
    ++operation; state.busy = false; state.verifying = false; state.targetId = null; state.saved = null
    state.name = ''; state.description = ''; state.fields = {}; state.status = 'idle'
    state.feedback = 'idle'; state.message = ''; state.needsRefresh = true; uncertain.clear()
  }
  const stop = watch(() => [auth.state.status, auth.state.account?.account_id, auth.state.permissions?.management], () => {
    ++epoch
    const account = auth.state.account?.account_id
    if (['anonymous', 'error'].includes(auth.state.status) ||
      (account != null && owner != null && account !== owner) ||
      (auth.state.status === 'authenticated' && account != null && !auth.state.permissions?.management)) {
      clear()
    } else if (!verifying) {
      const interrupted = state.busy || uncertain.has(state.targetId)
      ++operation; state.busy = false; state.verifying = false
      // 相同身份切回时只核实权限，不替换已核实的原对象版本或普通草稿。
      // 正在途的请求仍失效并转为重新读取/原ID核对；核实中页面统一隐藏敏感区域。
      if (interrupted) {
        state.saved = null; state.status = 'idle'; state.needsRefresh = true; state.fields = {}
        state.feedback = uncertain.has(state.targetId) ? 'unknown' : 'idle'
        state.message = uncertain.has(state.targetId) ? unknown : '本次读取被身份核实打断，请重新读取原服务器。'
      }
    }
    if (account != null) owner = account
  }, { flush: 'sync' })

  async function verify(run, id, account) {
    ++verifying; state.verifying = true
    try { return await auth.check() && same(run, id, account) }
    finally { --verifying; if (run === operation) state.verifying = false }
  }
  async function load() {
    if (!allowed() || state.busy || state.targetId == null) return false
    const run = ++operation, id = state.targetId, account = auth.state.account.account_id
    state.busy = true; state.status = 'loading'; state.saved = null; state.fields = {}; state.needsRefresh = true
    try {
      if (!(await verify(run, id, account))) {
        if (same(run, id, account)) { state.status = 'error'; state.message = '身份核实被打断，请重新读取原服务器。' }
        return false
      }
      const generation = epoch
      await refreshList()
      if (!same(run, id, account) || generation !== epoch) return false
      try {
        const result = await send(`/api/management/servers/${id}`)
        if (!same(run, id, account) || generation !== epoch) return false
        if (!valid(result.server, id)) throw new Error('原服务器响应无效')
        if ((latestServer(id)?.version || 0) > result.server.version) throw new Error('旧服务器版本响应已忽略')
        const wasUnknown = uncertain.has(id)
        uncertain.delete(id)
        state.saved = result.server; state.name = result.server.name; state.description = result.server.description
        state.status = 'ready'; state.needsRefresh = false; state.feedback = wasUnknown ? 'checked' : 'idle'
        state.message = wasUnknown ? '已按原ID核对当前已保存资料；这不能确定此前未知请求的历史结果。请按当前资料手动修改。' : ''
        return true
      } catch (error) {
        if (!same(run, id, account) || generation !== epoch) return false
        state.status = 'error'; state.feedback = uncertain.has(id) ? 'unknown' : 'error'
        state.message = '未能读取原服务器，尚不能判断保存结果或对象是否存在，请重试读取。'
        if (denied(error.code)) await verify(run, id, account)
        return false
      }
    } finally { if (run === operation) { state.busy = false; state.verifying = false } }
  }
  async function select(id) {
    if (!allowed() || !Number.isSafeInteger(id) || id < 1) return false
    ++operation; state.busy = false; state.verifying = false; state.targetId = id; state.saved = null
    state.name = ''; state.description = ''; state.fields = {}; state.message = ''; state.feedback = 'idle'
    state.status = 'idle'; state.needsRefresh = true
    return load()
  }
  async function save() {
    if (!allowed() || state.busy || state.needsRefresh || !state.saved || state.status !== 'ready') return false
    const run = ++operation, id = state.targetId, account = auth.state.account.account_id, base = state.saved
    const name = serverName(state.name), description = state.description
    state.busy = true; state.fields = {}; state.message = ''; state.feedback = 'idle'
    try {
      if (!(await verify(run, id, account))) {
        if (same(run, id, account)) { state.needsRefresh = true; state.message = '身份核实被打断，请重新读取原服务器后手动修改。' }
        return false
      }
      if (!name) { state.fields = { 'correction-name': '请填写原平台完整名称，不能全为空白。' }; return false }
      const generation = epoch
      await refreshList()
      if (!same(run, id, account) || generation !== epoch) return false
      state.feedback = 'saving'; uncertain.add(id)
      try {
        const result = await send(`/api/management/servers/${id}`, {
          method: 'PATCH', body: { name, description, expected_version: base.version },
        })
        if (!same(run, id, account) || generation !== epoch) return false
        if (!valid(result.server, id) || result.server.version !== base.version + 1 || result.server.name !== name ||
          result.server.description !== description || result.server.enabled !== base.enabled) throw new Error('修正响应无效')
        if ((latestServer(id)?.version || 0) > result.server.version) throw new Error('旧服务器版本响应已忽略')
        uncertain.delete(id); state.saved = result.server; state.name = result.server.name; state.description = result.server.description
        state.feedback = 'saved'; state.message = '已保存原服务器资料，原ID、清单状态和全部登记保持。成员重新读取后可看到修正值。'
        onSaved(result.server)
        return true
      } catch (error) {
        if (!same(run, id, account) || generation !== epoch) return false
        if (definite(error.code)) uncertain.delete(id)
        state.fields = Object.fromEntries(Object.entries(error.fieldErrors || {}).map(([key, value]) => [`correction-${key}`, value]))
        state.feedback = definite(error.code) ? 'error' : 'unknown'
        state.message = definite(error.code) ? error.message : unknown
        state.needsRefresh = !definite(error.code) || ['VERSION_CONFLICT', 'SERVER_NOT_FOUND'].includes(error.code)
        if (denied(error.code)) await verify(run, id, account)
        return false
      }
    } finally { if (run === operation) { state.busy = false; state.verifying = false } }
  }
  function observeServer(row) {
    if (!allowed() || row.id !== state.targetId || row.version <= (state.saved?.version ?? latestServer(row.id)?.version ?? 0)) return
    ++operation; state.busy = false; state.verifying = false; state.saved = row
    state.status = 'ready'; state.needsRefresh = true; state.fields = {}
    state.feedback = uncertain.has(row.id) ? 'unknown' : 'checked'
    state.message = '已核实到其他操作的新管理版本，请重新读取后手动修改；旧请求不自动重放。'
  }
  function dispose() { disposed = true; stop(); clear() }
  function captureOperation() {
    const run = operation, id = state.targetId, account = owner
    return () => same(run, id, account)
  }
  return { state, select, load, save, dispose, captureOperation, observeServer }
}

import { reactive } from 'vue'
import { advanceIdentity, request } from './api.js'
import { emailError, loginNameError, passwordError } from './registration.js'

export function validateLogin(identifier, password) {
  // 与注册共用预校验，域分隔符IDNA修复也同步用于登录。
  return Object.fromEntries(Object.entries({ identifier: identifier.includes('@') ? emailError(identifier) : loginNameError(identifier),
    password: passwordError(password) }).filter(([, value]) => value))
}

const unauthenticated = code => ['LOGIN_REQUIRED', 'SESSION_RESET'].includes(code)
const knownRejection = code => ['VALIDATION_ERROR', 'INVALID_CREDENTIALS', 'LOGIN_CHANGED', 'CSRF_INVALID'].includes(code)

export function createAuth(send = request, invalidate = advanceIdentity) {
  const state = reactive({ status: 'idle', account: null, permissions: null, error: '',
    notice: '', fields: {}, busy: false, uncertain: false, identityNotice: '', noticeSnapshot: '' })
  let operation = 0
  let acknowledging = null
  let acknowledgedFrom = -1, acknowledgedAt = -1
  let pendingVerification = false
  function clear() { state.account = null; state.permissions = null }
  async function readContext() {
    pendingVerification = false
    const id = ++operation
    const hadIdentity = state.account !== null
    state.error = ''
    clear()
    state.status = 'checking'
    try {
      const result = await send('/api/auth/context')
      if (id !== operation) return false
      state.account = result.account
      state.permissions = result.permissions
      state.identityNotice = result.identity_notice || ''
      state.noticeSnapshot = result.identity_notice_snapshot || ''
      state.status = 'authenticated'
      state.uncertain = false
      return true
    } catch (error) {
      if (id !== operation) return false
      clear()
      if (unauthenticated(error.code)) {
        if (hadIdentity || error.code === 'SESSION_RESET') invalidate()
        state.status = 'anonymous'
        state.uncertain = false
        if (error.code === 'SESSION_RESET') state.notice = error.message
        state.identityNotice = error.code === 'SESSION_RESET' ? 'session_reset' : ''
      } else {
        state.status = 'error'
        state.error = '未能核实当前身份，请重试。'
      }
      return false
    }
  }
  async function check() {
    // 生命周期核实不能与提交自己的context争夺operation；提交结束负责补读。
    if (state.busy) { pendingVerification = true; return false }
    return readContext()
  }
  async function submit(kind, body) {
    if (state.busy) return false
    state.busy = true
    let rejected = false, resultUnknown = false
    state.error = ''; state.fields = {}; state.notice = ''; state.uncertain = false
    invalidate(); ++operation; clear(); state.identityNotice = ''; state.status = 'checking'
    try {
      await send(`/api/auth/${kind}`, { method: 'POST', body })
      invalidate()
      if (kind === 'logout') {
        state.status = 'anonymous'
        state.notice = '当前浏览器已退出登录。'
      } else await readContext()
    } catch (error) {
      if (kind === 'login' && knownRejection(error.code)) {
        rejected = true
        state.status = 'anonymous'; state.fields = error.fieldErrors || {}; state.error = error.message
      } else {
        resultUnknown = true
        state.uncertain = true
        await readContext()
      }
    } finally {
      try {
        // 挂起废弃旧context后，只补一次新的GET，不重放任何修改请求。
        if (pendingVerification || state.status === 'checking') await readContext()
        if (pendingVerification || state.status === 'checking') {
          // 新核实再次被打断时给出可操作终态，避免无限重试或禁用表单。
          ++operation; invalidate(); clear()
          state.status = 'error'; state.uncertain = true
          state.error = '身份核实被再次打断，请核对当前登录状态。'
        }
      } finally { pendingVerification = false; state.busy = false }
    }
    if (resultUnknown) {
      if (state.status === 'error') {
        state.uncertain = true
        state.error = '暂未确认登录或退出结果，请先核对当前登录状态。'
      } else if (state.status === 'authenticated') {
        state.notice = kind === 'login' ? '已核对当前登录身份。' : '已核对：当前仍处于登录状态，可重试退出。'
      } else {
        state.notice = kind === 'logout' ? '已核对：当前未登录。' : '已核对：当前未登录，请重新输入密码登录。'
      }
    } else if (!rejected) {
      if (kind === 'login' && state.status === 'anonymous' && !state.notice) {
        state.notice = '已核对：当前未登录，请重新输入密码登录。'
      } else if (kind === 'logout' && state.status === 'authenticated') {
        state.notice = '已核对：当前仍处于登录状态，可重试退出。'
      }
    }
    return !rejected && state.status === (kind === 'login' ? 'authenticated' : 'anonymous')
  }
  function suspend() {
    if (state.busy) pendingVerification = true
    ++operation; invalidate(); clear(); state.status = 'checking'
  }
  async function acknowledge() {
    if (state.busy || acknowledging?.operation === operation) return false
    const action = operation
    if (state.status === 'checking' || state.status === 'error') {
      state.error = '未能核实当前身份，请先核对后再确认提醒。'
      return false
    }
    if (state.identityNotice === 'session_reset' && state.status !== 'authenticated') {
      // 关闭此旧事件前清理当前浏览器的失效Cookie，公共找回切回不应再次受它打断。
      // 复用退出的CSRF、在途响应隔离及结果核对；不改变账号版本或其他浏览器。
      const cleared = await submit('logout', {})
      if (!cleared || state.identityNotice === 'session_reset') {
        if (state.status !== 'authenticated') state.identityNotice = 'session_reset'
        state.error = '未能确认当前浏览器的旧登录已清理，请核对后重试。'
        return false
      }
    }
    if (state.status === 'authenticated') {
      const run = operation, snapshot = state.noticeSnapshot, notice = state.identityNotice
      if (!snapshot || !notice) return false
      // 只阻止本次已核实身份下的重复确认；新核实不等待旧网络Promise结束。
      const acknowledgement = { operation: run }
      acknowledging = acknowledgement
      try {
        await send('/api/auth/notices/ack', { method: 'POST', body: { notice_snapshot: snapshot } })
        if (run !== operation) return false
        // ack返回可能早于另一角色周期；只以新的context决定当前身份/提醒。
        const checking = readContext()
        acknowledgement.operation = operation
        if (!(await checking)) return false
        if (state.identityNotice) return false
        acknowledgedFrom = run; acknowledgedAt = operation
        return true
      }
      catch (error) {
        if (run !== operation) return false
        if (unauthenticated(error.code)) {
          await readContext()
          // 已明确观察到撤销，但本人Cookie又失效时保留原账号入口。
          if (state.status === 'anonymous' && error.code === 'LOGIN_REQUIRED' && notice === 'membership_revoked') state.identityNotice = notice
        }
        state.error = '未能确认身份提醒，请核对当前登录状态后重试。'
        return false
      }
      finally { if (acknowledging === acknowledgement) acknowledging = null }
    }
    state.identityNotice = ''
    acknowledgedFrom = action; acknowledgedAt = operation
    return true
  }
  function captureNoticeAction() {
    const run = operation
    return () => acknowledgedFrom === run && acknowledgedAt === operation && ['authenticated', 'anonymous'].includes(state.status) && !state.identityNotice
  }
  return { state, check, suspend, acknowledge, captureNoticeAction, login: body => submit('login', body), logout: () => submit('logout', {}) }
}

export const auth = createAuth()

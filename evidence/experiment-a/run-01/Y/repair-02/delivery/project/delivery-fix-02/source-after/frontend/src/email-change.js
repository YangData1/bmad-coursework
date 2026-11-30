import { reactive, watch } from 'vue'
import { request } from './api.js'
import { emailError } from './registration.js'

export const emailChangePath = '/api/me/email-change/'
const rejected = new Set(['VALIDATION_ERROR', 'FLOW_INVALID', 'CODE_UNAVAILABLE', 'CODE_INCORRECT',
  'EMAIL_REGISTERED', 'EMAIL_UNCHANGED', 'EMAIL_VERSION_CONFLICT', 'RESEND_TOO_EARLY', 'MAIL_NOT_CONFIGURED',
  'DATABASE_BUSY', 'CSRF_INVALID'])
const authErrors = new Set(['LOGIN_REQUIRED', 'SESSION_RESET', 'FORBIDDEN'])
export const mailMessage = state => ({
  accepted: '验证码已提交发送，请查收。输入正确验证码后才更换邮箱；当前邮箱继续生效。',
  failed: '邮件发送明确失败，本次码不可用；旧码不恢复，请在60秒限制结束后重新获取。当前邮箱未更换。',
  unknown: '发送结果未确认，请先查收；如收到本次码，仍可在有效期内验证。当前邮箱未更换，请勿立即重复发送。',
})[state]

export function createEmailChange(auth, send = request, clock = () => performance.now()) {
  const state = reactive({ email: '', code: '', flow: null, current: null, owner: null,
    busy: false, uncertain: false, fields: {}, error: '', notice: '', deadline: 0, tick: clock() })
  let active = true, sequence = 0, deadlineEmail = ''
  const allowed = owner => active && auth.state.status === 'authenticated' &&
    auth.state.permissions?.own_account === true && auth.state.account?.account_id === owner
  function clearFlow() { state.flow = null; state.code = ''; state.fields = {} }
  function conceal() {
    ++sequence; state.current = null; state.code = ''
    if (auth.state.status === 'anonymous' || (auth.state.status === 'authenticated' && auth.state.account && auth.state.account.account_id !== state.owner)) {
      clearFlow(); state.email = ''; state.owner = null; state.uncertain = false; state.notice = ''; state.error = ''
    }
    if (auth.state.status === 'authenticated' && auth.state.account && auth.state.permissions?.own_account) {
      state.current = { ...auth.state.account }; state.owner = auth.state.account.account_id
      if (state.flow && state.current.email_version !== state.flow.email_version) {
        clearFlow(); state.uncertain = false; state.deadline = 0
        state.notice = '当前邮箱版本已变化，已清除旧验证流程。请核对当前生效邮箱后再办理。'
      }
    }
  }
  const stop = watch(() => [auth.state.status, auth.state.account?.account_id, auth.state.account?.email,
    auth.state.account?.email_version, auth.state.permissions?.own_account], conceal, { flush: 'sync', immediate: true })
  const tick = () => { state.tick = clock() }
  const remaining = () => !state.flow && state.email !== deadlineEmail ? 0 : Math.max(0, Math.ceil((state.deadline - state.tick) / 1000))
  function setDeadline(data) {
    deadlineEmail = data.email || state.email
    state.deadline = clock() + Math.max(0, Date.parse(data.resend_at) - Date.parse(data.server_now)); tick()
  }
  async function verifyOwner(owner) {
    if (!await auth.check() || !allowed(owner)) return false
    return true
  }
  async function begin() {
    if (state.busy || state.uncertain || !allowed(state.owner) || remaining() > 0) return false
    const error = emailError(state.email)
    state.fields = error ? { email: error } : {}
    if (error) return false
    const owner = state.owner, target = state.email
    let requestSequence = null
    state.busy = true; state.error = ''; state.notice = ''
    try {
      if (!await verifyOwner(owner)) return false
      const id = sequence
      requestSequence = id
      const flow = await send(emailChangePath + 'start', { method: 'POST', body: { email: target } })
      if (id !== sequence || !allowed(owner)) return false
      if (flow.account_id !== owner) throw new Error('响应账号不匹配')
      state.flow = flow; state.email = flow.email; state.code = ''; setDeadline(flow)
      state.notice = mailMessage(flow.send_state)
      return true
    } catch (error) {
      if (!allowed(owner) || (requestSequence !== null && requestSequence !== sequence)) return false
      if (authErrors.has(error.code)) { await auth.check(); return false }
      state.fields = error.fieldErrors || {}; state.error = error.message
      if (error.code === 'RESEND_TOO_EARLY' && error.data) setDeadline(error.data)
      if (!rejected.has(error.code)) {
        clearFlow(); state.error = ''; deadlineEmail = target; state.deadline = clock() + 60000; tick()
        state.notice = '发送结果未确认，本页未取得本次流程能力。请先查收并等待原60秒限制后手动重新获取，不要立即重复发送；当前邮箱未更换。'
      }
      return false
    } finally { state.busy = false }
  }
  async function reconcile(owner, flow) {
    if (!await verifyOwner(owner)) {
      if (active && state.owner === owner) { state.uncertain = true; state.error = '暂未确认更换结果，请先核对当前邮箱。' }
      return false
    }
    const current = auth.state.account
    state.uncertain = false; state.error = ''; state.code = ''
    if (current.email_version === flow.email_version + 1 && current.email === flow.email) {
      clearFlow(); state.email = ''; state.deadline = 0
      state.notice = '已核对：当前邮箱已更换为本次新地址。原账号、资格和角色保持；新邮箱或原系统登录名均使用原密码登录。'
      return true
    }
    if (current.email_version !== flow.email_version) {
      clearFlow(); state.deadline = 0
      state.notice = '已核对当前邮箱：地址版本已变化，请以下方当前账号为准，原流程不能继续。不会自动重放更换。'
    } else {
      state.notice = '截至本次读取，邮箱尚未更换。如原请求仍在处理，请稍后再核对；核实后可手动重新填写验证码。不会自动重放。'
    }
    return false
  }
  async function complete() {
    if (state.busy || state.uncertain || !state.flow || state.flow.send_state === 'failed' || !allowed(state.owner)) return false
    state.fields = /^[0-9]{6}$/.test(state.code) ? {} : { code: '请输入六位ASCII数字验证码，保留开头的0。' }
    if (state.fields.code) return false
    const owner = state.owner, flow = { ...state.flow }, code = state.code
    let requestSequence = null
    state.busy = true; state.error = ''; state.notice = ''
    try {
      if (!await verifyOwner(owner)) return false
      if (auth.state.account.email_version !== flow.email_version) return await reconcile(owner, flow)
      const id = sequence
      requestSequence = id
      const body = Object.fromEntries(['flow_id', 'flow_token', 'generation', 'submission_version', 'email'].map(key => [key, flow[key]]))
      state.uncertain = true
      await send(emailChangePath + 'complete', { method: 'POST', body: { ...body, code } })
      if (id !== sequence || !allowed(owner)) return false
      state.uncertain = true
      return await reconcile(owner, flow)
    } catch (error) {
      if (!allowed(owner) || (requestSequence !== null && requestSequence !== sequence)) return false
      if (authErrors.has(error.code)) { await auth.check(); return false }
      state.fields = error.fieldErrors || {}; state.error = error.message
      if (!rejected.has(error.code)) {
        state.uncertain = true; state.error = '暂未确认提交结果，请先核对当前邮箱，再决定是否重新办理。'
        return await reconcile(owner, flow)
      }
      if (error.code === 'EMAIL_VERSION_CONFLICT') return await reconcile(owner, flow)
      state.uncertain = false
      return false
    } finally { state.code = ''; state.busy = false }
  }
  async function checkResult() {
    if (state.busy || !active || !state.owner) return false
    const owner = state.owner, flow = state.flow && { ...state.flow }
    state.busy = true
    try {
      if (flow) return await reconcile(owner, flow)
      return await verifyOwner(owner)
    } finally { state.busy = false }
  }
  function edit() {
    if (state.busy || state.uncertain) return
    clearFlow(); state.notice = '请填写要验证的新地址。原地址仍有效，重新获取仍受原60秒限制。'; state.error = ''
  }
  function dispose() { active = false; ++sequence; stop(); clearFlow(); state.current = null; state.email = ''; state.owner = null }
  return { state, begin, complete, checkResult, edit, remaining, tick, dispose }
}

import { reactive, ref } from 'vue'
import { request } from './api.js'
import { emailError, passwordError } from './registration.js'

export const passwordResetNotice = ref('')
export const passwordResetPath = '/api/auth/password-reset/'
const rejected = new Set(['VALIDATION_ERROR', 'RESET_EMAIL_UNKNOWN', 'RESEND_TOO_EARLY', 'MAIL_NOT_CONFIGURED',
  'FLOW_INVALID', 'CODE_UNAVAILABLE', 'CODE_INCORRECT', 'RESET_UNAVAILABLE', 'PASSWORD_UNCHANGED', 'CSRF_INVALID', 'DATABASE_BUSY'])

export function createPasswordReset(send = request, clock = () => performance.now()) {
  const state = reactive({ email: '', code: '', password: '', phase: 'email', flow: null, grant: null,
    busy: false, fields: {}, error: '', notice: '', uncertainty: '', tick: clock(), resendAt: 0, expiresAt: 0 })
  let active = true, sequence = 0, deadlineEmail = ''
  const tick = () => { state.tick = clock() }
  const remaining = () => Math.max(0, Math.ceil((state.expiresAt - state.tick) / 1000))
  const cooldown = () => state.phase === 'email' && state.email !== deadlineEmail ? 0 : Math.max(0, Math.ceil((state.resendAt - state.tick) / 1000))
  function clearSecrets() { state.code = ''; state.password = ''; state.grant = null; state.flow = null }
  function timing(data) {
    const now = clock(), server = Date.parse(data.server_now)
    if (data.expires_at) state.expiresAt = now + Math.max(0, Date.parse(data.expires_at) - server)
    if (data.resend_at) state.resendAt = now + Math.max(0, Date.parse(data.resend_at) - server)
    tick()
  }
  function restart() {
    if (state.busy) return
    ++sequence; clearSecrets(); state.fields = {}; state.error = ''; state.uncertainty = ''; state.phase = 'email'
    state.notice = '请重新办理邮箱验证，仍受原60秒限制；已消费验证码不能重复取得重置凭据。'
  }
  function unknown(kind) {
    clearSecrets(); state.fields = {}; state.error = ''; state.uncertainty = kind
    if (kind === 'start') {
      deadlineEmail = state.email; state.resendAt = clock() + 60000; tick(); state.phase = 'email'
      state.notice = '发送结果未确认，本页未取得流程能力。请先查收并等待原60秒限制后手动重新办理，不要立即重复发送。'
    } else {
      state.phase = 'uncertain'
      state.notice = kind === 'verify'
        ? '验证结果未确认，本页未取得重置凭据；验证码可能已消费，不能重复提交取得第二份能力。请按原流程重新办理。'
        : '密码重置结果未确认。请先前往登录页，用本人当前可用凭据核对；不会自动重放改密。无法核实时请按原流程重新办理。'
    }
  }
  async function perform(kind, body) {
    const id = ++sequence
    state.busy = true; state.error = ''; state.notice = ''; state.fields = {}; state.uncertainty = ''
    try {
      const result = await send(passwordResetPath + kind, { method: 'POST', body })
      if (!active || id !== sequence) return false
      if (kind === 'start') {
        clearSecrets(); state.flow = result; state.email = result.email; deadlineEmail = result.email
        state.phase = 'code'; timing(result)
        state.notice = ({ accepted: '验证码已提交发送，请查收。验证后还需设置新密码；接受不代表保证投递。',
          failed: '邮件发送明确失败，本次码不可用；旧码不恢复，请按60秒规则重新获取。',
          unknown: '发送结果未确认，请先查收；如收到本次正确码，仍可在有效期内验证。请勿立即重复发送。' })[result.send_state]
      } else if (kind === 'verify') {
        state.grant = result; state.phase = 'password'; timing(result)
        state.notice = '邮箱验证已完成，密码尚未重置。请在原截止前设置不同于当前密码的新密码。'
      } else {
        clearSecrets(); state.phase = 'success'
        state.notice = '密码已重置，全部旧登录已失效，请使用新密码重新登录。'
      }
      return true
    } catch (error) {
      if (!active || id !== sequence) return false
      if (!rejected.has(error.code)) unknown(kind)
      else {
        state.fields = error.fieldErrors || {}; state.error = error.message
        if (error.code === 'RESEND_TOO_EARLY' && error.data) { deadlineEmail = state.email; timing(error.data) }
        if (error.code === 'RESET_UNAVAILABLE' || error.code === 'FLOW_INVALID') {
          clearSecrets(); state.phase = 'uncertain'; state.uncertainty = 'unavailable'
        }
      }
      return false
    } finally {
      // 密码和验证码不留作自动重试；仅正常可纠正的新密码错误保留限时grant。
      state.code = ''; state.password = ''; state.busy = false
    }
  }
  async function begin() {
    if (state.busy || cooldown() > 0 || state.phase === 'uncertain') return false
    const error = emailError(state.email)
    state.fields = error ? { email: error } : {}
    if (error) return false
    return perform('start', { email: state.email })
  }
  async function verify() {
    if (state.busy || !state.flow || state.phase !== 'code' || remaining() <= 0 || state.flow.send_state === 'failed') return false
    if (!/^[0-9]{6}$/.test(state.code)) { state.fields = { code: '请输入六位ASCII数字验证码，保留开头的0。' }; return false }
    const body = Object.fromEntries(['flow_id', 'flow_token', 'generation', 'submission_version', 'email'].map(k => [k, state.flow[k]]))
    return perform('verify', { ...body, code: state.code })
  }
  async function complete() {
    if (state.busy || !state.grant || state.phase !== 'password' || remaining() <= 0) return false
    const error = passwordError(state.password)
    state.fields = error ? { password: error } : {}
    if (error) { state.password = ''; return false }
    return perform('complete', { reset_grant: state.grant.reset_grant, password: state.password })
  }
  function dispose() { active = false; ++sequence; clearSecrets(); state.email = '' }
  return { state, begin, verify, complete, restart, remaining, cooldown, tick, dispose }
}

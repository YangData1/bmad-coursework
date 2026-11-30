import { reactive } from 'vue'
import { request } from './api.js'

export function validateApplication(draft) {
  return Object.fromEntries(Object.entries({
    platform_account: typeof draft.platform_account === 'string' && draft.platform_account.trim() ? '' : '请填写平台账号，不能全为空白。',
    research_group: typeof draft.research_group === 'string' && draft.research_group.trim() ? '' : '请填写课题组，不能全为空白。',
  }).filter(([, value]) => value))
}

const known = new Set(['VALIDATION_ERROR', 'CSRF_INVALID', 'MEMBERSHIP_ACTIVE', 'APPLICATION_PENDING',
  'APPLICATION_VERSION_CONFLICT', 'APPLICATION_STATE_CONFLICT', 'PLATFORM_ACCOUNT_LINKED', 'DATABASE_BUSY'])

export function createMembership(auth, send = request) {
  const state = reactive({ status: 'idle', result: null, owner: null, busy: false, error: '', notice: '', fields: {},
    uncertain: false, dirty: false, draft: { platform_account: '', research_group: '' } })
  let sequence = 0
  function resetDraft() {
    state.draft.platform_account = ''; state.draft.research_group = ''; state.dirty = false
  }
  function conceal() {
    ++sequence; state.result = null; state.status = 'idle'
    if (auth.state.status === 'anonymous') {
      state.owner = null; resetDraft(); state.error = ''; state.fields = {}; state.notice = ''; state.uncertain = false
    }
  }
  function current(owner) { return auth.state.status === 'authenticated' && auth.state.account?.account_id === owner }
  function adopt(result) {
    state.result = result; state.status = 'ready'
    if (!state.dirty || result.application?.status === 'pending') {
      state.draft.platform_account = result.application?.platform_account || ''
      state.draft.research_group = result.application?.research_group || ''
      state.dirty = false
    }
  }
  async function load({ keepFeedback = false } = {}) {
    if (state.busy || auth.state.status !== 'authenticated' || !auth.state.account) return false
    const owner = auth.state.account.account_id
    if (owner !== state.owner) {
      resetDraft(); state.error = ''; state.fields = {}; state.notice = ''; state.uncertain = false
      state.owner = owner
    }
    const id = ++sequence
    // 新一轮读取使上次操作提示失效；提交成功及未知结果核对各自生成本轮提示。
    state.notice = ''
    state.result = null; state.status = 'loading'
    try {
      const result = await send('/api/me/membership-application')
      if (id !== sequence || !current(owner)) return false
      if (result.account.account_id !== owner) throw new Error('本人身份不一致')
      adopt(result)
      if (!keepFeedback) { state.error = ''; state.fields = {} }
      if (state.uncertain) {
        state.error = ''; state.notice = '已核对当前保存内容，请查看本人的最新申请和状态后决定下一步。'
      }
      state.uncertain = false
      return true
    } catch (error) {
      if (id !== sequence || !current(owner)) return false
      state.result = null; state.status = 'error'
      state.error = '未能读取本人当前申请，请重试；尚不能判断申请状态。'
      if (['LOGIN_REQUIRED', 'SESSION_RESET'].includes(error.code)) await auth.check()
      return false
    }
  }
  async function retry() {
    if (state.busy) return false
    if (!(await auth.check())) return false
    return load()
  }
  async function submit() {
    if (state.busy || state.uncertain || !state.result) return false
    state.fields = validateApplication(state.draft)
    if (Object.keys(state.fields).length) return false
    const owner = state.owner
    const body = { ...state.draft, expected_version: state.result.application?.version ?? null }
    state.busy = true; state.error = ''; state.notice = ''
    let saved = false
    try {
      // 每次提交先复用当前身份核实；只携带本次普通输入，不自动重放。
      if (!(await auth.check()) || !current(owner)) return false
      if (auth.state.account.membership_status === 'active') {
        state.error = '当前成员资格有效；资料变更请联系管理员核对。'
        return false
      }
      const id = ++sequence
      const result = await send('/api/me/membership-application', { method: 'POST', body })
      if (id !== sequence || !current(owner)) {
        state.uncertain = true
        state.error = '暂未确认提交结果，请先核对本人当前申请；不会自动重提。'
        return false
      }
      adopt(result); state.fields = {}; state.uncertain = false
      state.notice = '本人申请已保存，待管理员人工核对；尚未授予成员资格。'
      saved = true
    } catch (error) {
      if (current(owner)) {
        state.fields = error.fieldErrors || {}
        if (known.has(error.code)) {
          state.error = error.message
        } else if (['LOGIN_REQUIRED', 'SESSION_RESET'].includes(error.code)) {
          await auth.check()
        } else {
          state.uncertain = true; state.result = null
          state.error = '暂未确认提交结果，请先核对本人当前申请；不会自动重提。'
        }
      }
    } finally {
      state.busy = false
      // 核实时曾隐藏旧内容；确定拒绝后只GET读取，不以旧状态恢复表单。
      if (auth.state.status === 'authenticated' && auth.state.account?.account_id !== owner) await load()
      else if (!state.result && !state.uncertain && current(owner)) await load({ keepFeedback: true })
    }
    return saved
  }
  return { state, conceal, load, retry, submit }
}

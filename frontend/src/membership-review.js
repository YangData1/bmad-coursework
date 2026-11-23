import { reactive } from 'vue'
import { request } from './api.js'

export const reviewPath = '/api/management/members/applications'
const known = new Set(['VALIDATION_ERROR', 'CSRF_INVALID', 'APPLICATION_NOT_FOUND', 'APPLICATION_VERSION_CONFLICT',
  'APPLICATION_STATE_CONFLICT', 'PLATFORM_ACCOUNT_LINKED', 'REVIEW_CONFLICT', 'DATABASE_BUSY'])

export function validateReview(draft) {
  const fields = {}
  if (!['approved', 'rejected'].includes(draft.decision)) fields.decision = '请选择通过或未通过。'
  if (draft.decision === 'rejected' && !draft.reason.trim()) fields.reason = '未通过时请填写原因，不能全为空白。'
  return fields
}

export function createReview(auth, send = request) {
  const state = reactive({ owner: null, applications: [], listStatus: 'idle', target: null, selected: null,
    status: 'idle', busy: false, error: '', listError: '', notice: '', uncertain: false, fields: {},
    draft: { decision: '', reason: '' } })
  let listSequence = 0, targetSequence = 0, active = true, rejectedRequest = null, draftBinding = null
  const allowed = owner => Number.isInteger(owner) && owner > 0 && active && auth.state.status === 'authenticated' &&
    auth.state.permissions?.management && auth.state.account?.account_id === owner
  function clearDraft() { state.draft = { decision: '', reason: '' }; state.fields = {}; rejectedRequest = null; draftBinding = null }
  const bindingFor = target => ({ accountId: target.account.account_id, version: target.application.version,
    membershipStatus: target.account.membership_status })
  const matchesDraft = (binding, target) => binding && binding.accountId === target.account.account_id &&
    binding.version === target.application.version && target.application.status === 'pending' &&
    binding.membershipStatus === target.account.membership_status && target.account.membership_status !== 'active'
  function adoptTarget(target) {
    // 每个快照入口共用草稿归属检查，不能把旧人工决定悄悄绑定到新申请。
    if (draftBinding && !matchesDraft(draftBinding, target)) {
      clearDraft()
      state.notice = '申请版本或审核状态已变化；此前未保存的审核草稿已清除，请按最新内容重新核对。'
    }
    state.target = target; state.status = 'ready'
    draftBinding = target.application.status === 'pending' && target.account.membership_status !== 'active' ? bindingFor(target) : null
  }
  function conceal() {
    ++listSequence; ++targetSequence
    state.applications = []; state.target = null; state.listStatus = 'idle'; state.status = 'idle'
    state.error = ''; state.listError = ''; state.notice = ''
    // 暂停核实也清除敏感原因/表单；不从旧管理页恢复无权内容。
    clearDraft()
    if (auth.state.status === 'anonymous' || (auth.state.status === 'authenticated' && auth.state.account &&
      auth.state.permissions && (!auth.state.permissions.management || auth.state.account.account_id !== state.owner))) {
      state.owner = null; state.selected = null; state.uncertain = false
    }
  }
  async function list() {
    const owner = state.owner, id = ++listSequence
    if (!allowed(owner)) return false
    state.applications = []; state.listStatus = 'loading'; state.listError = ''
    try {
      const result = await send(reviewPath)
      if (id !== listSequence || !allowed(owner)) return false
      state.applications = result.applications; state.listStatus = 'ready'
      return true
    } catch (error) {
      if (id !== listSequence || !allowed(owner)) return false
      state.listStatus = 'error'; state.listError = '未能读取待审核申请，请重试；尚不能判断是否有待处理申请。'
      if (['LOGIN_REQUIRED', 'SESSION_RESET', 'FORBIDDEN'].includes(error.code)) await auth.check()
      return false
    }
  }
  async function select(accountId, { keepFeedback = false } = {}) {
    if (!allowed(state.owner) || state.busy) return false
    const changed = state.selected !== accountId
    if (changed) { clearDraft(); state.uncertain = false }
    state.selected = accountId
    const owner = state.owner, id = ++targetSequence
    state.target = null; state.status = 'loading'
    if (!keepFeedback) { state.error = ''; state.notice = ''; state.fields = {} }
    try {
      const result = await send(`${reviewPath}/${accountId}`)
      if (id !== targetSequence || !allowed(owner) || state.selected !== accountId) return false
      if (result.account.account_id !== accountId) throw new Error('目标不一致')
      adoptTarget(result)
      if (state.uncertain) {
        state.notice = '已读取目标当前申请、资格和已核对资料。暂未确认刚才请求的结果，请按当前内容核对后再决定。'
        state.error = ''; state.uncertain = false
      }
      return true
    } catch (error) {
      if (id !== targetSequence || !allowed(owner)) return false
      state.status = 'error'; state.target = null
      state.error = '未能读取所选账号的当前申请，请重试；不能据此判断处理结果。'
      if (['LOGIN_REQUIRED', 'SESSION_RESET', 'FORBIDDEN'].includes(error.code)) await auth.check()
      return false
    }
  }
  async function load() {
    if (state.busy || !allowed(auth.state.account?.account_id)) return false
    const owner = auth.state.account.account_id
    if (state.owner !== owner) { conceal(); state.selected = null; state.uncertain = false; state.owner = owner }
    const selected = state.selected
    const listed = await list()
    if (selected !== null && allowed(owner)) return select(selected)
    return listed
  }
  async function retry() {
    if (state.busy) return false
    // 仅本次确定拒绝的草稿可在主动核对后恢复；身份暂停仍照常清理页面。
    const recovery = rejectedRequest && { ...rejectedRequest, draft: { ...state.draft }, fields: { ...state.fields } }
    const owner = state.owner
    state.busy = true
    let verified
    try { verified = await auth.check() }
    finally { state.busy = false }
    if (!verified) return false
    if (owner === null && !recovery) return load()
    if (!allowed(owner)) return false
    const sequence = targetSequence
    const loaded = await load()
    if (!recovery || !allowed(owner) || state.selected !== recovery.accountId || targetSequence !== sequence + 1) return loaded
    if (!loaded) {
      // 目标尚未读回时不展示草稿；当前同身份仍有权，保留到下一次主动核对。
      state.draft = recovery.draft; state.fields = recovery.fields; rejectedRequest = recovery; draftBinding = recovery
      return false
    }
    const current = state.target
    if (matchesDraft(recovery, current)) {
      state.draft = recovery.draft; state.fields = recovery.fields
      draftBinding = bindingFor(current)
      state.notice = '已核对当前权限及同一待审核版本。下方审核草稿尚未保存，请核对后手动提交。'
    } else {
      clearDraft()
      adoptTarget(current)
      state.notice = '申请版本或审核状态已变化；此前未保存的审核草稿已清除，请按最新内容重新核对。'
    }
    return loaded
  }
  async function submit() {
    if (state.busy || state.uncertain || !state.target || !allowed(state.owner) || !matchesDraft(draftBinding, state.target)) return false
    state.fields = validateReview(state.draft)
    if (Object.keys(state.fields).length) return false
    const owner = state.owner, accountId = state.selected
    const binding = { ...draftBinding }
    const body = { ...state.draft, expected_version: state.target.application.version }
    state.busy = true; state.error = ''; state.notice = ''
    let saved = false
    try {
      if (!(await auth.check()) || !allowed(owner) || state.selected !== accountId) return false
      state.draft = { decision: body.decision, reason: body.reason }
      draftBinding = binding
      const id = ++targetSequence
      const result = await send(`${reviewPath}/${accountId}/review`, { method: 'POST', body })
      if (id !== targetSequence || !allowed(owner) || state.selected !== accountId) {
        if (allowed(owner) && state.selected === accountId) {
          state.uncertain = true
          state.error = '暂未确认审核结果，请先核对目标当前申请、资格和已核对资料；不会自动重放审核。'
        }
        return false
      }
      clearDraft(); adoptTarget(result); state.uncertain = false
      state.notice = result.application.status === 'approved' ? '审核已保存：通过，目标已取得普通成员资格。' : '审核已保存：未通过，原因仅供本人及有职责管理员查看。'
      saved = true
      await list()
    } catch (error) {
      if (allowed(owner) && state.selected === accountId) {
        if (known.has(error.code)) {
          state.error = error.message; state.fields = error.fieldErrors || {}
          state.target = null; state.status = 'error'
          rejectedRequest = binding
        } else if (['LOGIN_REQUIRED', 'SESSION_RESET', 'FORBIDDEN'].includes(error.code)) {
          conceal(); await auth.check()
        } else {
          state.uncertain = true; state.target = null; state.status = 'error'
          state.error = '暂未确认审核结果，请先核对目标当前申请、资格和已核对资料；不会自动重放审核。'
        }
      }
    } finally { state.busy = false }
    return saved
  }
  return { state, conceal, load, list, select, retry, submit, dispose: () => { active = false; conceal() } }
}

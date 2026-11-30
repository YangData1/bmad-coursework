import { reactive, watch } from 'vue'
import { request } from './api.js'
import { platformKey } from './platform-lookup.js'

export const profilesPath = '/api/management/members/profiles'
const authErrors = new Set(['LOGIN_REQUIRED', 'SESSION_RESET', 'FORBIDDEN', 'HEAD_INVALID'])
const definiteErrors = new Set(['VALIDATION_ERROR', 'CSRF_INVALID', 'PROFILE_NOT_FOUND', 'PROFILE_VERSION_CONFLICT',
  'PLATFORM_ACCOUNT_LINKED', 'PROFILE_CONFLICT', 'DATABASE_BUSY', 'BAD_REQUEST', 'REQUEST_TOO_LARGE', 'UNSUPPORTED_MEDIA_TYPE'])
const copy = value => JSON.parse(JSON.stringify(value))

export function createProfile(auth, send = request) {
  const state = reactive({ owner: null, selected: null, members: [], target: null, draft: { platform_account: '', research_group: '' },
    binding: null, fields: {}, listStatus: 'idle', listError: '', status: 'idle', busy: false,
    uncertain: false, needsRefresh: false, error: '', notice: '' })
  let active = true, listSequence = 0, targetSequence = 0
  const allowed = owner => active && Number.isInteger(owner) && auth.state.status === 'authenticated' &&
    auth.state.account?.account_id === owner && auth.state.permissions?.management === true
  function clearDraft() { state.draft = { platform_account: '', research_group: '' }; state.binding = null; state.fields = {} }
  function conceal() {
    ++listSequence; ++targetSequence
    state.members = []; state.target = null; clearDraft()
    state.listStatus = state.status = 'idle'; state.listError = state.error = state.notice = ''
    if (auth.state.status === 'anonymous' || (auth.state.status === 'authenticated' && auth.state.account &&
      (!auth.state.permissions?.management || auth.state.account?.account_id !== state.owner))) {
      state.owner = null; state.selected = null; state.uncertain = state.needsRefresh = false
    }
  }
  const stop = watch(() => [auth.state.status, auth.state.account?.account_id, auth.state.permissions?.management], conceal, { flush: 'sync' })
  function adopt(target) {
    if (target?.account_id !== state.selected || !Number.isInteger(target.verified_profile?.version) || target.verified_profile.version < 1) {
      throw new Error('资料响应与目标不一致')
    }
    state.target = target; state.status = 'ready'
    state.draft = { platform_account: target.verified_profile.platform_account, research_group: target.verified_profile.research_group }
    state.binding = { owner: state.owner, account: state.selected, version: target.verified_profile.version }
    state.fields = {}; state.needsRefresh = false
  }
  async function authFailure(error) { if (authErrors.has(error.code)) await auth.check() }
  async function load() {
    const owner = auth.state.account?.account_id
    if (state.busy || !allowed(owner)) return false
    if (state.owner !== owner) { conceal(); state.owner = owner; state.selected = null; state.uncertain = false }
    const id = ++listSequence
    state.members = []; state.listStatus = 'loading'; state.listError = ''
    try {
      const result = await send(profilesPath)
      if (id !== listSequence || !allowed(owner)) return false
      state.members = result.members; state.listStatus = 'ready'
      return true
    } catch (error) {
      if (id !== listSequence || !allowed(owner)) return false
      state.listStatus = 'error'; state.listError = '未能读取已核对资料列表，请重试；不能据此判断是否有资料。'
      await authFailure(error)
      return false
    }
  }
  async function readTarget(accountId, owner) {
    const id = ++targetSequence
    state.target = null; clearDraft(); state.status = 'loading'
    try {
      const result = await send(`${profilesPath}/${accountId}`)
      if (id !== targetSequence || !allowed(owner) || state.selected !== accountId) return false
      adopt(result)
      return true
    } catch (error) {
      if (id !== targetSequence || !allowed(owner) || state.selected !== accountId) return false
      state.status = 'error'; state.error = '未能读取目标已保存资料，请重试核对。'
      await authFailure(error)
      return false
    }
  }
  async function select(accountId) {
    if (state.busy || !allowed(state.owner)) return false
    const owner = state.owner
    state.selected = accountId; state.uncertain = false; state.error = state.notice = ''; state.needsRefresh = false
    // 核实先同步清敏感内容；阻止页面身份监听在本次核实后另发重复读取。
    state.busy = true
    let verified
    try { verified = await auth.check() } finally { state.busy = false }
    if (!verified || !allowed(owner) || state.selected !== accountId) return false
    // 身份核实清掉了旧列表，重新读取后再绑定所选原账号的当前资料版本。
    if (!(await load()) || !allowed(owner) || state.selected !== accountId) return false
    return readTarget(accountId, owner)
  }
  async function resume() {
    if (!(await load())) return false
    return state.selected === null || await readTarget(state.selected, state.owner)
  }
  async function refresh() {
    if (state.busy) return false
    const owner = state.owner, selected = state.selected, uncertain = state.uncertain
    state.busy = true
    let verified
    try { verified = await auth.check() } finally { state.busy = false }
    if (!verified || (owner !== null && !allowed(owner))) return false
    const loaded = await resume()
    if (loaded && (selected === null || state.target)) {
      state.uncertain = false; state.error = ''
      state.notice = uncertain ? '已读取当前保存结果，请核对下方资料；不会自动重放修改。' : '已核对最新资料；如需修改，请基于当前版本重新填写。'
    }
    return loaded
  }
  function cancel() {
    if (state.busy || state.uncertain || !allowed(state.owner) || !state.target) return false
    adopt(copy(state.target)); state.error = ''; state.notice = '已取消本次编辑，恢复已读取的保存值；未提交修改。'
    return true
  }
  async function submit() {
    const owner = state.owner, selected = state.selected, binding = state.binding
    if (state.busy || state.uncertain || state.needsRefresh || !allowed(owner) || !state.target ||
      binding?.owner !== owner || binding.account !== selected || binding.version !== state.target.verified_profile.version) return false
    state.fields = {}; state.error = state.notice = ''
    for (const [key, label] of [['platform_account', '平台账号'], ['research_group', '课题组']]) {
      if (!platformKey(state.draft[key])) state.fields[key] = `请填写${label}，不能全为空白。`
    }
    if (Object.keys(state.fields).length) { state.error = '请修改标出的字段。'; return false }
    const original = copy(state.target), body = { ...copy(state.draft), expected_version: binding.version }
    state.busy = true
    let submitted = false, id
    try {
      if (!(await auth.check()) || !allowed(owner) || state.selected !== selected) return false
      id = ++targetSequence
      const listId = ++listSequence
      state.listStatus = 'loading'
      const listing = await send(profilesPath)
      if (listId !== listSequence || id !== targetSequence || !allowed(owner) || state.selected !== selected) return false
      state.members = listing.members; state.listStatus = 'ready'
      submitted = true
      const saved = await send(`${profilesPath}/${selected}`, { method: 'POST', body })
      if (id !== targetSequence || !allowed(owner) || state.selected !== selected) {
        if (allowed(owner) && state.selected === selected) {
          state.uncertain = true; state.error = '暂未确认提交结果，请先核对已保存结果，再决定是否重试。'
        }
        return false
      }
      adopt(saved); state.uncertain = false
      state.members = state.members.map(row => row.account_id === selected ? saved : row)
      state.notice = '已核对关联已保存；平台账号查找将使用当前资料，系统身份及资格不变。'
      return true
    } catch (error) {
      if (!allowed(owner) || state.selected !== selected) return false
      if (id !== undefined && id !== targetSequence) {
        if (submitted) { state.uncertain = true; state.error = '暂未确认提交结果，请先核对已保存结果，再决定是否重试。' }
        return false
      }
      if (authErrors.has(error.code)) {
        state.target = null; clearDraft(); await authFailure(error)
      } else if (definiteErrors.has(error.code)) {
        if (!submitted) { state.listStatus = 'error'; state.listError = '未能重新读取资料列表，请重试核对。' }
        adopt(original); state.draft = { platform_account: body.platform_account, research_group: body.research_group }
        state.fields = error.fieldErrors || {}; state.error = error.message
        state.needsRefresh = ['PROFILE_VERSION_CONFLICT', 'PROFILE_NOT_FOUND'].includes(error.code)
      } else {
        state.target = null; clearDraft(); state.status = 'error'; state.uncertain = submitted
        state.error = submitted ? '暂未确认提交结果，请先核对已保存结果，再决定是否重试。' : '未能核实身份，请重试核对。'
      }
      return false
    } finally { state.busy = false }
  }
  return { state, load, select, resume, refresh, cancel, submit, conceal,
    dispose() { active = false; stop(); conceal() } }
}

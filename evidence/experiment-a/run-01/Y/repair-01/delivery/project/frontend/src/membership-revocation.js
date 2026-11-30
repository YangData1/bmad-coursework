import { reactive, watch } from 'vue'
import { request } from './api.js'

export const membersPath = '/api/management/members'
const authErrors = ['LOGIN_REQUIRED', 'SESSION_RESET', 'FORBIDDEN']
const rejected = new Set(['VALIDATION_ERROR', 'CSRF_INVALID', 'MEMBER_NOT_FOUND', 'MANAGEMENT_TARGET_PROTECTED',
  'MEMBERSHIP_STATE_CONFLICT', 'REVOCATION_CONFLICT', 'DATABASE_BUSY'])

export function createRevocation(auth, send = request) {
  const state = reactive({ owner: null, members: [], selected: null, target: null, confirmation: null,
    listStatus: 'idle', status: 'idle', busy: false, error: '', listError: '', notice: '', uncertain: false })
  let sequence = 0, active = true
  const allowed = owner => active && Number.isInteger(owner) && auth.state.status === 'authenticated' &&
    auth.state.account?.account_id === owner && auth.state.permissions?.management === true
  const revocable = target => target?.membership_status === 'active' && target?.role === 'member'
  function conceal() {
    ++sequence; state.members = []; state.target = null; state.confirmation = null
    state.listStatus = 'idle'; state.status = 'idle'; state.error = ''; state.listError = ''; state.notice = ''
    if (auth.state.status === 'anonymous' || (auth.state.status === 'authenticated' && auth.state.account &&
      (!auth.state.permissions?.management || auth.state.account.account_id !== state.owner))) {
      state.owner = null; state.selected = null; state.uncertain = false
    }
  }
  const stop = watch(() => [auth.state.status, auth.state.account?.account_id, auth.state.permissions?.management],
    conceal, { flush: 'sync' })
  async function failure(error, message) {
    state.target = null; state.confirmation = null; state.status = 'error'; state.error = message
    if (authErrors.includes(error.code)) await auth.check()
  }
  async function readTarget(owner, accountId) {
    const id = ++sequence
    state.target = null; state.status = 'loading'; state.confirmation = null
    let target
    try { target = await send(`${membersPath}/${accountId}`) }
    catch (error) {
      if (id !== sequence || !allowed(owner) || state.selected !== accountId) return false
      throw error
    }
    if (id !== sequence || !allowed(owner) || state.selected !== accountId) return false
    if (target.account_id !== accountId) throw new Error('所选账号不一致')
    state.target = target; state.status = 'ready'
    return true
  }
  async function load() {
    const owner = auth.state.account?.account_id
    if (state.busy || !allowed(owner)) return false
    if (state.owner !== owner) { conceal(); state.selected = null; state.uncertain = false; state.owner = owner }
    const selected = state.selected, id = ++sequence
    state.members = []; state.listStatus = 'loading'; state.listError = ''
    let result
    try { result = await send(membersPath) }
    catch (error) {
      if (!allowed(owner) || id !== sequence) return false
      state.listStatus = 'error'; state.listError = '未能读取当前成员，请重试；不能据此判断是否有成员。'
      await failure(error, '未能核对目标当前资格，请重试。')
      return false
    }
    if (id !== sequence || !allowed(owner)) return false
    state.members = result.members; state.listStatus = 'ready'
    try { return selected === null || await readTarget(owner, selected) }
    catch (error) { await failure(error, '未能核对目标当前资格，请重试。'); return false }
  }
  async function select(accountId) {
    const owner = state.owner
    if (state.busy || !allowed(owner)) return false
    state.selected = accountId; state.confirmation = null; state.uncertain = false; state.error = ''; state.notice = ''
    try { return await readTarget(owner, accountId) }
    catch (error) {
      if (allowed(owner) && state.selected === accountId) await failure(error, '未能读取目标当前资格，请核对后再操作。')
      return false
    }
  }
  async function refresh() {
    if (state.busy) return false
    const owner = state.owner, wasUncertain = state.uncertain
    state.busy = true
    let verified
    try { verified = await auth.check() } finally { state.busy = false }
    if (!verified || (owner !== null && !allowed(owner))) return false
    const loaded = await load()
    if (loaded && state.target) {
      state.uncertain = false; state.error = ''
      state.notice = wasUncertain ? '已读取目标当前资格，请核对下方状态；不会自动重放撤销。' : '已核对当前成员和目标资格。'
    }
    return loaded
  }
  async function ask() {
    const owner = state.owner, selected = state.selected
    if (state.busy || state.uncertain || !allowed(owner) || !revocable(state.target)) return false
    state.busy = true; state.error = ''; state.notice = ''
    try {
      if (!(await auth.check()) || !allowed(owner) || state.selected !== selected) return false
      const id = ++sequence
      const result = await send(membersPath)
      if (id !== sequence || !allowed(owner) || state.selected !== selected) return false
      state.members = result.members; state.listStatus = 'ready'
      if (!(await readTarget(owner, selected))) return false
      if (!revocable(state.target)) { state.notice = '目标当前已不适用撤销，请核对当前资格及角色。'; return false }
      state.confirmation = { account_id: selected, login_name: state.target.login_name }
      return true
    } catch (error) {
      if (allowed(owner)) await failure(error, '未能核对目标当前资格，尚未提交撤销。请重试核对。')
      return false
    } finally { state.busy = false }
  }
  function cancel() { state.confirmation = null }
  async function confirm() {
    const target = state.confirmation, owner = state.owner
    if (state.busy || !target || !allowed(owner) || state.selected !== target.account_id) return false
    state.confirmation = null; state.busy = true; state.error = ''; state.notice = ''
    let submitted = false
    try {
      if (!(await auth.check()) || !allowed(owner) || state.selected !== target.account_id) return false
      const id = ++sequence
      submitted = true
      const saved = await send(`${membersPath}/${target.account_id}/revoke`, { method: 'POST', body: {} })
      if (id !== sequence || !allowed(owner) || state.selected !== target.account_id) {
        if (allowed(owner) && state.selected === target.account_id) {
          state.uncertain = true; state.error = '暂未确认撤销结果，请先核对目标当前资格；不会自动重放。'
        }
        return false
      }
      if (saved.account_id !== target.account_id || saved.membership_status !== 'revoked') throw new Error('撤销结果不一致')
      state.target = saved; state.status = 'ready'; state.uncertain = false
      state.members = state.members.map(row => row.account_id === saved.account_id ? saved : row)
      state.notice = '目标当前成员资格已撤销，共享及登记权限已收回；原账号和已核对资料保留。'
      return true
    } catch (error) {
      if (allowed(owner) && state.selected === target.account_id) {
        if (authErrors.includes(error.code)) await failure(error, '当前权限已变化，请核对本人身份。')
        else if (rejected.has(error.code)) await failure(error, error.message)
        else {
          state.target = null; state.status = 'error'; state.uncertain = submitted
          state.error = submitted ? '暂未确认撤销结果，请先核对目标当前资格；不会自动重放。' : '未能核实身份，请重试核对。'
        }
      }
      return false
    } finally { state.busy = false }
  }
  return { state, load, select, refresh, ask, cancel, confirm, conceal, revocable,
    dispose() { active = false; stop(); conceal() } }
}

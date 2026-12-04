import { reactive, watch } from 'vue'
import { request } from './api.js'

export const administratorsPath = '/api/management/administrators'
export const transferPath = '/api/management/head/transfer'
const denied = code => ['LOGIN_REQUIRED', 'SESSION_RESET', 'FORBIDDEN', 'HEAD_INVALID'].includes(code)
const definite = code => denied(code) || ['VALIDATION_ERROR', 'CSRF_INVALID', 'MEMBER_NOT_FOUND', 'TARGET_STATE_CONFLICT',
  'HEAD_VERSION_CONFLICT', 'APPOINTMENT_CONFLICT', 'DEMOTION_CONFLICT', 'HEAD_TRANSFER_CONFLICT', 'DATABASE_BUSY', 'BAD_REQUEST', 'UNSUPPORTED_MEDIA_TYPE', 'REQUEST_TOO_LARGE'].includes(code)
const unknown = kind => `暂未确认${kind === 'transfer' ? '交接' : kind === 'demote' ? '降级' : '任命'}结果，请先核对本人当前身份，再按当前权限核对；不会自动重放写请求。`
const integer = n => Number.isSafeInteger(n) && n >= 0
const validTarget = (t, id) => t?.account_id === id && typeof t.login_name === 'string' &&
  ['active', 'none', 'revoked'].includes(t.membership_status) && ['member', 'admin'].includes(t.management_role) &&
  ['member', 'admin', 'head'].includes(t.role) && integer(t.revocation_seq) && integer(t.demotion_seq)

export function createAdministration(auth, send = request, reportTransfer = () => {}) {
  const state = reactive({ members: [], targetId: null, target: null, head: null, confirmation: null,
    status: 'idle', busy: false, verifying: false, needsCheck: true, feedback: '', message: '' })
  let operation = 0, epoch = 0, verifying = 0, disposed = false, owner = auth.state.account?.account_id
  let knownHead = 0, checkedEpoch = -1
  const known = new Map(), pending = new Map()
  const allowed = () => !disposed && auth.state.status === 'authenticated' && auth.state.permissions?.head === true
  const same = (run, id, account) => run === operation && id === state.targetId && allowed() && auth.state.account?.account_id === account
  const appointable = () => !state.needsCheck && state.target?.membership_status === 'active' && state.target?.role === 'member'
  const demotable = () => !state.needsCheck && state.target?.membership_status === 'active' && state.target?.role === 'admin'
  const transferable = () => demotable() && state.target.account_id !== owner
  function conceal(reset = false) {
    ++operation; state.members = []; state.target = null; state.head = null; state.confirmation = null
    state.busy = false; state.verifying = false; state.needsCheck = true; state.status = 'idle'
    state.feedback = pending.has(state.targetId) ? 'unknown' : ''
    state.message = pending.has(state.targetId) ? unknown(pending.get(state.targetId)) : ''
    if (reset) {
      state.targetId = null; pending.clear(); known.clear(); knownHead = 0; state.message = ''; state.feedback = ''
    }
  }
  const stop = watch(() => [auth.state.status, auth.state.account?.account_id, auth.state.permissions?.head], () => {
    ++epoch; state.confirmation = null
    const next = auth.state.account?.account_id
    if (auth.state.status === 'anonymous' || (next != null && owner != null && next !== owner) ||
        (auth.state.status === 'authenticated' && next != null && auth.state.permissions != null && !auth.state.permissions.head)) {
      if (next === owner && auth.state.status === 'authenticated' && auth.state.permissions?.management &&
          !auth.state.identityNotice && [...pending.values()].includes('transfer')) reportTransfer('unknown', owner)
      conceal(true)
    }
    else if (!verifying) {
      conceal()
      if (auth.state.status === 'error') { state.status = 'error'; state.message = '未能核实当前身份，请重试核对；不能据此判断资格或任命结果。' }
    }
    if (next != null) owner = next
  }, { flush: 'sync' })
  async function verify(run, id, account) {
    ++verifying; state.verifying = true
    // 身份核实期间也清敏感对象；仅保留原数字ID和未明标记。
    state.members = []; state.target = null; state.head = null
    try {
      const current = await auth.check() && same(run, id, account)
      if (current) checkedEpoch = epoch
      return current
    }
    finally { --verifying; if (run === operation) state.verifying = false }
  }
  function accept(result, id) {
    if (!result?.head || result.head.account_id !== owner || !integer(result.head.version) || result.head.version < 1 ||
        result.head.version < knownHead || !validTarget(result.target, id)) throw new Error('目标或归属核对响应无效')
    const t = result.target, previous = known.get(id)
    if (previous && (t.revocation_seq < previous.revocation_seq || t.demotion_seq < previous.demotion_seq ||
        (t.revocation_seq === previous.revocation_seq && t.demotion_seq === previous.demotion_seq &&
         previous.management_role === 'admin' && t.management_role === 'member'))) throw new Error('旧目标响应已忽略')
    known.set(id, { ...t }); knownHead = result.head.version
    state.target = t; state.head = result.head
  }
  async function load() {
    if (disposed || !auth.state.account || auth.state.permissions?.head !== true) return false
    const run = ++operation, id = state.targetId, account = auth.state.account.account_id
    state.busy = true; state.confirmation = null; state.needsCheck = true; state.status = 'loading'; state.message = ''
    try {
      if (!(await verify(run, id, account))) return false
      const stamp = epoch
      try {
        const list = await send(administratorsPath)
        if (!same(run, id, account) || stamp !== epoch) return false
        if (!Array.isArray(list?.members) || !list.members.every(t => validTarget(t, t.account_id)) ||
            list.head?.account_id !== account || !integer(list.head.version) || list.head.version < Math.max(1, knownHead)) throw new Error('列表核对响应无效')
        let result
        if (id !== null) {
          result = await send(`${administratorsPath}/${id}`)
          if (!same(run, id, account) || stamp !== epoch) return false
          accept(result, id)
        }
        // 目标读取后的更晚快照优先，列表不能再显示同目标的旧角色。
        state.members = list.members.map(t => {
          if (t.account_id === id && result) return result.target
          const previous = known.get(t.account_id)
          return previous && (t.revocation_seq < previous.revocation_seq || t.demotion_seq < previous.demotion_seq ||
            (t.revocation_seq === previous.revocation_seq && t.demotion_seq === previous.demotion_seq &&
             previous.management_role === 'admin' && t.management_role === 'member')) ? previous : t
        })
        knownHead = Math.max(knownHead, list.head.version)
        if (!result) state.head = list.head
        const wasPending = pending.has(id); pending.delete(id)
        state.status = 'ready'; state.needsCheck = false; state.feedback = 'checked'
        state.message = wasPending ? '已核对原账号当前资格、角色及归属。这是当前保存事实，不能据此确定某次未确认请求的经过；新操作须重新明确确认。' : '已核对当前目标及主管理员归属，请选择适用的有效成员或管理员。'
        return true
      } catch (error) {
        if (!same(run, id, account) || stamp !== epoch) return false
        state.members = []; state.target = null; state.head = null; state.status = 'error'
        state.feedback = pending.has(id) ? 'unknown' : 'error'; state.message = pending.has(id) ? unknown(pending.get(id)) : '未能读取并核对当前成员，请重试；不能据此判断没有成员。'
        if (denied(error.code)) await verify(run, id, account)
        return false
      }
    } finally {
      if (run === operation) {
        state.busy = false; state.verifying = false
        if (state.status === 'loading') { state.status = 'error'; state.message = '身份核对未完成，请重试核对当前身份和原账号状态。' }
      }
    }
  }
  async function select(id) {
    if (!allowed() || !integer(id) || id < 1) return false
    state.targetId = id
    return load()
  }
  async function refresh() {
    // 外部身份核实失败时没有account，先恢复身份再按原ID读；绝不重放POST。
    if (!auth.state.account) {
      if (!(await auth.check())) return false
    }
    return load()
  }
  function ask(kind = 'appoint') {
    if (!['appoint', 'demote', 'transfer'].includes(kind) || !allowed() || state.busy ||
        !(kind === 'transfer' ? transferable() : kind === 'demote' ? demotable() : appointable()) || pending.has(state.targetId) || !state.head) return false
    const actor = state.members.find(t => t.account_id === owner)
    if (kind === 'transfer' && (!validTarget(actor, owner) || actor.role !== 'head')) return false
    state.confirmation = { kind, target: { ...state.target }, head: { ...state.head }, actor: actor ? { ...actor } : null }
    return true
  }
  function cancel() { state.confirmation = null }
  async function confirm() {
    const base = state.confirmation
    if (!base || !allowed() || state.busy || !(base.kind === 'transfer' ? transferable() : base.kind === 'demote' ? demotable() : appointable()) || base.target.account_id !== state.targetId) return false
    const run = ++operation, id = state.targetId, account = auth.state.account.account_id
    state.busy = true; state.confirmation = null; state.message = ''; state.needsCheck = true
    try {
      if (!(await verify(run, id, account))) return false
      const stamp = epoch
      pending.set(id, base.kind); state.feedback = 'saving'; state.message = unknown(base.kind)
      try {
        const result = await send(base.kind === 'transfer' ? transferPath : `${administratorsPath}/${id}/${base.kind}`, { method: 'POST', body: {
          ...(base.kind === 'transfer' ? { account_id: id } : {}),
          expected_head_version: base.head.version, expected_revocation_seq: base.target.revocation_seq,
          expected_demotion_seq: base.target.demotion_seq, expected_membership_status: base.target.membership_status,
          expected_management_role: base.target.management_role,
        } })
        if (!same(run, id, account) || stamp !== epoch) return false
        if (base.kind === 'transfer') {
          if (result?.head?.account_id !== id || result.head.version !== base.head.version + 1 ||
              !validTarget(result.target, id) || result.target.role !== 'head' || result.target.management_role !== 'admin' || result.target.membership_status !== 'active' ||
              result.target.revocation_seq !== base.target.revocation_seq || result.target.demotion_seq !== base.target.demotion_seq ||
              !validTarget(result.previous_head, account) || result.previous_head.role !== 'admin' || result.previous_head.management_role !== 'admin' || result.previous_head.membership_status !== 'active') throw new Error('交接结果无效')
          pending.delete(id)
          reportTransfer('saved', account)
          // 明确提交结果不等于当前权限；只读本人context，不再读失权的候选。
          await auth.check()
          return true
        }
        if (result?.target?.role !== (base.kind === 'demote' ? 'member' : 'admin') || result.target.membership_status !== 'active' ||
            result.target.demotion_seq !== base.target.demotion_seq + (base.kind === 'demote' ? 1 : 0) ||
            result.target.revocation_seq !== base.target.revocation_seq) throw new Error('任免结果无效')
        accept(result, id); pending.delete(id)
        state.status = 'ready'; state.feedback = 'saved'; state.needsCheck = false
        state.members = [base.actor, result.target].filter(Boolean)
        state.message = base.kind === 'demote' ? '已降为普通成员，管理权限立即收回。原账号、成员资格、原登录、资料、密码和本人登记保留；目标可经提醒继续普通成员功能。' : '已任命为普通管理员。原账号、成员资格和本人登记保留；可分担成员及服务器管理，未取得任免或交接权。'
        return true
      } catch (error) {
        if (!same(run, id, account) || stamp !== epoch) return false
        if (definite(error.code)) pending.delete(id)
        state.target = null; state.head = null; state.status = 'error'
        state.feedback = definite(error.code) ? 'error' : 'unknown'; state.message = definite(error.code) ? error.message : unknown(base.kind)
        if (base.kind === 'transfer' && !definite(error.code)) {
          reportTransfer('unknown', account)
          await verify(run, id, account)
        } else if (denied(error.code)) await verify(run, id, account)
        return false
      }
    } finally { if (run === operation) { state.busy = false; state.verifying = false } }
  }
  function dispose() { disposed = true; stop(); conceal(true) }
  function captureOperation() {
    const run = operation, id = state.targetId, account = owner
    return () => same(run, id, account) && checkedEpoch === epoch
  }
  return { state, load, select, refresh, ask, cancel, confirm, appointable, demotable, transferable, captureOperation, dispose }
}

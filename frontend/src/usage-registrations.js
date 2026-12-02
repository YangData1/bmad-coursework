import { computed, reactive, watch } from 'vue'
import { request } from './api.js'

export const unknownResult = '暂未确认提交结果，请先核对已保存结果，再决定是否重试'
const denied = code => ['LOGIN_REQUIRED', 'SESSION_RESET', 'FORBIDDEN', 'HEAD_INVALID'].includes(code)
const rejected = code => ['VALIDATION_ERROR', 'CSRF_INVALID', 'SERVER_DISABLED', 'SERVER_NOT_FOUND',
  'DATABASE_BUSY', 'FORBIDDEN', 'LOGIN_REQUIRED', 'SESSION_RESET', 'HEAD_INVALID', 'BAD_REQUEST',
  'UNSUPPORTED_MEDIA_TYPE', 'REQUEST_TOO_LARGE'].includes(code)

export function beijingInput(value) {
  if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d{1,3})?)?$/.test(value)) return null
  const result = value + '+08:00'
  const instant = Date.parse(result)
  if (!Number.isFinite(instant)) return null
  // Date.parse会将2月30日正规化；显式往返校验，避免悄悄换日。
  const roundtrip = new Date(instant + 8 * 3600000).toISOString().slice(0, 19)
  if (roundtrip !== (value.length === 16 ? value + ':00' : value.slice(0, 19))) return null
  return result
}

export function createUsageRegistration(auth, send = request, monotonic = () => performance.now()) {
  const state = reactive({ target: null, server: null, registration: null, plans: null, status: 'idle', error: '',
    kind: 'at', date: '', fields: {}, saving: false, verifying: false, feedback: '', outcome: 'idle',
    serverNow: null })
  let epoch = 0, operation = 0, disposed = false, owner = auth.state.account?.account_id
  let anchor = 0, tick = 0
  const elapsed = reactive({ value: 0 })
  const allowed = () => !disposed && auth.state.status === 'authenticated' &&
    auth.state.permissions?.shared === true && auth.state.account != null
  const canCreate = computed(() => allowed() && state.status === 'ready' && state.server?.enabled &&
    !state.registration && !state.saving && !state.verifying && state.outcome !== 'unknown')
  const isOverdue = item => item?.estimate_kind === 'at' && state.serverNow != null &&
    Date.parse(item.expected_end_at) <= state.serverNow + elapsed.value
  const overdue = computed(() => isOverdue(state.registration))
  function clearContent() { state.server = null; state.registration = null; state.plans = null; state.serverNow = null; state.status = 'idle'; state.error = '' }
  function clearDraft() { state.kind = 'at'; state.date = ''; state.fields = {}; state.feedback = ''; state.outcome = 'idle' }
  function clock(value) {
    state.serverNow = Date.parse(value); anchor = monotonic(); elapsed.value = 0
  }
  function pulse() { if (state.serverNow != null) elapsed.value = Math.max(0, monotonic() - anchor) }
  const stop = watch(() => [auth.state.status, auth.state.account?.account_id, auth.state.permissions?.shared], () => {
    ++epoch; clearContent()
    const next = auth.state.account?.account_id
    if (['anonymous', 'error'].includes(auth.state.status) || (next != null && next !== owner) ||
        (auth.state.status === 'authenticated' && auth.state.permissions?.shared === false)) clearDraft()
    if (next != null) owner = next
  }, { flush: 'sync' })
  const current = (run, generation, target, account) => !disposed && run === operation && epoch === generation &&
    state.target === target && allowed() && auth.state.account.account_id === account
  async function verify(run, target, account) {
    state.verifying = true
    try {
      const valid = await auth.check()
      return valid && run === operation && target === state.target && allowed() && auth.state.account.account_id === account
    } finally { state.verifying = false }
  }
  async function read(run, target, account) {
    try { return await readVerified(run, target, account) }
    finally {
      // 同目标的核实/读取也可能被App的focus/pageshow取代。
      // 不采信过时结果，不无限自动补请求；仅当前操作结束后提供明确重试。
      if (!disposed && run === operation && target === state.target &&
          ['idle', 'loading'].includes(state.status)) {
        clearContent(); state.status = 'error'
        state.error = '本次读取已被新的身份核实打断，请重试核对已保存结果。'
      }
    }
  }
  async function readVerified(run, target, account) {
    if (!(await verify(run, target, account))) return false
    const generation = epoch
    state.status = 'loading'
    try {
      const result = await send(`/api/servers/${target}`)
      if (!current(run, generation, target, account)) return false
      if (result.server?.id !== target || !Number.isFinite(Date.parse(result.server_now)) ||
          !Object.hasOwn(result, 'registration') ||
          (result.registration && (result.registration.server_id !== target || result.registration.account_id !== account)) ||
          !Array.isArray(result.plans) || result.plans.some(item =>
            !Number.isSafeInteger(item.id) || !Number.isSafeInteger(item.account_id) || item.server_id !== target ||
            !['at', 'unknown'].includes(item.estimate_kind) || !Number.isFinite(Date.parse(item.updated_at)) ||
            (item.estimate_kind === 'at' ? !Number.isFinite(Date.parse(item.expected_end_at)) : item.expected_end_at !== null) ||
            !['platform_account', 'research_group', 'email'].every(key => typeof item[key] === 'string' && item[key].length > 0) ||
            typeof item.member_disabled !== 'boolean') ||
          new Set(result.plans.map(item => item.account_id)).size !== result.plans.length ||
          result.plans.filter(item => item.account_id === account).length !== (result.registration ? 1 : 0) ||
          (result.registration && !result.plans.some(item => item.account_id === account && item.id === result.registration.id))) {
        throw new Error('详情响应无效')
      }
      state.server = result.server; state.registration = result.registration; state.plans = result.plans; clock(result.server_now)
      state.status = 'ready'
      if (state.outcome === 'unknown') {
        state.outcome = result.registration ? 'saved' : 'checked'
        state.feedback = result.registration ? '已核对到本人已保存登记，请以下方保存内容为准。' :
          '已核对：当前没有本人未结束登记。请核实输入后决定是否重新提交。'
      }
      return true
    } catch (error) {
      if (!current(run, generation, target, account)) return false
      clearContent(); state.status = error.code === 'SERVER_NOT_FOUND' ? 'missing' : 'error'
      state.error = error.code === 'SERVER_NOT_FOUND' ? error.message : '未能完整读取服务器和各成员计划，请重试；尚不能判断是否已有登记或联系资料。'
      if (denied(error.code)) await verify(run, target, account)
      return false
    }
  }
  async function load(target = state.target) {
    target = Number(target)
    if (!Number.isSafeInteger(target) || target < 1) {
      ++operation; clearContent(); clearDraft(); state.target = null; state.status = 'missing'; state.error = '请返回列表核对服务器目标。'; return false
    }
    if (target !== state.target) {
      ++operation; ++epoch; clearContent(); clearDraft(); state.target = target
    }
    if (state.saving || state.verifying || !allowed()) return false
    try { return await read(++operation, target, auth.state.account.account_id) }
    finally {
      if (!disposed && target !== state.target && state.target != null && allowed() && !state.saving) await load(state.target)
    }
  }
  async function save() {
    if (!canCreate.value) return false
    const run = ++operation, target = state.target, account = auth.state.account.account_id
    const body = { estimate_kind: state.kind, expected_end_at: state.kind === 'unknown' ? null : beijingInput(state.date) }
    state.saving = true; state.fields = {}; state.feedback = ''; state.outcome = 'idle'
    try {
      // 重新读取目标和本人记录，失败时不提交；服务端仍是最终授权与校验依据。
      if (!(await read(run, target, account))) return false
      if (!state.server.enabled) { state.feedback = '该服务器清单项已停用，不能新建登记。'; return false }
      if (state.registration) { state.feedback = '已有本人未结束登记，请核对已保存结果。'; return false }
      if (body.estimate_kind === 'at' && !body.expected_end_at) {
        state.fields = { expected_end_at: '请填写完整有效日期和北京时间。' }; return false
      }
      const generation = epoch
      state.outcome = 'saving'
      try {
        const result = await send(`/api/servers/${target}/registrations`, { method: 'POST', body })
        if (!current(run, generation, target, account)) return false
        if (!result.registration || result.registration.account_id !== account || result.registration.server_id !== target ||
            !Number.isFinite(Date.parse(result.server_now))) throw new Error('保存响应无效')
        state.registration = result.registration; clock(result.server_now)
        state.outcome = 'saved'; state.feedback = '本人使用登记已保存，请核对下方已保存结果。'
        // 创建响应确认本人保存；共享表必须重新取得一致快照，不用旧联系资料拼行。
        await read(run, target, account)
        state.date = ''; return true
      } catch (error) {
        if (!current(run, generation, target, account)) return false
        state.fields = error.fieldErrors || {}
        if (error.code === 'REGISTRATION_EXISTS') {
          state.outcome = 'unknown'; state.feedback = '已有本人未结束登记，正在核对已保存结果。'
          await read(run, target, account)
        } else if (rejected(error.code)) {
          state.outcome = 'error'; state.feedback = error.message
          if (['SERVER_DISABLED', 'SERVER_NOT_FOUND'].includes(error.code)) await read(run, target, account)
          else if (denied(error.code)) await verify(run, target, account)
        } else {
          state.outcome = 'unknown'; state.feedback = unknownResult
          await read(run, target, account)
        }
        return false
      }
    } finally {
      state.saving = false
      if (!disposed && allowed() && auth.state.account.account_id !== account) {
        await load(state.target)
        return false
      }
      // 生命周期核实打断提交时，不采信旧响应；重新读取当前目标但绝不重放POST。
      if (!disposed && run === operation && allowed() && state.status === 'idle') {
        state.outcome = 'unknown'; state.feedback = unknownResult
        await read(run, target, account)
      } else if (!disposed && target !== state.target && allowed()) await load(state.target)
    }
  }
  function dispose() { disposed = true; ++operation; ++epoch; stop(); clearContent(); clearDraft(); if (tick) clearInterval(tick) }
  function startClock() { if (!tick) tick = setInterval(pulse, 1000) }
  return { state, canCreate, overdue, isOverdue, load, save, pulse, startClock, dispose }
}

// 结束结果与“服务器当前本人条目”分开：仅按本次原ID核对，不能用新条推断旧请求。
export function createEndRegistration(auth, usage, send = request) {
  const state = reactive({ confirmation: null, context: null, result: null, busy: false, uncertain: false, feedback: '' })
  let generation = 0, disposed = false
  const allowed = () => !disposed && auth.state.status === 'authenticated' && auth.state.permissions?.shared === true
  const matches = context => allowed() && context?.account_id === auth.state.account?.account_id && context?.server_id === usage.state.target
  const current = (context, stamp) => stamp === generation && matches(context) && state.context?.id === context.id &&
    state.context.account_id === context.account_id && state.context.server_id === context.server_id
  const canEnd = computed(() => allowed() && usage.state.status === 'ready' && usage.state.registration &&
    !usage.state.saving && !usage.state.verifying && !state.busy && !state.uncertain)
  function clear() { state.confirmation = null; state.context = null; state.result = null; state.uncertain = false; state.feedback = '' }
  const stop = watch(() => [auth.state.status, auth.state.account?.account_id, auth.state.permissions?.shared, usage.state.target], () => {
    ++generation; state.confirmation = null
    if (disposed || (state.context && usage.state.target !== state.context.server_id) ||
        ['anonymous'].includes(auth.state.status) ||
        (auth.state.account && state.context && auth.state.account.account_id !== state.context.account_id) ||
        (auth.state.status === 'authenticated' && auth.state.permissions?.shared === false)) clear()
    else if (auth.state.status === 'error') { state.result = null; if (state.context) { state.uncertain = true; state.feedback = unknownResult } }
  }, { flush: 'sync' })
  async function ask() {
    if (!canEnd.value) return false
    state.busy = true
    try {
      if (!(await usage.load()) || !allowed() || !usage.state.registration) return false
      const registration = usage.state.registration
      state.context = { id: registration.id, server_id: registration.server_id, account_id: registration.account_id }
      state.result = null; state.feedback = ''
      state.confirmation = { ...state.context, name: usage.state.server.name, login_name: auth.state.account.login_name,
        estimate_kind: registration.estimate_kind, expected_end_at: registration.expected_end_at, change_note: registration.change_note }
      return true
    } finally { state.busy = false }
  }
  function cancel() { if (!state.busy) { state.confirmation = null } }
  function validResult(result, context) {
    const row = result?.registration
    if (!row || !Object.hasOwn(row, 'ended_at') || row.id !== context.id || row.server_id !== context.server_id || row.account_id !== context.account_id ||
        !Number.isFinite(Date.parse(result.server_now)) ||
        (row.ended_at != null && (!Number.isFinite(Date.parse(row.ended_at)) || !['self', 'server_disabled'].includes(row.end_kind)))) throw new Error('原登记结果无效')
    return row
  }
  async function finish(row, context) {
    // 读取共享快照后才在当前目标展示结果；刷新失败仍保留已由原ID明确确认的结果。
    await usage.load(context.server_id)
    if (!matches(context) || state.context?.id !== context.id) return false
    state.result = row; state.uncertain = false
    if (row.ended_at != null) { usage.state.feedback = ''; usage.state.outcome = 'idle' }
    state.feedback = row.ended_at == null ? '已核对：该原登记仍未结束。需要重试时，请再次打开弹窗并明确确认。' :
      `原登记 ${row.id} 已${row.end_kind === 'self' ? '本人结束' : '因服务器停用管理关闭'}，原记录保留。`
    return true
  }
  async function checkResult() {
    if (state.busy || !state.context || !matches(state.context)) return false
    const context = { ...state.context }; state.busy = true; state.result = null; state.uncertain = true; state.feedback = unknownResult
    let stamp
    try {
      if (!(await auth.check()) || !matches(context)) return false
      stamp = generation
      const result = await send(`/api/registrations/${context.id}`)
      if (!current(context, stamp)) return false
      return await finish(validResult(result, context), context)
    } catch {
      if (current(context, stamp)) { state.result = null; state.uncertain = true; state.feedback = unknownResult }
      return false
    } finally {
      state.busy = false
      if (!disposed && allowed() && usage.state.status === 'idle') await usage.load()
    }
  }
  async function confirm() {
    if (!state.confirmation || state.busy || !canEnd.value || !matches(state.confirmation)) return false
    const context = { id: state.confirmation.id, server_id: state.confirmation.server_id, account_id: state.confirmation.account_id }
    state.confirmation = null; state.busy = true; state.result = null; state.feedback = ''
    let sent = false, stamp
    try {
      if (!(await auth.check()) || !matches(context)) return false
      stamp = generation
      sent = true; state.uncertain = true; state.feedback = unknownResult
      const result = await send(`/api/registrations/${context.id}/end`, { method: 'POST', body: {} })
      if (!current(context, stamp)) return false
      const row = validResult(result, context)
      if (row.ended_at == null) throw new Error('结束响应未确认终态')
      return await finish(row, context)
    } catch (error) {
      if (current(context, stamp)) {
        if (rejected(error.code) || error.code === 'REGISTRATION_NOT_FOUND') {
          state.uncertain = false; state.feedback = error.message
          if (denied(error.code)) await auth.check()
        } else { state.uncertain = true; state.feedback = unknownResult }
      }
      return false
    } finally {
      state.busy = false
      if (sent && state.uncertain && state.context?.id === context.id) state.feedback = unknownResult
      if (!disposed && allowed() && usage.state.status === 'idle') await usage.load()
    }
  }
  function dispose() { disposed = true; ++generation; stop(); clear() }
  return { state, canEnd, ask, cancel, confirm, checkResult, dispose }
}

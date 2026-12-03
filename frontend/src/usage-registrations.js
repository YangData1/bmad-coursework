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
    serverNow: null, updating: false })
  let epoch = 0, operation = 0, disposed = false, owner = auth.state.account?.account_id
  const knownRows = new Map(), knownServers = new Map()
  function observeRegistration(row) {
    if (!row || row.account_id !== auth.state.account?.account_id) return row
    const old = knownRows.get(row.id)
    const current = old && (old.ended_at != null || old.version > row.version) ? old : row
    knownRows.set(row.id, current)
    if (state.registration?.id === current.id && current.ended_at != null) state.registration = null
    if (current.ended_at != null && state.plans) state.plans = state.plans.filter(plan => plan.id !== current.id)
    return current
  }
  function observeServer(row) {
    const old = knownServers.get(row.id)
    const current = old && old.version > row.version ? old : row
    knownServers.set(row.id, current)
    return current
  }
  let anchor = 0, tick = 0
  const elapsed = reactive({ value: 0 })
  const allowed = () => !disposed && auth.state.status === 'authenticated' &&
    auth.state.permissions?.shared === true && auth.state.account != null
  const canCreate = computed(() => allowed() && state.status === 'ready' && state.server?.enabled &&
    !state.registration && !state.saving && !state.verifying && !state.updating && state.outcome !== 'unknown')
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
        (auth.state.status === 'authenticated' && auth.state.permissions?.shared === false)) {
      clearDraft(); knownRows.clear(); knownServers.clear()
    }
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
      state.server = observeServer(result.server)
      const own = observeRegistration(result.registration)
      state.registration = state.server.enabled && own?.ended_at == null ? own : null
      state.plans = state.server.enabled ? result.plans.filter(row => knownRows.get(row.id)?.ended_at == null) : []
      clock(result.server_now)
      state.status = 'ready'
      if (state.outcome === 'unknown') {
        state.outcome = state.registration ? 'saved' : 'checked'
        state.feedback = state.registration ? '已核对到本人已保存登记，请以下方保存内容为准。' :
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
        const row = observeRegistration(result.registration)
        state.registration = state.server?.enabled && row.ended_at == null ? row : null; clock(result.server_now)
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
  return { state, canCreate, overdue, isOverdue, load, save, pulse, startClock, dispose, observeRegistration }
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
    !usage.state.saving && !usage.state.verifying && !usage.state.updating && !state.busy && !state.uncertain)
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
    row = usage.observeRegistration?.(row) || row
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

// 更新草稿保留其原版本；身份核实或后台重读不得给旧输入静默套用新版本。
export function createUpdateRegistration(auth, usage, ending, send = request) {
  const state = reactive({ base: null, kind: 'at', date: '', note: '', fields: {}, busy: false,
    uncertain: false, conflict: false, context: null, result: null, feedback: '' })
  let generation = 0, serial = 0, operation = 0, disposed = false
  let owner = auth.state.account?.account_id, target = usage.state.target
  // 仅在本详情组件内存中保留未确认原ID；切目标不代表服务端请求被取消。
  const pending = new Map()
  const key = c => `${c.account_id}:${c.server_id}`
  const forget = c => { if (pending.get(key(c))?.nonce === c.nonce) pending.delete(key(c)) }
  const allowed = () => !disposed && auth.state.status === 'authenticated' && auth.state.permissions?.shared === true
  const matches = c => allowed() && c?.account_id === auth.state.account?.account_id && c?.server_id === usage.state.target
  const same = c => state.context?.nonce === c.nonce && state.context?.id === c.id
  const owns = run => !disposed && run === operation
  const current = (c, stamp, run) => owns(run) && stamp === generation && matches(c) && same(c)
  const canUpdate = computed(() => allowed() && usage.state.status === 'ready' && usage.state.server?.enabled &&
    state.base && state.base.id === usage.state.registration?.id && !state.busy && !state.uncertain && !state.conflict &&
    !usage.state.saving && !usage.state.verifying && !ending.state.busy && !ending.state.uncertain && !ending.state.confirmation)
  const noteRequired = computed(() => state.base?.estimate_kind === 'at' && (state.kind === 'unknown' ||
    Date.parse(beijingInput(state.date)) > Date.parse(state.base.expected_end_at)))
  function seed(row) {
    state.base = row ? { ...row } : null
    state.kind = row?.estimate_kind || 'at'
    state.date = row?.expected_end_at ? new Date(Date.parse(row.expected_end_at) + 8 * 3600000).toISOString().slice(0, 23) : ''
    state.note = row?.change_note || ''; state.fields = {}
  }
  function clear() {
    seed(null); state.context = null; state.result = null; state.uncertain = false; state.conflict = false; state.feedback = ''
  }
  const stopBlock = watch(() => state.busy || state.uncertain, value => { usage.state.updating = value }, { flush: 'sync' })
  const stopIdentity = watch(() => [auth.state.status, auth.state.account?.account_id, auth.state.permissions?.shared, usage.state.target], () => {
    ++generation
    const nextOwner = auth.state.account?.account_id
    const lost = auth.state.status === 'anonymous' || (nextOwner != null && owner != null && nextOwner !== owner) ||
      (auth.state.status === 'authenticated' && auth.state.permissions?.shared === false)
    if (lost || target !== usage.state.target) {
      ++operation; clear(); state.busy = false
      if (lost) pending.clear()
      target = usage.state.target
      if (!lost && owner != null) {
        const c = pending.get(`${owner}:${target}`)
        if (c) { state.context = c; state.uncertain = true; state.feedback = unknownResult }
      }
    }
    if (nextOwner != null) owner = nextOwner
  }, { flush: 'sync' })
  const stopRow = watch(() => [usage.state.registration, state.busy, state.uncertain], ([row]) => {
    if (!row || !allowed() || state.busy || state.uncertain) return
    if (!state.base || state.base.id !== row.id) { ++generation; state.context = null; state.conflict = false; seed(row) }
  }, { flush: 'sync', immediate: true })
  function valid(result, c) {
    const row = result?.registration
    if (!row || row.id !== c.id || row.account_id !== c.account_id || row.server_id !== c.server_id ||
        !Number.isSafeInteger(row.version) || row.version < 1 || !Object.hasOwn(row, 'ended_at') ||
        !['at', 'unknown'].includes(row.estimate_kind) || typeof row.change_note !== 'string' ||
        (row.estimate_kind === 'at' ? !Number.isFinite(Date.parse(row.expected_end_at)) : row.expected_end_at !== null) ||
        !Number.isFinite(Date.parse(row.updated_at)) || !Number.isFinite(Date.parse(result.server_now)) ||
        (row.ended_at !== null && (!Number.isFinite(Date.parse(row.ended_at)) || !['self', 'server_disabled'].includes(row.end_kind)))) {
      throw new Error('原登记结果无效')
    }
    return row
  }
  async function reload(c, run) {
    await usage.load(c.server_id)
    return owns(run) && matches(c) && same(c)
  }
  async function refresh() {
    if (state.busy || !allowed() || ending.state.busy || ending.state.uncertain) return false
    if (state.uncertain) return checkResult()
    const run = ++operation
    state.busy = true
    const c = state.base ? { id: state.base.id, account_id: state.base.account_id, server_id: state.base.server_id } : null
    try {
      const target = usage.state.target
      if (!(await usage.load()) || !owns(run) || target !== usage.state.target || !allowed()) return false
      seed(usage.state.registration); state.conflict = false; state.fields = {}; state.context = null
      state.feedback = c ? '已读取最新已保存内容，请基于新值手动修改；旧草稿未自动提交。' : ''
      return true
    } finally { if (owns(run)) state.busy = false }
  }
  async function checkResult() {
    if (state.busy || !state.context || !matches(state.context)) return false
    const c = state.context, run = ++operation; state.busy = true; state.result = null
    let stamp
    try {
      if (!(await auth.check()) || !owns(run) || !matches(c) || !same(c)) return false
      stamp = generation
      let row = valid(await send(`/api/registrations/${c.id}`), c)
      if (!current(c, stamp, run)) return false
      row = usage.observeRegistration?.(row) || row
      if (!(await reload(c, run))) return false
      forget(c)
      state.result = row; state.uncertain = false; state.conflict = false; seed(usage.state.registration)
      state.feedback = `已核对原登记 ${row.id} 当前${row.ended_at ? '已结束' : '已保存'}的值及版本。无法据此判定某次未确认请求的结果；请以当前内容为准，需要时手动修改。`
      return true
    } catch {
      if (current(c, stamp, run)) { state.uncertain = true; state.feedback = unknownResult }
      return false
    } finally { if (owns(run)) state.busy = false }
  }
  async function save() {
    if (!canUpdate.value) return false
    const c = { id: state.base.id, account_id: state.base.account_id, server_id: state.base.server_id, nonce: ++serial }
    const run = ++operation
    const body = { expected_version: state.base.version, estimate_kind: state.kind,
      expected_end_at: state.kind === 'unknown' ? null : beijingInput(state.date), change_note: state.note }
    state.context = c; state.busy = true; state.fields = {}; state.feedback = ''; state.result = null
    let stamp, sent = false
    try {
      if (!(await auth.check()) || !owns(run) || !matches(c) || !same(c)) return false
      stamp = generation
      if (body.estimate_kind === 'at' && !body.expected_end_at) {
        state.fields = { expected_end_at: '请填写完整有效日期和北京时间。' }; return false
      }
      // 说明由服务端在版本检查之后校验；前端只作动态必填提示，不抢报陈旧版本的说明错误。
      sent = true; state.uncertain = true; state.feedback = unknownResult
      pending.set(key(c), c)
      let row = valid(await send(`/api/registrations/${c.id}`, { method: 'PATCH', body }), c)
      if (!current(c, stamp, run)) return false
      if (row.ended_at !== null || row.version !== body.expected_version + 1) throw new Error('更新响应未确认保存')
      row = usage.observeRegistration?.(row) || row
      if (!(await reload(c, run))) return false
      forget(c)
      state.result = row; state.uncertain = false; state.conflict = false; seed(usage.state.registration)
      state.feedback = row.ended_at || !usage.state.server?.enabled ? '原登记已结束或服务器已停用，请以当前核对状态为准，原条未重新打开。' : '本人计划已更新并保存，请核对已保存内容及最后更新时间。'
      return true
    } catch (error) {
      if (!current(c, stamp, run)) return false
      if (rejected(error.code) || ['VERSION_CONFLICT', 'REGISTRATION_ENDED', 'REGISTRATION_NOT_FOUND'].includes(error.code)) {
        forget(c); state.uncertain = false; state.fields = error.fieldErrors || {}; state.feedback = error.message
        state.conflict = ['VERSION_CONFLICT', 'REGISTRATION_ENDED', 'REGISTRATION_NOT_FOUND', 'SERVER_DISABLED'].includes(error.code)
        if (denied(error.code)) await auth.check()
      } else { state.uncertain = true; state.feedback = unknownResult }
      return false
    } finally {
      if (owns(run)) {
        state.busy = false
        if (sent && same(c) && state.uncertain) state.feedback = unknownResult
        if (allowed() && matches(c) && usage.state.status === 'idle') await usage.load()
      }
    }
  }
  function dispose() { disposed = true; ++generation; ++operation; pending.clear(); stopIdentity(); stopRow(); stopBlock(); clear(); state.busy = false; usage.state.updating = false }
  return { state, canUpdate, noteRequired, save, refresh, checkResult, dispose }
}

import { reactive, watch } from 'vue'
import { request } from './api.js'

// 与既有Python平台键str.strip保持同一空白集合；JS trim会额外删BOM并漏掉NEL。
const edgeSpace = '[\\u0009-\\u000d\\u001c-\\u0020\\u0085\\u00a0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000]'
export const platformKey = value => value.replace(new RegExp(`^${edgeSpace}+|${edgeSpace}+$`, 'gu'), '')

export function createLookup(auth, send = request) {
  const state = reactive({ input: '', query: '', contact: null, status: 'idle', error: '', fields: {}, busy: false })
  let sequence = 0, command = 0, disposed = false
  const allowed = () => !disposed && auth.state.status === 'authenticated' &&
    auth.state.account != null && auth.state.permissions?.shared === true
  function conceal() {
    ++sequence
    state.contact = null; state.query = ''; state.status = 'idle'; state.error = ''; state.fields = {}
  }
  function edit() {
    ++command; conceal(); state.busy = false
  }
  // 核实期间同步清结果；不要在每次context恢复后自动重查。
  const stop = watch(() => [auth.state.status, auth.state.account?.account_id, auth.state.permissions?.shared], () => {
    conceal()
    // readContext先清account再切checking；临时空账号不能被当作退出。
    if (['anonymous', 'error'].includes(auth.state.status) ||
        (auth.state.status === 'authenticated' && auth.state.account && auth.state.permissions?.shared === false)) state.input = ''
  }, { flush: 'sync' })
  async function search() {
    if (state.busy || !allowed()) return false
    const query = platformKey(state.input), owner = auth.state.account.account_id
    const run = ++command
    conceal()
    if (!query) {
      state.fields = { platform_account: '请填写平台账号，不能全为空白。' }
      return false
    }
    state.busy = true
    try {
      if (!(await auth.check()) || run !== command || !allowed() || auth.state.account.account_id !== owner) return false
      const id = ++sequence
      state.query = query; state.status = 'loading'
      try {
        const result = await send('/api/platform-accounts/lookup?platform_account=' + encodeURIComponent(query))
        if (id !== sequence || run !== command || !allowed() || auth.state.account.account_id !== owner) return false
        if (result.query !== query || (result.contact && result.contact.platform_account !== query)) throw new Error('查询对象不一致')
        state.contact = result.contact; state.status = result.contact ? 'found' : 'empty'
        return true
      } catch (error) {
        if (id !== sequence || run !== command || !allowed() || auth.state.account.account_id !== owner) return false
        state.contact = null; state.status = 'error'
        state.fields = error.fieldErrors || {}
        state.error = '未能读取此账号的对应信息，请重试；尚不能判断是否有对应资料。'
        if (['LOGIN_REQUIRED', 'SESSION_RESET', 'FORBIDDEN'].includes(error.code)) await auth.check()
        return false
      }
    } finally {
      if (run === command) state.busy = false
    }
  }
  async function retryIdentity() { return auth.check() }
  function dispose() { disposed = true; edit(); state.input = ''; stop() }
  return { state, search, edit, dispose, retryIdentity }
}

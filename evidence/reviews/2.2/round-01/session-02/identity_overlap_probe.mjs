// Review-only reproduction of P07's real auth/watch interaction.
import assert from 'node:assert/strict'
import { watch } from '../../../../../frontend/node_modules/vue/dist/vue.runtime.esm-bundler.js'
import { createAuth } from '../../../../../frontend/src/auth.js'
import { createUsageRegistration } from '../../../../../frontend/src/usage-registrations.js'
import { writeFile } from 'node:fs/promises'

const gate = () => { let resolve; const promise = new Promise(r => { resolve = r }); return { promise, resolve } }
const settle = () => new Promise(resolve => setImmediate(resolve))
const context = { account: { account_id: 1 }, permissions: { shared: true } }
let pending = false, contexts = []
const auth = createAuth(async () => {
  if (!pending) return context
  const item = gate(); contexts.push(item); return item.promise
}, () => {})
await auth.check()
let reads = 0
const model = createUsageRegistration(auth, async () => {
  reads++
  return { server: { id: 3, enabled: true, name: 'fictional' }, registration: null, server_now: '2026-12-01T00:00:00Z' }
})
await model.load(3)
const stop = watch(() => [auth.state.status, auth.state.account?.account_id, auth.state.permissions?.shared], () => {
  // Same callback and sync scheduling as ServerDetailView.vue:14-16.
  if (!model.state.verifying && !model.state.saving && auth.state.status === 'authenticated' && auth.state.permissions?.shared) void model.load(3)
}, { flush: 'sync' })
pending = true
const detailReload = model.load(3)
await settle()
assert.equal(contexts.length, 1)
const windowFocusVerification = auth.check()
await settle()
assert.equal(contexts.length, 2)
contexts[1].resolve(context)
await windowFocusVerification
contexts[0].resolve(context)
await detailReload
await settle()
const result = { trigger: 'detail reload auth check pending -> App focus check completes first -> old context completes stale',
  auth_status: auth.state.status, verifying: model.state.verifying, saving: model.state.saving,
  detail_status: model.state.status, server: model.state.server, can_create: model.canCreate.value,
  detail_requests_total: reads, stuck_loading_without_retry: model.state.status === 'idle' && model.state.server === null }
assert.equal(result.auth_status, 'authenticated')
assert.equal(result.verifying, false)
assert.equal(result.stuck_loading_without_retry, true)
await writeFile(new URL('identity-overlap-model.json', import.meta.url), JSON.stringify(result, null, 2) + '\n')
console.log(JSON.stringify(result, null, 2))
stop(); model.dispose()

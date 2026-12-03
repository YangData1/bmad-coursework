import { test } from 'node:test'
import assert from 'node:assert/strict'
import { reactive } from 'vue'
import { createUsageRegistration, createEndRegistration, createUpdateRegistration } from '../src/usage-registrations.js'

const now = '2026-12-03T00:00:00.000Z'
const open = { id: 7, account_id: 1, server_id: 3, version: 1, estimate_kind: 'unknown', expected_end_at: null,
  change_note: '', updated_at: now, created_at: now, ended_at: null, end_kind: null }
const terminal = { ...open, version: 3, ended_at: now, end_kind: 'server_disabled', end_reason: '服务器停用', ended_by: 2 }
const gate = () => { let resolve; const promise = new Promise(r => { resolve = r }); return { promise, resolve } }
const tick = () => new Promise(resolve => setImmediate(resolve))
function detail(enabled, version, row) {
  return { server: { id: 3, name: '虚构', enabled, version }, server_now: now, registration: row,
    plans: row ? [{ ...row, platform_account: '虚构平台', research_group: '虚构组', email: 'fictional@example.org', member_disabled: false }] : [] }
}
for (const known of ['server', 'terminal']) test(`真实更新模型在途，已核实${known}后旧成功不能复活计划`, async () => {
  const pending = gate(); let snapshot = detail(true, 1, open), writes = 0
  const auth = { state: reactive({ status: 'authenticated', account: { account_id: 1 }, permissions: { shared: true } }), async check() { return true } }
  const send = async (_path, options) => options ? (writes++, pending.promise) : snapshot
  const usage = createUsageRegistration(auth, send), end = createEndRegistration(auth, usage, send), update = createUpdateRegistration(auth, usage, end, send)
  await usage.load(3); const saving = update.save(); await tick()
  if (known === 'terminal') usage.observeRegistration(terminal)
  snapshot = detail(false, 2, null); await usage.load()
  pending.resolve({ registration: { ...open, version: 2 }, server_now: now }); await saving
  assert.equal(writes, 1); assert.equal(usage.state.registration, null); assert.deepEqual(usage.state.plans, [])
  assert.equal(usage.state.server.enabled, false); assert.equal(update.canUpdate.value, false)
  if (known === 'terminal') assert.equal(update.state.result.end_kind, 'server_disabled')
  assert.match(update.state.feedback, /已结束或服务器已停用/)
  update.dispose(); end.dispose(); usage.dispose()
})

test('旧共享快照晚到，已知原登记管理关闭后不会重新列入未结束', async () => {
  const pending = gate()
  const auth = { state: reactive({ status: 'authenticated', account: { account_id: 1 }, permissions: { shared: true } }), async check() { return true } }
  const usage = createUsageRegistration(auth, () => pending.promise)
  const reading = usage.load(3); await tick(); usage.observeRegistration(terminal)
  pending.resolve(detail(true, 1, open)); await reading
  assert.equal(usage.state.registration, null); assert.deepEqual(usage.state.plans, [])
  usage.dispose()
})

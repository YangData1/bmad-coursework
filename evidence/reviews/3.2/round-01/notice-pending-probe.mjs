import assert from 'node:assert/strict'
import { createAuth } from '../../../../frontend/src/auth.js'
const deferred = () => { let resolve; const promise = new Promise(r => { resolve = r }); return { promise, resolve } }
const identity = (seq, notice = true) => ({ account: { account_id: 2, role: 'member' }, permissions: { shared: true, management: false },
  identity_notice: notice ? 'management_demoted' : '', identity_notice_snapshot: notice ? `signed-${seq}` : '' })
const pending = deferred(), writes = []
let current = identity(1)
const auth = createAuth(async (url, options) => {
  if (!options) return current
  writes.push(options.body.notice_snapshot)
  if (writes.length === 1) return pending.promise
  current = identity(2, false)
  return current
}, () => {})
await auth.check()
const old = auth.acknowledge()
current = identity(2)
await auth.check()
const freshResult = await auth.acknowledge()
const observed = { fresh_check_succeeded: auth.state.status === 'authenticated', current_snapshot: auth.state.noticeSnapshot,
  fresh_ack_result: freshResult, writes_before_old_settles: [...writes], still_has_notice: auth.state.identityNotice }
assert.equal(freshResult, false)
assert.deepEqual(writes, ['signed-1'])
assert.equal(auth.state.noticeSnapshot, 'signed-2')
pending.resolve(identity(1, false))
assert.equal(await old, false)
assert.equal(await auth.acknowledge(), true)
observed.writes_after_old_settles = writes
observed.recovery_only_after_old_settles = true
console.log(JSON.stringify(observed, null, 2))

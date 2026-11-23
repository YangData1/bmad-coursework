import assert from 'node:assert/strict'
import { watch } from '../../../../frontend/node_modules/vue/dist/vue.runtime.esm-bundler.js'
import { createAuth } from '../../../../frontend/src/auth.js'
import { createReview, reviewPath } from '../../../../frontend/src/membership-review.js'
import { ApiError } from '../../../../frontend/src/api.js'
import { writeFile } from 'node:fs/promises'

const observations = []
const reason = '独立复验：旧版本人工核对草稿，不应自动套入新版申请。'
async function setup(code = 'DATABASE_BUSY') {
  let version = 1, posts = 0
  const errors = [], pending = []
  const auth = createAuth(async () => ({ account: { account_id: 1 }, permissions: { management: true } }), () => {})
  await auth.check()
  const model = createReview(auth, async (url, options) => {
    if (options) { posts++; throw new ApiError('确定拒绝', code) }
    return url === reviewPath ? { applications: [{ account_id: 2 }] } : {
      account: { account_id: 2, membership_status: 'none' },
      application: { version, status: 'pending', platform_account: version === 1 ? 'OldPlatform' : 'CorrectedPlatform', reason: null },
      verified_profile: null,
    }
  })
  const stop = watch(() => [auth.state.status, auth.state.account?.account_id, auth.state.permissions?.management], () => {
    if (auth.state.status === 'authenticated' && auth.state.permissions?.management) {
      if (!model.state.busy) pending.push(model.load().catch(error => errors.push(error.message)))
    } else model.conceal()
  }, { flush: 'sync' })
  await model.load(); await model.select(2)
  model.state.draft = { decision: 'rejected', reason }
  return { auth, model, errors, pending, advance: () => { version = 3 }, posts: () => posts, close: () => { stop(); model.dispose() } }
}
for (const code of ['DATABASE_BUSY', 'CSRF_INVALID', 'VALIDATION_ERROR']) {
  const s = await setup(code)
  try {
    await s.model.submit(); await s.model.retry(); await Promise.all(s.pending)
    assert.equal(s.model.state.draft.reason, reason)
    assert.match(s.model.state.notice, /尚未保存/)
    assert.equal(s.posts(), 1); assert.deepEqual(s.errors, [])
    observations.push({ case: code + '→主动重核同版本', result: 'passed', reason: s.model.state.draft.reason, posts: s.posts() })
  } finally { s.close() }
}
for (const entry of ['retry', 'select']) {
  const s = await setup()
  try {
    await s.model.submit(); await s.model.retry(); s.advance()
    if (entry === 'retry') await s.model.retry()
    else await s.model.select(2)
    await Promise.all(s.pending)
    observations.push({ case: '确定拒绝后先恢复v1草稿/列表，再pending推进v3，经' + entry + '读取', result: s.model.state.draft.reason === '' ? 'passed' : 'stale-draft-retained', targetVersion: s.model.state.target.application.version, platform: s.model.state.target.application.platform_account, draft: { ...s.model.state.draft }, notice: s.model.state.notice, posts: s.posts(), errors: s.errors })
  } finally { s.close() }
}
await writeFile(process.argv[2], JSON.stringify({ observedAt: new Date().toISOString(), observations }, null, 2) + '\n', 'utf8')
console.log(JSON.stringify(observations.map(({case: name,result}) => ({case: name,result})),null,2))

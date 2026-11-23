import assert from 'node:assert/strict'
import { watch } from '../../../../frontend/node_modules/vue/dist/vue.runtime.esm-bundler.js'
import { createAuth } from '../../../../frontend/src/auth.js'
import { createReview, reviewPath } from '../../../../frontend/src/membership-review.js'
import { ApiError } from '../../../../frontend/src/api.js'
import { writeFile } from 'node:fs/promises'

const output = process.argv[2]
const identity = { account: { account_id: 1 }, permissions: { management: true } }
const target = { account: { account_id: 2, membership_status: 'none' }, application: { status: 'pending', version: 1 }, verified_profile: null }
const rows = { applications: [{ account_id: 2 }] }
const observations = []
for (const code of ['DATABASE_BUSY', 'CSRF_INVALID', 'VALIDATION_ERROR']) {
  const auth = createAuth(async () => identity, () => {})
  await auth.check()
  let posts = 0
  const transientErrors = []
  const model = createReview(auth, async (url, options) => {
    if (options) {
      posts++
      throw new ApiError('确定拒绝，未保存', code, null, code === 'VALIDATION_ERROR' ? { reason: '请修改原因' } : {})
    }
    return url === reviewPath ? rows : target
  })
  const stop = watch(() => [auth.state.status, auth.state.account?.account_id, auth.state.permissions?.management], () => {
    if (auth.state.status === 'authenticated' && auth.state.permissions?.management) {
      if (!model.state.busy) void model.load().catch(error => transientErrors.push(error.message))
    } else model.conceal()
  }, { flush: 'sync' })
  await model.load()
  await model.select(2)
  const originalReason = '明确虚构的已填写原因，数据库忙后应可继续核对。'
  model.state.draft = { decision: 'rejected', reason: originalReason }
  await model.submit()
  const rejected = { target: model.state.target, draft: { ...model.state.draft }, fields: { ...model.state.fields }, status: model.state.status }
  await model.retry()
  const afterRetry = { targetId: model.state.target?.account.account_id, draft: { ...model.state.draft }, fields: { ...model.state.fields }, status: model.state.status }
  assert.equal(posts, 1)
  assert.equal(rejected.draft.reason, originalReason)
  assert.equal(rejected.target, null)
  assert.equal(afterRetry.targetId, 2)
  assert.equal(afterRetry.draft.reason, '')
  assert.equal(afterRetry.draft.decision, '')
  observations.push({ code, posts, rejected, afterRetry, inputLost: true, sameAuthorizedOwner: auth.state.account.account_id === 1, transientErrors })
  stop()
  model.dispose()
}
await writeFile(output, JSON.stringify({ observedAt: new Date().toISOString(), outcome: 'reproduced-defect', observations }, null, 2) + '\n', 'utf8')
console.log('已复现：真实 createAuth 身份清空顺序 + 管理页同样的同步 watch，使三种确定拒绝后的输入在 retry 丢失；不是产品通过。')

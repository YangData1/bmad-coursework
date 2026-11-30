import { test } from 'node:test'
import assert from 'node:assert/strict'
import { createMembership, validateApplication } from '../src/membership.js'
import { ApiError } from '../src/api.js'

const snapshot = (status = null, membership = 'none', id = 1) => ({ account: { account_id: id, membership_status: membership }, permissions: { shared: false },
  application: status ? { platform_account: '旧账号', research_group: '旧组', status, reason: status === 'rejected' ? '补正原因' : null, version: 3 } : null })
const deferred = () => { let resolve; const promise = new Promise(r => { resolve = r }); return { promise, resolve } }
const fail = code => Promise.reject(new ApiError('受控错误', code))
function setup(send, initial = snapshot()) {
  const auth = { state: { status: 'authenticated', account: initial.account }, async check() { return true } }
  return { auth, model: createMembership(auth, send) }
}

test('空白独立校验；长文本、内部字符大小写和用户文本保留', () => {
  assert.deepEqual(Object.keys(validateApplication({ platform_account: ' \u2003', research_group: ' \n' })), ['platform_account','research_group'])
  assert.deepEqual(validateApplication({ platform_account: ' X x '+ '长'.repeat(10000), research_group: '<script>test</script>' }), {})
})

test('加载未完成不报未申请，读取失败不转空，手动重试可恢复', async () => {
  const gate = deferred(); let broken = false
  const { model } = setup(() => broken ? fail('DATABASE_UNAVAILABLE') : gate.promise)
  const read = model.load()
  assert.equal(model.state.status, 'loading'); assert.equal(model.state.result, null)
  gate.resolve(snapshot()); await read
  assert.equal(model.state.result.application, null)
  broken = true; await model.load()
  assert.equal(model.state.status, 'error'); assert.equal(model.state.result, null)
  broken = false; await model.retry()
  assert.equal(model.state.status, 'ready')
  assert.equal(model.state.error, '')
})

for (const [status,membership] of [[null,'none'],['rejected','none'],['approved','revoked'],['rejected','revoked']]) {
  test(`首次/补正/重申${membership}/${status}：版本白名单，一次POST，成功清旧原因`, async () => {
    const calls = [], gate = deferred()
    const { model } = setup((url, options) => { calls.push([url,options]); return options ? gate.promise : Promise.resolve(snapshot(status,membership)) })
    await model.load()
    model.state.draft.platform_account = ' X x '; model.state.draft.research_group = '组'; model.state.dirty = true
    const pending = model.submit(); await Promise.resolve()
    assert.equal(await model.submit(), false)
    gate.resolve(snapshot('pending',membership)); assert.equal(await pending, true)
    const writes = calls.filter(([,o]) => o)
    assert.equal(writes.length, 1)
    assert.deepEqual(writes[0][1].body, {platform_account:' X x ',research_group:'组',expected_version:status ? 3 : null})
    assert.equal(model.state.result.application.reason, null)
    assert.equal(model.state.result.account.membership_status, membership)
  })
}

for (const code of ['VALIDATION_ERROR','PLATFORM_ACCOUNT_LINKED','APPLICATION_VERSION_CONFLICT','APPLICATION_PENDING','DATABASE_BUSY','CSRF_INVALID']) {
  test(`确定拒绝${code}保留普通输入，不自动重提`, async () => {
    let writes = 0
    const { model } = setup((url, options) => { if (options) { writes++; return fail(code) }; return Promise.resolve(snapshot('rejected')) })
    await model.load(); model.state.dirty = true
    model.state.draft.platform_account = '人工补正账号'; model.state.draft.research_group = '人工组'
    assert.equal(await model.submit(), false)
    assert.equal(writes, 1); assert.equal(model.state.uncertain, false)
    assert.equal(model.state.draft.platform_account, '人工补正账号')
    assert.equal(model.state.result.application.reason, '补正原因')
  })
}

for (const code of ['NETWORK_UNKNOWN','INVALID_RESPONSE','INTERNAL_ERROR']) {
  test(`结果不明${code}阻止重提，手动GET核对保存结果`, async () => {
    let writes = 0, committed = false
    const { model } = setup((url,options) => { if (options) { writes++; committed = true; return fail(code) }; return Promise.resolve(snapshot(committed ? 'pending' : null)) })
    await model.load(); model.state.draft.platform_account = 'X'; model.state.draft.research_group = '组'
    await model.submit()
    assert.equal(model.state.uncertain, true); assert.equal(model.state.result, null)
    assert.equal(await model.submit(), false); assert.equal(writes, 1)
    assert.equal(await model.retry(), true)
    assert.equal(writes,1); assert.equal(model.state.result.application.status,'pending')
    assert.equal(model.state.uncertain,false)
  })
}

test('核实前清申请/原因；旧读取晚响应不回填，换账号不沿用本人草稿', async () => {
  const gate=deferred(); let held=false
  const { auth,model }=setup(() => held ? gate.promise : Promise.resolve(snapshot('rejected')))
  await model.load(); model.state.draft.platform_account='私密草稿'; model.state.dirty=true
  held=true; const old=model.load()
  auth.state.status='checking'; model.conceal()
  assert.equal(model.state.result,null)
  gate.resolve(snapshot('rejected')); await old
  assert.equal(model.state.result,null)
  auth.state.status='authenticated'; auth.state.account={account_id:2,membership_status:'none'}
  held=false
  // 返回账号错误也不能展示。
  await model.load(); assert.equal(model.state.result,null); assert.equal(model.state.draft.platform_account,'')
})

test('提交前核实发现active不得POST，也不能把管理员改为member', async () => {
  let writes=0
  const { auth,model }=setup((url,o) => { if (o) writes++; return Promise.resolve(snapshot()) })
  await model.load(); model.state.draft.platform_account='X';model.state.draft.research_group='组'
  auth.check=async()=>{auth.state.account.membership_status='active';return true}
  assert.equal(await model.submit(),false);assert.equal(writes,0)
})

test('POST在途挂起：旧结果丢弃，busy可收口且可手动核对，不重放', async () => {
  const gate=deferred();let writes=0
  const { auth,model }=setup((url,o)=>{if(o){writes++;return gate.promise}return Promise.resolve(snapshot(writes?'pending':null))})
  await model.load();model.state.draft.platform_account='X';model.state.draft.research_group='组'
  const pending=model.submit();await Promise.resolve()
  auth.state.status='checking';model.conceal()
  auth.state.status='authenticated'
  gate.resolve(snapshot('pending'));await pending
  assert.equal(model.state.busy,false);assert.equal(model.state.result,null);assert.equal(model.state.uncertain,true)
  await model.retry();assert.equal(model.state.result.application.status,'pending');assert.equal(writes,1)
})

test('提交核实期间更换本人账号：不POST旧草稿，收口读取新本人，不留空白卡片', async () => {
  let writes=0, switched=false
  const { auth,model }=setup((url,o)=>{if(o)writes++;return Promise.resolve(snapshot(null,'none',switched?2:1))})
  await model.load();model.state.draft.platform_account='旧本人草稿';model.state.draft.research_group='旧本人组'
  auth.check=async()=>{switched=true;auth.state.account={account_id:2,membership_status:'none'};model.conceal();return true}
  await model.submit()
  assert.equal(writes,0);assert.equal(model.state.owner,2);assert.equal(model.state.status,'ready')
  assert.equal(model.state.draft.platform_account,'')
})

for (const [status, membership] of [['approved', 'active'], ['rejected', 'none'], ['approved', 'revoked']]) {
  test(`S13-REVIEW-001 同页pending→${status}/${membership}清上轮成功提示，当前结果保持`, async () => {
    let current = snapshot()
    const { auth, model } = setup((url, options) => {
      if (options) current = snapshot('pending')
      return Promise.resolve(current)
    })
    await model.load()
    model.state.draft.platform_account = 'X'; model.state.draft.research_group = '组'
    assert.equal(await model.submit(), true)
    assert.match(model.state.notice, /本人申请已保存.*尚未授予成员资格/)
    current = snapshot(status, membership)
    current.application.version = 4
    // 复现App的同组件生命周期：身份重新核实→读取新申请，组件不卸载。
    auth.state.status = 'checking'; model.conceal()
    auth.state.status = 'authenticated'; auth.state.account = current.account
    await model.load()
    assert.equal(model.state.result.account.membership_status, membership)
    assert.equal(model.state.result.application.status, status)
    assert.equal(model.state.notice, '', '旧pending成功提示不能跟随当前结果显示')
    assert.equal(model.state.result.application.reason, status === 'rejected' ? '补正原因' : null)
  })
}

test('重新读取期间及失败后旧成功提示失效，保留普通草稿与可重试错误', async () => {
  const held = deferred(); let readingAgain = false
  const { model } = setup((url, options) => readingAgain ? held.promise : Promise.resolve(snapshot(options ? 'pending' : null)))
  await model.load(); model.state.draft.platform_account = 'X'; model.state.draft.research_group = '组'
  await model.submit(); assert.match(model.state.notice, /本人申请已保存/)
  model.state.draft.platform_account = '普通输入'; model.state.dirty = true
  readingAgain = true
  const read = model.load()
  assert.equal(model.state.notice, '', '加载期间不先展示未经本轮核实的操作结果')
  held.resolve(Promise.reject(new ApiError('受控读取失败', 'DATABASE_UNAVAILABLE')))
  await read
  assert.equal(model.state.status, 'error'); assert.match(model.state.error, /未能读取/)
  assert.equal(model.state.notice, ''); assert.equal(model.state.draft.platform_account, '普通输入')
})

test('未知提交→GET核对提示可见，再读取新未通过结果清旧核对提示；不重放POST', async () => {
  let current = snapshot(), writes = 0
  const { model } = setup((url, options) => {
    if (options) { writes++; current = snapshot('pending'); return fail('NETWORK_UNKNOWN') }
    return Promise.resolve(current)
  })
  await model.load(); model.state.draft.platform_account = 'X'; model.state.draft.research_group = '组'
  await model.submit(); assert.equal(model.state.uncertain, true)
  await model.retry()
  assert.match(model.state.notice, /已核对当前保存内容/)
  assert.equal(model.state.uncertain, false)
  current = snapshot('rejected'); current.application.version = 4
  await model.load()
  assert.equal(model.state.notice, '')
  assert.equal(model.state.result.application.reason, '补正原因')
  assert.equal(writes, 1)
})

test('重新读取保持确定拒绝错误/字段与普通补正输入，下一次成功提交显示新成功反馈', async () => {
  let accepted = false, current = snapshot('rejected')
  const { model } = setup((url, options) => {
    if (options && !accepted) return Promise.reject(new ApiError('请核对平台关联', 'PLATFORM_ACCOUNT_LINKED', null, { platform_account: '请联系管理员核对' }))
    if (options) current = snapshot('pending')
    return Promise.resolve(current)
  })
  await model.load(); model.state.draft.platform_account = '新草稿'; model.state.draft.research_group = '新组'; model.state.dirty = true
  await model.submit(); await model.load({ keepFeedback: true })
  assert.equal(model.state.error, '请核对平台关联')
  assert.equal(model.state.fields.platform_account, '请联系管理员核对')
  assert.equal(model.state.draft.platform_account, '新草稿')
  accepted = true; assert.equal(await model.submit(), true)
  assert.match(model.state.notice, /本人申请已保存/)
  assert.equal(model.state.error, ''); assert.deepEqual(model.state.fields, {})
})

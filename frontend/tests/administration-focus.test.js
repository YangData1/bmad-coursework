import test from 'node:test'
import assert from 'node:assert/strict'
import { createActionFocus } from '../src/action-focus.js'
import { createAdministration, administratorsPath } from '../src/administration.js'
import { createAuth } from '../src/auth.js'

const gate = () => { let resolve; const promise = new Promise(r => { resolve = r }); return { promise, resolve } }
function environment(options = {}) {
  const doc = new EventTarget(), win = new EventTarget()
  const element = id => ({ id, isConnected: true, calls: 0, focus() { doc.activeElement = this; this.calls++ } })
  doc.body = element('body'); doc.documentElement = element('html')
  const origin = element('origin'), feedback = element('feedback'), other = element('other')
  doc.activeElement = origin
  const focus = createActionFocus({ document: doc, window: win, afterRender: async () => {}, allowed: () => true,
    captureContext: () => () => true, ...options })
  return { doc, win, origin, feedback, other, focus }
}

for (const result of [true, false]) {
  test(`当前操作结果${result}仍可定位；不能用返回布尔值屏蔽当前错误`, async () => {
    const e = environment(); assert.equal(await e.focus.run(async () => result, () => e.feedback), true)
    assert.equal(e.doc.activeElement, e.feedback); e.focus.dispose()
  })
}
for (const name of ['focus', 'pageshow', 'pagehide', 'visibilitychange']) {
  test(`等待期间${name}生命周期使旧收尾失效`, async () => {
    const e = environment(), pending = gate(), run = e.focus.run(() => pending.promise, () => e.feedback)
    ;(name === 'visibilitychange' ? e.doc : e.win).dispatchEvent(new Event(name))
    e.other.focus(); pending.resolve(false)
    assert.equal(await run, false); assert.equal(e.doc.activeElement, e.other); assert.equal(e.feedback.calls, 0); e.focus.dispose()
  })
}
for (const name of ['keydown', 'pointerdown']) {
  test(`后续${name}即使未移动焦点也禁止旧收尾`, async () => {
    const e = environment(), pending = gate(), run = e.focus.run(() => pending.promise, () => e.feedback)
    e.doc.dispatchEvent(new Event(name)); pending.resolve(true)
    assert.equal(await run, false); assert.equal(e.doc.activeElement, e.origin); e.focus.dispose()
  })
}
test('后续显式.focus到其他控件，无事件计数也不抢焦点', async () => {
  const e = environment(), pending = gate(), run = e.focus.run(() => pending.promise, () => e.feedback)
  e.other.focus(); pending.resolve(true); assert.equal(await run, false); assert.equal(e.doc.activeElement, e.other); e.focus.dispose()
})
test('模型当前操作/已核对身份代次任一无效，都不能定位', async () => {
  let current = true
  const e = environment({ captureContext: () => () => current }), pending = gate()
  const run = e.focus.run(() => pending.promise, () => e.feedback); current = false; pending.resolve(false)
  assert.equal(await run, false); assert.equal(e.feedback.calls, 0); e.focus.dispose()
})
test('检查必须在DOM渲染后重新执行，渲染间隙用户活动不能漏过', async () => {
  const render = gate(), e = environment({ afterRender: () => render.promise })
  const run = e.focus.run(async () => true, () => e.feedback); await Promise.resolve()
  e.doc.dispatchEvent(new Event('keydown')); render.resolve()
  assert.equal(await run, false); assert.equal(e.feedback.calls, 0); e.focus.dispose()
})
test('身份恢复等待期间新意图不被吞掉，许可读取继续但不移动焦点', async () => {
  const e = environment(), check = gate(); let actions = 0
  const run = e.focus.run(() => { actions++; return true }, () => e.feedback, { prepare: () => check.promise })
  e.doc.dispatchEvent(new Event('pointerdown')); check.resolve(true)
  assert.equal(await run, false); assert.equal(actions, 1); assert.equal(e.feedback.calls, 0); e.focus.dispose()
})
test('当前身份恢复与body失焦可定位当前反馈；取消已恢复到触发控件也保持', async () => {
  const e = environment()
  assert.equal(await e.focus.run(() => { e.doc.activeElement = e.doc.body; return false }, () => e.feedback,
    { prepare: async () => true }), true)
  assert.equal(e.doc.activeElement, e.feedback)
  assert.equal(await e.focus.run(() => { e.origin.focus() }, () => e.origin), true)
  assert.equal(e.doc.activeElement, e.origin); e.focus.dispose()
})
test('旧finally不干扰新操作；卸载后不定位', async () => {
  const e = environment(), pending = gate(), old = e.focus.run(() => pending.promise, () => e.other)
  await e.focus.run(async () => true, () => e.feedback); pending.resolve(true)
  assert.equal(await old, false); assert.equal(e.doc.activeElement, e.feedback)
  const next = gate(), unloaded = e.focus.run(() => next.promise, () => e.other)
  e.focus.dispose(); next.resolve(true); assert.equal(await unloaded, false)
})

test('真实createAuth自身预核对允许当前焦点，外部重核和新模型操作拒绝旧上下文', async () => {
  const identity = { account: { account_id: 1 }, permissions: { head: true } }
  const auth = createAuth(async () => identity, () => {}); await auth.check()
  const target = { account_id: 2, login_name: '虚构', membership_status: 'active', management_role: 'member', role: 'member', revocation_seq: 0, demotion_seq: 0 }
  const model = createAdministration(auth, async path => path === administratorsPath ? { members: [target], head: { account_id: 1, version: 1 } } : { target, head: { account_id: 1, version: 1 } })
  const selecting = model.select(2), current = model.captureOperation()
  assert.equal(await selecting, true); assert.equal(current(), true)
  await auth.check(); assert.equal(current(), false)
  await model.load(); const latest = model.captureOperation(); assert.equal(latest(), true)
  model.dispose(); assert.equal(latest(), false)
})

import { reactive } from 'vue'

// 只在本次页面运行中保留给原操作者的结果文字，不存候选资料或历史。
export const headTransferResult = reactive({ accountId: null, kind: '', message: '' })
let destinationFocus = null
function releaseFocus() {
  destinationFocus?.cleanup()
  destinationFocus = null
}
export function clearHeadTransferResult() {
  releaseFocus()
  Object.assign(headTransferResult, { accountId: null, kind: '', message: '' })
}
// 明确确认后的焦点可以交给许可P09；后续用户活动/生命周期变化会取消它。
export function beginHeadTransferFocus(doc, win, accountId) {
  releaseFocus()
  const origin = doc.activeElement
  const ticket = { doc, accountId, active: true, origin }
  const events = [[doc,'keydown',true],[doc,'pointerdown',true],[doc,'visibilitychange',false],
    [win,'focus',false],[win,'pagehide',false],[win,'pageshow',false]]
  function invalidate() { ticket.active = false; ticket.cleanup() }
  ticket.cleanup = () => { for (const [target,name,capture] of events) target.removeEventListener(name,invalidate,capture) }
  for (const [target,name,capture] of events) target.addEventListener(name,invalidate,capture)
  destinationFocus = ticket
  return { cancel() { if (destinationFocus === ticket) releaseFocus() } }
}
export function focusHeadTransferResult(accountId) {
  const ticket = destinationFocus
  releaseFocus()
  if (!ticket?.active || ticket.accountId !== accountId || headTransferResult.accountId !== accountId) return false
  const doc = ticket.doc, active = doc.activeElement
  if (active && active !== ticket.origin && active !== doc.body && active !== doc.documentElement) return false
  const target = doc.getElementById('head-transfer-result-close')
  if (!target?.isConnected) return false
  target.focus()
  return true
}
export function reportHeadTransfer(kind, accountId) {
  Object.assign(headTransferResult, { accountId, kind, message: kind === 'saved'
    ? '已移交唯一主管理员职责。你仍是普通管理员，原登录、成员资格、资料和本人登记保留；不能单方撤回。'
    : '暂未确认交接结果。请核对本人当前身份及许可功能；当前身份不能证明某次未确认请求的经过，不会自动重放交接。' })
}

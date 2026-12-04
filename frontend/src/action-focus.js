// 页面异步收尾只定位仍属于当前操作、身份上下文和用户意图的反馈。
export function createActionFocus({ document: doc, window: win, afterRender, allowed, captureContext }) {
  let operation = 0, lifecycle = 0, activity = 0, disposed = false
  const invalidate = () => { lifecycle++ }
  const userActivity = () => { activity++ }
  const lifecycleEvents = ['focus', 'pagehide', 'pageshow']
  for (const name of lifecycleEvents) win.addEventListener(name, invalidate)
  doc.addEventListener('visibilitychange', invalidate)
  for (const name of ['keydown', 'pointerdown']) doc.addEventListener(name, userActivity, true)

  async function run(action, findTarget, { prepare } = {}) {
    const run = ++operation, generation = lifecycle, intent = activity, origin = doc.activeElement
    const currentIntent = () => !disposed && run === operation && generation === lifecycle && intent === activity
    // 恢复身份也属于这次用户动作；等待期间的新活动不能被恢复后的动作吞掉。
    if (prepare && !(await prepare())) return false
    // 用户只移动焦点时仍完成许可的读取；只取消过时页面/操作，不用焦点保护阻断数据恢复。
    if (disposed || run !== operation || generation !== lifecycle) return false
    const pending = action()
    // action同步启动模型操作及其身份核对后再捕获；不能把自己的核对当成外部切回。
    const currentContext = captureContext()
    await pending
    await afterRender()
    if (!currentIntent() || !currentContext() || !allowed()) return false
    const target = findTarget(), active = doc.activeElement
    if (!target?.isConnected) return false
    // 即便没有键盘/指针事件，后续显式.focus()到其他控件也表达新的定位意图。
    if (active && active !== origin && active !== target && active !== doc.body && active !== doc.documentElement) return false
    target.focus()
    return true
  }
  function dispose() {
    disposed = true; ++operation
    for (const name of lifecycleEvents) win.removeEventListener(name, invalidate)
    doc.removeEventListener('visibilitychange', invalidate)
    for (const name of ['keydown', 'pointerdown']) doc.removeEventListener(name, userActivity, true)
  }
  return { run, dispose }
}

// 仅供隔离人工检查：不构造授权结果、不发送登记、不重放请求。
(() => {
  if (!/^http:\/\/127\.0\.0\.1:\d+$/.test(location.origin)) throw Error('仅限本机隔离应用')
  if (window.usageManualGate) throw Error('已有辅助闸门；请先完成或刷新页面')
  const original = window.fetch
  const state = { mode: 'idle', phase: 'idle', contexts: 0, registrationPosts: 0, loginPosts: 0, trace: [] }
  let release, active = false
  const panel = document.createElement('section')
  panel.id = 'usage-manual-gate'
  panel.style.cssText = 'position:fixed;right:12px;bottom:12px;z-index:10000;max-width:360px;padding:12px;background:#fff9dd;border:2px solid #936000;color:#222;font:14px/1.5 sans-serif;box-shadow:0 2px 12px #777'
  const title = document.createElement('strong'); title.textContent = '隔离检查辅助（非产品功能）'
  const message = document.createElement('p')
  const button = document.createElement('button'); button.textContent = '释放旧响应（辅助）'; button.disabled = true
  panel.append(title, message, button); document.body.append(panel)
  function report(phase, text) {
    state.phase = phase; state.trace.push({ phase, observedAt: new Date().toISOString() })
    message.textContent = text; button.disabled = !release
  }
  function readyWhen(predicate, callback) {
    const observer = new MutationObserver(check)
    const timer = setTimeout(() => { observer.disconnect(); report('condition-timeout', '等待指定页面状态超时；停止检查并反馈，勿重复提交。') }, 15000)
    function check() { if (predicate()) { observer.disconnect(); clearTimeout(timer); callback() } }
    observer.observe(document.getElementById('app'), { subtree: true, childList: true, attributes: true, characterData: true }); check()
  }
  function releaseHeld() {
    if (!release || !['newer-context-ready', 'notice-held'].includes(state.phase)) return
    const resolve = release; release = null; button.disabled = true
    report('released', '已释放真实旧响应；请观察产品页面，不要重复提交。'); resolve()
    if (state.mode === 'overlap') readyWhen(() => document.getElementById('app').innerText.includes('本次读取已被新的身份核实打断'), () => report('retry-visible', '已出现产品重试提示；请亲自点击“重试核对已保存结果”。'))
    else readyWhen(() => !document.querySelector('dialog[open]') && !!document.getElementById('identifier') && !document.querySelector('fieldset')?.disabled,
      () => report('notice-ready', '弹窗已关闭且登录表单可用；现在才可重新输入虚构账号登录。'))
  }
  button.addEventListener('click', releaseHeld)
  document.addEventListener('keydown', event => {
    if (event.ctrlKey && event.altKey && event.code === 'KeyR') { event.preventDefault(); event.stopImmediatePropagation(); releaseHeld() }
  }, true)
  document.addEventListener('click', event => {
    if (state.mode === 'overlap' && state.phase === 'armed' && event.target.closest('button')?.textContent.trim() === '核对已保存结果') {
      active = true; report('started', '正在等待本次核对的第一个真实身份响应。')
    }
  }, true)
  window.fetch = async (...args) => {
    const route = typeof args[0] === 'string' ? args[0] : args[0].url
    const method = (args[1]?.method || 'GET').toUpperCase()
    if (method === 'POST' && /\/api\/servers\/\d+\/registrations$/.test(route)) state.registrationPosts++
    if (method === 'POST' && route === '/api/auth/login') state.loginPosts++
    const counted = active && state.mode === 'overlap' && route === '/api/auth/context'
    const contextNumber = counted ? ++state.contexts : 0
    const response = await original(...args)
    if (contextNumber === 1) {
      if (!response.ok) throw Error('核实未成功，停止辅助检查')
      const held = new Promise(resolve => { release = resolve })
      report('old-context-held', '已暂存第一个真实响应，正在触发另一轮真实身份核实。')
      window.dispatchEvent(new Event('focus'))
      readyWhen(() => state.contexts >= 2 && document.querySelector('#app .nav-identity')?.textContent.includes('Review_甲'),
        () => report('newer-context-ready', '较新身份核实已完成。点击下面辅助释放按钮，再观察产品提示。'))
      await held
    }
    if (state.mode === 'notice' && route === '/api/auth/logout' && method === 'POST') {
      if (!response.ok) throw Error('真实退出未成功，停止辅助检查')
      await new Promise(resolve => { release = resolve; report('notice-held', '真实退出响应暂存中；登录应不可用。按 Ctrl+Alt+R 释放响应。') })
    }
    return response
  }
  window.usageManualGate = {
    armOverlap() {
      if (state.mode !== 'idle') throw Error('请勿重复准备')
      if (!document.querySelector('#app .nav-identity')?.textContent.includes('Review_甲') || !document.querySelector('.saved-registration')) throw Error('先用虚构甲打开已保存登记详情')
      state.mode = 'overlap'; report('armed', '准备就绪。请点击产品原有的“核对已保存结果”。')
    },
    armNotice() {
      if (release) throw Error('先结束当前响应闸门')
      active = false; state.mode = 'notice'; report('notice-armed', '已准备提醒确认闸门；出现真实身份提醒后按产品按钮确认。')
    },
    status() {
      const saved = document.querySelector('.saved-registration')?.innerText || null
      return { ...state, trace: [...state.trace], path: location.pathname, saved,
        dialogOpen: !!document.querySelector('dialog[open]'), loginDisabled: document.querySelector('fieldset')?.disabled ?? null }
    },
  }
})()

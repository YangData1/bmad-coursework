// 仅供A在故事1.9隔离页面手工安装；不发请求、不读请求体或响应正文、不保存秘密。
// 安装后只丢弃下一次指定步骤的成功响应；刷新页面即可清除。
(() => {
  if (location.origin !== 'http://127.0.0.1:8019' || location.pathname !== '/password-reset') {
    throw new Error('请先打开本故事8019端口的找回密码页面。');
  }
  if (window.s19Fault) throw new Error('已安装；需要重新开始时先刷新页面。');
  const nativeFetch = window.fetch.bind(window);
  const prefix = '/api/auth/password-reset/';
  const counts = { verify: 0, complete: 0, dropped: 0 };
  let armed = 'verify';
  window.fetch = async (...args) => {
    const input = args[0];
    const url = new URL(typeof input === 'string' ? input : input.url || String(input), location.href);
    const method = String(args[1]?.method || input?.method || 'GET').toUpperCase();
    const stage = url.origin === location.origin && method === 'POST'
      ? ['verify', 'complete'].find(value => url.pathname === prefix + value) : undefined;
    if (stage) counts[stage]++;
    const response = await nativeFetch(...args);
    if (stage && stage === armed && response.ok) {
      armed = '';
      counts.dropped++;
      if (response.body) await response.body.cancel().catch(() => {});
      throw new TypeError('故事1.9人工模拟：成功响应未交给页面。');
    }
    return response;
  };
  window.s19Fault = Object.freeze({
    arm(stage) {
      if (!['verify', 'complete'].includes(stage)) throw new Error('只能指定verify或complete。');
      armed = stage;
      return '下一次' + stage + '成功响应将被丢弃一次。';
    },
    status() { return { ...counts, armed }; },
    restore() {
      window.fetch = nativeFetch;
      delete window.s19Fault;
      return '已恢复此页正常请求。';
    },
  });
  return '已准备：只丢弃下一次成功的邮箱验证响应。';
})();

"""评审专用复现：只用test临时库/MockSMTP，不修改应用。每次拒绝覆盖。"""

from pathlib import Path
import hashlib
import json
import os
import shutil
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'scripts'))
from verify_runtime import free_port, run, server, wait_url

destination = Path(__file__).parent / 'context-return-retest-01'
destination.mkdir(exist_ok=False)
source = ROOT / 'scripts/verify_auth_edge.mjs'
# 复用已经审阅的CDP/键盘辅助函数；以下单独定义本轮时序，不执行原自检主程序。
helper = source.read_text(encoding='utf-8').split('let a,b\n')[0]
probe = r'''
let a
try {
  a = await open()
  const version = await a.call('Browser.getVersion')
  await a.readyLogin()
  await a.evaluate(`window.nativeFetch=window.fetch;window.afterLogin=false;window.contextHeld=false;window.contextDelivered=false;window.loginPosts=0;
    window.fetch=async (...args)=>{
      const r=await window.nativeFetch(...args);
      if(args[0]==='/api/auth/login'){window.loginPosts++;window.afterLogin=true}
      else if(args[0]==='/api/auth/context'&&window.afterLogin){
        window.afterLogin=false;window.contextHeld=true;
        await new Promise(resolve=>window.releaseContext=resolve);window.contextDelivered=true
      }
      return r
    }`)
  await a.fill('identifier','Login_甲')
  await a.fill('password','FictionalAuth_甲')
  await a.key('Enter','Enter',13)
  await until(()=>a.evaluate('window.contextHeld'))
  // 明确模拟pagehide/pageshow生命周期；HTTP、Cookie、页面、键盘均为真实Edge执行。
  await a.evaluate("window.dispatchEvent(new Event('pagehide'));window.dispatchEvent(new Event('pageshow'))")
  await a.evaluate('window.releaseContext()')
  await until(()=>a.evaluate('window.contextDelivered'))
  await pause(700)
  const page = await a.evaluate(`({path:location.pathname,text:document.querySelector('main').innerText,
    disabled:document.querySelector('fieldset')?.disabled,
    retry:[...document.querySelectorAll('button')].some(b=>b.textContent.includes('核对当前登录状态')),
    personal:!!document.querySelector('[data-account=email]'),password:document.getElementById('password')?.value,
    mask:document.documentElement.classList.contains('identity-unverified'),loginPosts:window.loginPosts})`)
  const server = await a.evaluate("(async()=>{const r=await window.nativeFetch('/api/auth/context');return {status:r.status,cache:r.headers.get('Cache-Control')}})()")
  const reproduced = page.path==='/login' && page.disabled && !page.retry && !page.personal && server.status===200 && page.loginPosts===1
  await a.screenshot('stuck-login')
  expect(reproduced,'未复现预期时序，不能据此记录产品缺陷')
  await writeFile(path.join(output,'result.json'),JSON.stringify({version,reproduced,page,server,
    interpretation:'登录POST和context成功；context返回应用前pagehide/pageshow；busy结束但checking未退出，表单禁用且无重试入口。',
    isolation:'verify_auth_runtime --worker：真实注册API准备两个虚构none/member账号；临时库/MockSMTP/CSRF。',
    simulation:'仅延迟context交给应用并派发生命周期事件；不是A人工切换标签验收。',humanAcceptance:null},null,2))
  console.log(JSON.stringify({reproduced,page,server},null,2))
} finally { if(a) await a.close() }
'''
script = destination / 'probe.mjs'
script.write_text(helper + probe, encoding='utf-8')
(destination / 'helper-provenance.json').write_text(json.dumps({
    'source': 'scripts/verify_auth_edge.mjs',
    'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
    'helper_end': 'let a,b',
}, indent=2), encoding='utf-8')
env = {k: v for k, v in os.environ.items()
       if not k.startswith('SMTP_') and k not in {'APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY'}}
env['PYTHONIOENCODING'] = 'utf-8'
port = free_port()
with server([sys.executable, str(ROOT / 'scripts/verify_auth_runtime.py'), '--worker', '--port', str(port)],
            ROOT, env, destination / 'waitress.log'):
    base = f'http://127.0.0.1:{port}'
    wait_url(base + '/api/system/status')
    run([shutil.which('node'), str(script), base, str(destination)], ROOT, env, destination, 'probe')
print((destination / 'result.json').read_text(encoding='utf-8'))

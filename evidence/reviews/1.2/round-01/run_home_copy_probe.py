"""核对本次登录交付后首页的实际提示；仅使用隔离worker。"""
from pathlib import Path
import os
import shutil
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'scripts'))
from verify_runtime import free_port, run, server, wait_url

destination = Path(__file__).parent / 'home-copy-first'
destination.mkdir(exist_ok=False)
helper = (ROOT / 'scripts/verify_auth_edge.mjs').read_text(encoding='utf-8').split('let a,b\n')[0]
body = r'''
let a
try {
  a=await open()
  await a.readyLogin()
  await a.call('Page.navigate',{url:base+'/'})
  await until(()=>a.evaluate("document.body.innerText.includes('应用基础已连接')"))
  const page=await a.evaluate("({path:location.pathname,text:document.querySelector('main').innerText,loginLink:!!document.querySelector('a[href=\"/login\"]')})")
  expect(page.text.includes('密码登录尚未交付')&&page.loginLink,'未观察到待核对的文案')
  await a.screenshot('home')
  await writeFile(path.join(output,'result.json'),JSON.stringify({page,version:await a.call('Browser.getVersion'),
    interpretation:'本次已交付登录且导航提供登录入口，首页仍无条件宣称密码登录尚未交付。',humanAcceptance:null},null,2))
  console.log(JSON.stringify(page,null,2))
} finally {if(a)await a.close()}
'''
script=destination/'probe.mjs'
script.write_text(helper+body,encoding='utf-8')
env={k:v for k,v in os.environ.items() if not k.startswith('SMTP_') and k not in {'APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY'}}
env['PYTHONIOENCODING']='utf-8'
port=free_port()
with server([sys.executable,str(ROOT/'scripts/verify_auth_runtime.py'),'--worker','--port',str(port)],ROOT,env,destination/'waitress.log'):
    base=f'http://127.0.0.1:{port}'
    wait_url(base+'/api/system/status')
    run([shutil.which('node'),str(script),base,str(destination)],ROOT,env,destination,'probe')
print((destination/'result.json').read_text(encoding='utf-8'))

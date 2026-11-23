"""S12-REVIEW-001/002回归：隔离Edge控制POST后context在途时切走/切回。"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import time

from verify_runtime import ROOT, free_port, run, server, wait_url


PROBE = r'''
let a
const checks=[]
try {
  a=await open()
  const version=await a.call('Browser.getVersion')
  const beforeMode=process.argv.includes('--expect-before')
  const variants=beforeMode ? ['success'] : ['success','unknown-login','unknown-logout','fresh-failure','twice-suspended']
  for (const variant of variants) {
    await a.call('Page.navigate',{url:base+'/login'})
    await a.readyLogin()
    if(variant==='unknown-logout') await a.login('Login_甲')
    await a.evaluate(`window.nativeFetch=window.fetch;window.contextHeld=false;window.contextDelivered=false;
      window.holdNext=false;window.contexts=0;window.loginPosts=0;window.logoutPosts=0;window.secondHeld=false;
      window.variant=${JSON.stringify(variant)};
      window.fetch=async (...args)=>{
        const r=await window.nativeFetch(...args);
        const kind=args[0]==='/api/auth/login'?'login':args[0]==='/api/auth/logout'?'logout':null;
        if(kind){window[kind+'Posts']++;window.holdNext=true;
          if(window.variant==='unknown-'+kind)throw new TypeError('fixture withheld response')}
        if(args[0]==='/api/auth/context'){
          window.contexts++;
          if(window.holdNext){window.holdNext=false;window.contextHeld=true;
            await new Promise(resolve=>window.releaseContext=resolve);window.contextDelivered=true}
          else if(window.contexts===2 && window.variant==='fresh-failure')throw new TypeError('fixture context unavailable');
          else if(window.contexts===2 && window.variant==='twice-suspended'){
            window.secondHeld=true;await new Promise(resolve=>window.releaseSecond=resolve)}
        }
        return r
      }`)
    if(variant==='unknown-logout') {
      await a.evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='退出登录').focus()")
    } else {
      await a.fill('identifier','Login_甲');await a.fill('password','FictionalAuth_甲')
    }
    await a.key('Enter','Enter',13)
    await until(()=>a.evaluate('window.contextHeld'))
    // 与首轮评审一致：POST已经真实完成，后续context已到浏览器但尚未交给应用。
    await a.evaluate("window.dispatchEvent(new Event('pagehide'));window.dispatchEvent(new Event('pageshow'))")
    const during=await a.evaluate("({personal:!!document.querySelector('[data-account=email]'),mask:document.documentElement.classList.contains('identity-unverified'),password:document.getElementById('password')?.value||''})")
    expect(!during.personal && during.mask && during.password==='','核实前展示旧内容或未清密码')
    await a.evaluate('window.releaseContext()')
    await until(()=>a.evaluate('window.contextDelivered'))
    if(beforeMode) {
      await pause(700)
      const page=await a.evaluate("({path:location.pathname,disabled:document.querySelector('fieldset')?.disabled,retry:[...document.querySelectorAll('button')].some(b=>b.textContent.includes('核对当前登录状态')),personal:!!document.querySelector('[data-account=email]'),mask:document.documentElement.classList.contains('identity-unverified'),loginPosts:window.loginPosts,contexts:window.contexts})")
      const server=await a.evaluate("(async()=>{const r=await window.nativeFetch('/api/auth/context');return {status:r.status,cache:r.headers.get('Cache-Control')}})()")
      expect(page.path==='/login'&&page.disabled&&!page.retry&&!page.personal&&page.mask&&page.loginPosts===1&&server.status===200,'未复现首轮P2')
      await a.screenshot('before-stuck-login')
      checks.push({variant,reproduced:true,during,page,server})
      break
    }
    if(variant==='twice-suspended') {
      await until(()=>a.evaluate('window.secondHeld'))
      await a.evaluate("window.dispatchEvent(new Event('pagehide'));window.dispatchEvent(new Event('pageshow'));window.releaseSecond()")
    }
    if(['fresh-failure','twice-suspended'].includes(variant)) {
      await until(()=>a.evaluate("[...document.querySelectorAll('button')].some(b=>b.textContent.includes('核对当前登录状态')&&!b.disabled)"))
      const failed=await a.evaluate("({personal:!!document.querySelector('[data-account=email]'),text:document.querySelector('main').innerText,mask:document.documentElement.classList.contains('identity-unverified'),loginPosts:window.loginPosts,contexts:window.contexts})")
      expect(!failed.personal&&!failed.mask&&failed.loginPosts===1,'失败无恢复入口或泄露本人内容')
      await a.screenshot(variant+'-retry')
      await a.evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent.includes('核对当前登录状态')).focus()")
      await a.key('Enter','Enter',13)
    }
    if(variant==='unknown-logout') await a.readyLogin()
    else await until(()=>a.evaluate("location.pathname==='/account'&&!!document.querySelector('[data-account=email]')&&!document.documentElement.classList.contains('identity-unverified')"))
    const page=await a.evaluate("({path:location.pathname,login:document.querySelector('[data-account=login]')?.textContent,personal:!!document.querySelector('[data-account=email]'),mask:document.documentElement.classList.contains('identity-unverified'),loginPosts:window.loginPosts,logoutPosts:window.logoutPosts,contexts:window.contexts})")
    expect(!page.mask && (variant==='unknown-logout'?page.logoutPosts===1&&!page.personal:page.loginPosts===1&&page.login==='Login_甲'),'未收口或POST被重放')
    expect(page.contexts>=2,'没有废旧后重新核实')
    await a.screenshot(variant+'-recovered')
    checks.push({variant,during,page,recoveredWithoutRefresh:true})
    await a.evaluate('window.fetch=window.nativeFetch')
    if(variant!=='unknown-logout')await a.logout()
  }
  const homes=[]
  for(const route of ['/','/setup']) {
    await a.call('Page.navigate',{url:base+route})
    await until(()=>a.evaluate("document.body.innerText.includes('应用基础已连接')"))
    const text=await a.evaluate("document.querySelector('main').innerText")
    expect(beforeMode?text.includes('密码登录尚未交付'):!text.includes('密码登录尚未交付')&&text.includes('查看本人身份摘要并退出登录'),'首页能力提示不符')
    expect(text.includes('共享与管理功能保持关闭')&&text.includes(beforeMode?'尚未建立主管理员':'须停止准备模式并正常启动'),'bootstrap边界丢失')
    await a.screenshot(route==='/'?'home':'setup')
    homes.push({route,text})
  }
  await writeFile(path.join(output,'result.json'),JSON.stringify({version,checks,homes,
    expectedBefore:beforeMode,isolation:'test临时库/MockSMTP/真实注册API/CSRF，bootstrap本人范围；真实SMTP0次',
    simulation:'真实Edge/HTTP/Cookie/键盘；只延迟响应交给应用、模拟故障和pagehide/pageshow；非A人工切换验收',humanAcceptance:null},null,2))
  console.log(JSON.stringify({version,checks,homeCount:homes.length},null,2))
} catch(error) {
  if(a){await a.screenshot('failure');await writeFile(path.join(output,'failure.json'),JSON.stringify({error:error.message,page:await a.evaluate('({path:location.pathname,text:document.body.innerText})')},null,2))}
  throw error
} finally {if(a)await a.close()}
'''


def verify(destination, before):
    destination.mkdir(parents=True, exist_ok=False)
    source = ROOT/'scripts/verify_auth_edge.mjs'
    helper = source.read_text(encoding='utf-8').split('let a,b\n')[0]
    # 派生helper可从已提交源脚本重建；留本机，避免证据重复封存源码/测试口令。
    script = ROOT/'.analysis'/f'auth-context-{time.time_ns()}.mjs'
    script.write_text(helper+PROBE, encoding='utf-8')
    (destination/'helper-provenance.json').write_text(json.dumps(dict(
        source='scripts/verify_auth_edge.mjs',source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),helper_end='let a,b'),indent=2),encoding='utf-8')
    env = {k:v for k,v in os.environ.items() if not k.startswith('SMTP_') and k not in {'APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY'}}
    env['PYTHONIOENCODING']='utf-8'
    npm,node=shutil.which('npm.cmd' if os.name=='nt' else 'npm'),shutil.which('node')
    run([npm,'--prefix','frontend','run','build'],ROOT,env,destination,'build')
    port,vite_port=free_port(),free_port()
    with server([sys.executable,str(ROOT/'scripts/verify_auth_runtime.py'),'--worker','--port',str(port)],ROOT,env,destination/'waitress.log'):
        base=f'http://127.0.0.1:{port}'
        wait_url(base+'/api/system/status')
        paths=[('waitress',base)]
        command=[node,str(script),base,str(destination/'waitress')]
        if before: command.append('--expect-before')
        run(command,ROOT,env,destination,'edge-waitress')
        if not before:
            env['BACKEND_PORT']=str(port)
            with server([npm,'--prefix','frontend','run','dev','--','--port',str(vite_port)],ROOT,env,destination/'vite.log'):
                vite=f'http://127.0.0.1:{vite_port}'
                wait_url(vite)
                run([node,str(script),vite,str(destination/'vite')],ROOT,env,destination,'edge-vite')
    print('缺陷复现成功（非产品通过）' if before else '两运行路径context时序及首页修复回归通过')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True);parser.add_argument('--expect-before',action='store_true')
    args=parser.parse_args()
    verify(Path(args.output).resolve(),args.expect_before)

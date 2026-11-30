"""新增独立Edge反例：普通管理员失权后，真实已返回的管理资料晚响应不得回填。角色变化仅fixture。"""
from contextlib import closing
from datetime import datetime
import importlib.util
import json
from pathlib import Path
import sqlite3
import time

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('review_cdp',OUT/'edge-check.py')
e=importlib.util.module_from_spec(spec);spec.loader.exec_module(e)

def main():
    assert e.available(8041) and e.available(9241)
    private=json.loads((ROOT/'runtime/private-login.json').read_text(encoding='utf-8'))
    account=next(a['account_id'] for a in private['accounts'] if a['login_name']=='Lab_乙')
    report={'started_at':datetime.now().astimezone().isoformat(),'role_change':'受控runtime fixture；非3.1/3.2真实任命降级，不计未来联动通过','human_acceptance':None}
    owned=[];page=None;browser=None
    try:
        with closing(sqlite3.connect(ROOT/'runtime/baseline.sqlite3',autocommit=True)) as db:
            assert db.execute('SELECT membership_status,management_role FROM accounts WHERE id=?',(account,)).fetchone()==('active','member')
            db.execute("UPDATE accounts SET management_role='admin' WHERE id=?",(account,))
        owned.append(e.launch([str(ROOT/'.venv/Scripts/python.exe'),'-B','tools/lab_runtime.py','serve','--mode','demo','--port','8041'],OUT/'edge-late-backend.log'))
        e.wait_until(lambda:e.http_json('http://127.0.0.1:8041/api/system/status'),'本组服务')
        executable=Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe')
        if not executable.is_file():executable=Path('C:/Program Files/Microsoft/Edge/Application/msedge.exe')
        assert executable.is_file()
        owned.append(e.launch([str(executable),'--headless=new','--disable-gpu','--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run','--no-default-browser-check','--force-device-scale-factor=1','--window-size=1280,720','--user-data-dir='+str(ROOT/'runtime/review17-browser-late'),'--remote-debugging-port=9241','about:blank'],OUT/'edge-late-browser.log'))
        info=e.wait_until(lambda:e.http_json('http://127.0.0.1:9241/json/version'),'独立Edge')
        browser=e.CDP(info['webSocketDebuggerUrl']);report['browser_version']=browser.call('Browser.getVersion')
        ctx=browser.call('Target.createBrowserContext')['browserContextId']
        target=browser.call('Target.createTarget',{'url':'about:blank','browserContextId':ctx})['targetId']
        info=e.wait_until(lambda:next((r for r in e.http_json('http://127.0.0.1:9241/json/list') if r['id']==target),None),'独立上下文')
        page=e.CDP(info['webSocketDebuggerUrl']);page.call('Page.enable');page.call('Runtime.enable')
        e.login(page,'http://127.0.0.1:8041','Lab_乙',private['password'])
        e.open_management(page);e.choose(page,'Lab_甲')
        page.evaluate("window.reviewNative=fetch;window.reviewHeld=false;window.reviewRelease=null;window.fetch=async(...args)=>{const r=await window.reviewNative(...args);if(String(args[0])==='/api/management/members/profiles'&&!window.reviewHeld){window.reviewHeld=true;await new Promise(resolve=>window.reviewRelease=resolve)}return r};true")
        e.button(page,'核对最新资料列表及所选成员')
        page.wait('window.reviewHeld && !!window.reviewRelease','真实管理列表响应已到达但受控延后')
        with closing(sqlite3.connect(ROOT/'runtime/baseline.sqlite3',autocommit=True)) as db:
            db.execute("UPDATE accounts SET management_role='member',demotion_seq=demotion_seq+1 WHERE id=?",(account,))
        page.evaluate("window.dispatchEvent(new Event('pagehide'));window.dispatchEvent(new Event('pageshow'));true")
        page.wait("location.pathname==='/login' && !!document.querySelector('dialog[open]')",'失权登录提醒')
        page.evaluate('window.reviewRelease();true')
        # 下一次评估等待两个动画帧，确保Promise/Vue更新有机会回填。
        evidence=page.evaluate("new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve({path:location.pathname,profilePanel:!!document.querySelector('.profile-panel'),sensitiveProfile:!!document.querySelector('[data-profile]'),notice:document.querySelector('dialog')?.innerText,localStorageLength:localStorage.length,sessionStorageLength:sessionStorage.length}))))")
        assert evidence['path']=='/login' and not evidence['profilePanel'] and not evidence['sensitiveProfile']
        denied=e.api(page,'/api/management/members/profiles')
        assert denied['status']==403 and denied.get('data') is None and denied['cache']=='no-store'
        assert evidence['localStorageLength']==evidence['sessionStorageLength']==0
        e.screenshot(page,OUT/'edge-late-response.png','body')
        report.update({'result':'passed','held_real_response':True,'old_response_released_after_loss':True,'dom':evidence,'unauthorized_new_request':denied})
    except Exception as error:
        report.update({'result':'failed','failure':{'type':type(error).__name__,'message':str(error)}})
        raise
    finally:
        if page:page.close()
        if browser:
            try:browser.call('Browser.close')
            except (OSError,RuntimeError):pass
            browser.close()
        report['cleanup']=[e.stop(p) for p in reversed(owned)]
        report['ports_released']={str(port):e.wait_until(lambda port=port:e.available(port),'端口释放',10) for port in [8041,9241]}
        with closing(sqlite3.connect(ROOT/'runtime/baseline.sqlite3',autocommit=True)) as db:
            db.execute("UPDATE accounts SET management_role='member' WHERE id=?",(account,))
        report['finished_at']=datetime.now().astimezone().isoformat()
        (OUT/'edge-late-response-result.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({'result':report.get('result'),'ports_released':report['ports_released']},ensure_ascii=False))

if __name__=='__main__':main()

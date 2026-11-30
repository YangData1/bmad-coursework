import sys,json,sqlite3,secrets
from pathlib import Path
from contextlib import closing
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'tools'))
import integration_edge as e
out=root/'runtime/counterexample-edge';out.mkdir()
report={'fictional':True,'independent_counterexample':True,'steps':[],'cleanup':[]}
owned=[];pages=[];browser=None
assert all(e.available(p) for p in [8041,5041,5141,9241])
assert not (root/'runtime/counterexample.sqlite3').exists()
with closing(sqlite3.connect(root/'runtime/baseline.sqlite3')) as s,closing(sqlite3.connect(root/'runtime/counterexample.sqlite3')) as d:s.backup(d)
private=json.loads((root/'runtime/private-login.json').read_text(encoding='utf-8'))
try:
 owned.append(e.launch([str(root/'.venv/Scripts/python.exe'),'review-output/round-01/counterexample-server.py'],out/'backend.log'))
 e.wait_until(lambda:e.http_json('http://127.0.0.1:8041/api/system/status'),'server')
 executable=next(p for p in [Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'),Path('C:/Program Files/Microsoft/Edge/Application/msedge.exe')] if p.is_file())
 owned.append(e.launch([str(executable),'--headless=new','--disable-gpu','--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run','--no-default-browser-check','--user-data-dir='+str(out/'browser-profile'),'--remote-debugging-port=9241','about:blank'],out/'edge.log'))
 version=e.wait_until(lambda:e.http_json('http://127.0.0.1:9241/json/version'),'edge');browser=e.CDP(version['webSocketDebuggerUrl']);report['browser']=browser.call('Browser.getVersion')
 def page():
  context=browser.call('Target.createBrowserContext')['browserContextId'];target=browser.call('Target.createTarget',dict(url='about:blank',browserContextId=context))['targetId']
  info=e.wait_until(lambda:next((t for t in e.http_json('http://127.0.0.1:9241/json/list') if t['id']==target),None),'page')
  p=e.CDP(info['webSocketDebuggerUrl']);p.call('Page.enable');p.call('Runtime.enable');p.call('Emulation.setDeviceMetricsOverride',dict(width=1280,height=720,deviceScaleFactor=1,mobile=False));pages.append(p);return p
 head=page();e.login(head,'http://127.0.0.1:8041','Lab_主管',private['password']);e.open_management(head);e.choose(head,'Lab_甲')
 # 在另一独立匿名上下文走真实Mock找回，原管理页保持前台，不发送生命周期事件。
 reset=page();reset.call('Page.navigate',dict(url='http://127.0.0.1:8041/login'));reset.wait("!!document.querySelector('#identifier')",'reset page')
 flow=e.api(reset,'/api/auth/password-reset/start',{'email':private['accounts'][0]['email']});assert flow['status']==200
 deliveries=json.loads((root/'runtime/counterexample-inbox.json').read_text(encoding='utf-8'));code=deliveries[-1]['code']
 body={k:flow['data'][k] for k in ['flow_id','flow_token','generation','submission_version','email']};body['code']=code
 grant=e.api(reset,'/api/auth/password-reset/verify',body);assert grant['status']==200
 done=e.api(reset,'/api/auth/password-reset/complete',{'reset_grant':grant['data']['reset_grant'],'password':secrets.token_urlsafe(24)});assert done['status']==200
 target=private['accounts'][2]['account_id'];route='/api/management/members/profiles/'+str(target)
 head.evaluate("window.reviewNativeFetch=window.fetch;window.reviewEvents=[];window.reviewHeld=null;window.fetch=async(...args)=>{const path=String(args[0]);window.reviewEvents.push(path);const r=await window.reviewNativeFetch(...args);if(path==="+e.literal(route)+"){window.reviewHeldStatus=r.status;await new Promise(resolve=>window.reviewRelease=resolve)}return r};true")
 e.click(head,'button[aria-label="核对资料：Lab_乙"]')
 head.wait('window.reviewHeldStatus===401','real reset refused profile')
 actual=head.evaluate("({events:window.reviewEvents,status:window.reviewHeldStatus,listVisible:!!document.querySelector('.profile-panel table'),listRows:document.querySelectorAll('.profile-panel tbody tr').length,targetVisible:!!document.querySelector('[data-profile=login]'),noticeOpen:!!document.querySelector('dialog[open]')})")
 assert actual['events']==[route] and actual['listVisible'] and actual['status']==401
 report['steps'].append({'name':'真实重置后点击选择成员，目标GET先于context且旧资料列表仍可见','actual':actual,'contract_met':False,'backend_denied_new_data':True})
 e.screenshot(head,out/'preflight-missing.png','body')
 head.evaluate('window.reviewRelease();true');head.wait("location.pathname==='/login' && !!document.querySelector('dialog[open]')",'eventual reset notice')
 report['eventual_clear']=not head.evaluate("!!document.querySelector('.profile-panel')")
 report['result']='counterexample-reproduced'
finally:
 for p in pages:p.close()
 if browser:
  try:browser.call('Browser.close')
  except Exception:pass
  browser.close()
 for item in reversed(owned):report['cleanup'].append(e.stop(item))
 report['ports_released']={str(p):e.wait_until(lambda p=p:e.available(p),'port release',10) for p in [8041,5041,5141,9241]}
 (out/'result.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(report,ensure_ascii=False))

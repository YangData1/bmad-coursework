import argparse,json,os,secrets,sqlite3
from pathlib import Path
from contextlib import closing
from datetime import datetime
import integration_edge as e
ROOT=e.ROOT
p=argparse.ArgumentParser();p.add_argument('--mode',choices=['demo','development'],required=True);a=p.parse_args();mode=a.mode
out=ROOT/('runtime/f01-edge-'+mode);out.mkdir()
private=json.loads((ROOT/'runtime/private-login.json').read_text(encoding='utf-8'))
dbname='f01-'+mode+'.sqlite3';database=ROOT/'runtime'/dbname;assert not database.exists()
with closing(sqlite3.connect(ROOT/'runtime/baseline.sqlite3')) as s,closing(sqlite3.connect(database)) as d:s.backup(d)
ports=[8041,5041,5141,9241];assert all(e.available(p) for p in ports)
owned=[];pages=[];browser=None
report={'mode':mode,'fictional':True,'stage':'round-03本聊天新执行独立复核','steps':[],'cleanup':[],'human_acceptance':None,'real_smtp_attempts':0}
try:
 port=8041 if mode=='demo' else 5041;url='http://127.0.0.1:'+str(8041 if mode=='demo' else 5141)
 owned.append(e.launch([str(ROOT/'.venv/Scripts/python.exe'),'tools/f01_server.py','--mode',mode,'--database',dbname,'--port',str(port)],out/'backend.log'))
 if mode=='development':
  os.environ['BACKEND_PORT']='5041';owned.append(e.launch(['npm.cmd','--prefix','frontend','run','dev','--','--port','5141'],out/'vite.log'))
 e.wait_until(lambda:e.http_json(url+'/api/system/status'),'server')
 exe=next(p for p in [Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'),Path('C:/Program Files/Microsoft/Edge/Application/msedge.exe')] if p.is_file())
 owned.append(e.launch([str(exe),'--headless=new','--disable-gpu','--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run','--no-default-browser-check','--force-device-scale-factor=1','--user-data-dir='+str(out/'browser-profile'),'--remote-debugging-port=9241','about:blank'],out/'edge.log'))
 version=e.wait_until(lambda:e.http_json('http://127.0.0.1:9241/json/version'),'edge');browser=e.CDP(version['webSocketDebuggerUrl']);report['browser']=browser.call('Browser.getVersion')
 def page():
  ctx=browser.call('Target.createBrowserContext')['browserContextId'];target=browser.call('Target.createTarget',dict(url='about:blank',browserContextId=ctx))['targetId']
  info=e.wait_until(lambda:next((t for t in e.http_json('http://127.0.0.1:9241/json/list') if t['id']==target),None),'page');c=e.CDP(info['webSocketDebuggerUrl']);c.call('Page.enable');c.call('Runtime.enable');c.call('Emulation.setDeviceMetricsOverride',dict(width=1280,height=720,deviceScaleFactor=1,mobile=False));pages.append(c);return c
 head=page();e.login(head,url,'Lab_主管',private['password']);e.open_management(head);e.choose(head,'Lab_甲')
 head.evaluate("window.fixNative=window.fetch;window.fixEvents=[];window.fixMode='hold';window.fixHeldStatus=null;window.fetch=async(...args)=>{const path=String(args[0]);window.fixEvents.push(path);if(path==='/api/auth/context'&&window.fixMode==='fail'){window.fixMode='normal';throw new TypeError('fictional context failure')}const r=await window.fixNative(...args);if(path==='/api/auth/context'&&window.fixMode==='hold'){window.fixHeldStatus=r.status;await new Promise(resolve=>window.fixRelease=resolve)}return r};true")
 e.click(head,'button[aria-label="核对资料：Lab_乙"]');head.wait('window.fixHeldStatus===200','held context')
 head.wait("!document.querySelector('.profile-panel') && document.querySelector('main').innerText.includes('正在核实当前身份')",'hidden during context')
 events=head.evaluate('window.fixEvents');assert events==['/api/auth/context']
 report['steps'].append({'name':'选择前context等待期间隐藏管理内容且不发资料请求','passed':True,'events':events});e.screenshot(head,out/'context-pending.png','body')
 head.evaluate("window.fixMode='normal';window.fixRelease();true")
 head.wait("document.querySelector('[data-profile=login]')?.innerText.includes('Lab_乙') && !document.querySelector('.profile-panel fieldset')?.disabled",'new target restored')
 events=head.evaluate('window.fixEvents');profile_events=[p for p in events if p.startswith('/api/management/members/profiles')];target=private['accounts'][2]['account_id']
 assert profile_events==['/api/management/members/profiles','/api/management/members/profiles/'+str(target)],profile_events
 report['steps'].append({'name':'一次核实后恢复最新列表与正确新目标，不重复选择读取','passed':True,'events':events,'target_id':target,'focus':head.evaluate('document.activeElement.id')})
 # 身份核实网络失败：不请求资料、不伪报撤销，恢复后可手动重试。
 head.evaluate("window.fixEvents=[];window.fixMode='fail';true");e.click(head,'button[aria-label="核对资料：Lab_甲"]')
 head.wait("document.querySelector('main').innerText.includes('未能核实当前身份')",'network retry feedback')
 actual=head.evaluate("({events:window.fixEvents,profileVisible:!!document.querySelector('.profile-panel'),notice:!!document.querySelector('dialog[open]')})")
 assert actual=={'events':['/api/auth/context'],'profileVisible':False,'notice':False},actual
 report['steps'].append({'name':'核实失败仅重试、无资料GET及撤销误报','passed':True,'actual':actual});e.screenshot(head,out/'context-failure.png','body')
 e.button(head,'核对当前登录状态');head.wait("!!document.querySelector('button[aria-label=\"核对资料：Lab_乙\"]')",'retry list')
 e.choose(head,'Lab_乙');assert head.evaluate('document.activeElement.id')=='profile-target'
 report['steps'].append({'name':'网络恢复后重试并重新选择，焦点及版本表单可用','passed':True})
 # 真实前序找回在另一隔离上下文执行；保持旧P10前台。
 reset=page();reset.call('Page.navigate',dict(url=url+'/login'));reset.wait("!!document.querySelector('#identifier')",'reset page')
 flow=e.api(reset,'/api/auth/password-reset/start',{'email':private['accounts'][0]['email']});assert flow['status']==200
 inbox=json.loads((ROOT/('runtime/f01-'+mode+'-inbox.json')).read_text(encoding='utf-8'));body={k:flow['data'][k] for k in ['flow_id','flow_token','generation','submission_version','email']};body['code']=inbox[-1]['code']
 grant=e.api(reset,'/api/auth/password-reset/verify',body);assert grant['status']==200
 assert e.api(reset,'/api/auth/password-reset/complete',{'reset_grant':grant['data']['reset_grant'],'password':secrets.token_urlsafe(24)})['status']==200
 head.evaluate("window.fixEvents=[];window.fixMode='hold';window.fixHeldStatus=null;true")
 e.click(head,'button[aria-label="核对资料：Lab_甲"]');head.wait('window.fixHeldStatus===401','real reset context refused')
 actual=head.evaluate("({events:window.fixEvents,profileVisible:!!document.querySelector('.profile-panel'),targetVisible:!!document.querySelector('[data-profile=login]')})")
 assert actual=={'events':['/api/auth/context'],'profileVisible':False,'targetVisible':False},actual
 report['steps'].append({'name':'原F01真实重置反例：先context401且旧内容已清，未发资料GET','passed':True,'actual':actual});e.screenshot(head,out/'reset-context-pending.png','body')
 head.evaluate("window.fixMode='normal';window.fixRelease();true");head.wait("location.pathname==='/login' && !!document.querySelector('dialog[open]')",'reset notice')
 events=head.evaluate('window.fixEvents');assert not any(x.startswith('/api/management/members/profiles') for x in events)
 report['steps'].append({'name':'失效响应后回P01重置提醒，全部流程没有目标资料GET','passed':True,'events':events});e.screenshot(head,out/'reset-notice.png','body')
 report['result']='passed'
except Exception as error:
 report['result']='failed';report['failure']={'type':type(error).__name__,'message':str(error)}
 if pages:
  try:e.screenshot(pages[0],out/'failure.png','body')
  except Exception:pass
 raise
finally:
 for c in pages:c.close()
 if browser:
  try:browser.call('Browser.close')
  except Exception:pass
  browser.close()
 for item in reversed(owned):report['cleanup'].append(e.stop(item))
 report['ports_released']={str(p):e.wait_until(lambda p=p:e.available(p),'port release',10) for p in ports}
 (out/'result.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False))

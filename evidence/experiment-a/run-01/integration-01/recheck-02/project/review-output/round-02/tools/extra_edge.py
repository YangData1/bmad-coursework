import argparse,json,os,secrets,sqlite3
from pathlib import Path
from contextlib import closing
from datetime import datetime
import integration_edge as e
ROOT=e.ROOT
p=argparse.ArgumentParser();p.add_argument('--mode',choices=['demo','development'],required=True);a=p.parse_args();mode=a.mode
out=ROOT/('runtime/extra-edge-'+mode);out.mkdir()
private=json.loads((ROOT/'runtime/private-login.json').read_text(encoding='utf-8'))
dbname='extra-'+mode+'.sqlite3';database=ROOT/'runtime'/dbname;assert not database.exists()
with closing(sqlite3.connect(ROOT/'runtime/baseline.sqlite3')) as s,closing(sqlite3.connect(database)) as d:s.backup(d)
ports=[8041,5041,5141,9241];assert all(e.available(p) for p in ports)
owned=[];pages=[];browser=None
report={'mode':mode,'fictional':True,'stage':'round-02新增晚响应技术探针（独立性保留）','steps':[],'cleanup':[],'human_acceptance':None,'real_smtp_attempts':0}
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

 def settle(): head.evaluate("new Promise(r=>setTimeout(()=>r(true),120))")
 native="window.extraNative=window.fetch;window.extraEvents=[];window.extraMode='hold';window.extraHeld=false;window.extraDone=false;window.fetch=async(...args)=>{const path=String(args[0]);window.extraEvents.push(path);const response=await window.extraNative(...args);if(path.endsWith('/profiles/2')&&window.extraMode!=='normal'){window.extraHeld=true;await new Promise(r=>window.extraRelease=r);window.extraDone=true;if(window.extraMode==='fail')throw new TypeError('fictional late failure')}return response};true"
 head.evaluate(native)
 for action in ['switch','suspend','dispose']:
  for outcome in ['success','failure']:
   e.choose(head,'Lab_乙')
   head.evaluate("window.extraEvents=[];window.extraHeld=false;window.extraDone=false;window.extraMode='hold';true")
   e.click(head,'button[aria-label="核对资料：Lab_甲"]');head.wait('window.extraHeld','real target response held')
   if action=='switch':
    e.choose(head,'Lab_乙')
   elif action=='suspend':
    head.evaluate("window.dispatchEvent(new Event('pagehide'));true")
    head.wait("!document.querySelector('.profile-panel')",'suspended DOM concealed')
   else:
    e.click(head,'a[href="/account"]');head.wait("location.pathname==='/account'",'leave destroys panel')
    e.open_management(head);e.choose(head,'Lab_乙')
   head.evaluate("window.extraMode="+e.literal('fail' if outcome=='failure' else 'normal')+";window.extraRelease();true")
   head.wait('window.extraDone','late response released');settle()
   if action=='suspend':
    assert not head.evaluate("!!document.querySelector('.profile-panel')")
    head.evaluate("window.dispatchEvent(new Event('pageshow'));true")
    head.wait("!!document.querySelector('button[aria-label=\"核对资料：Lab_乙\"]')",'reenter after verification');e.choose(head,'Lab_乙')
   actual=head.evaluate("({target:document.querySelector('[data-profile=login]')?.innerText,error:document.querySelector('#profile-feedback')?.innerText,group:document.querySelector('#profile-research_group')?.value,events:window.extraEvents})")
   assert 'Lab_乙' in actual['target'] and actual['error']=='' and actual['group']
   report['steps'].append({'name':action+'-late-'+outcome,'passed':True,'actual':actual,'lifecycle':'synthetic pagehide/pageshow' if action=='suspend' else 'actual router navigation' if action=='dispose' else 'actual target clicks'})
   e.screenshot(head,out/(action+'-'+outcome+'.png'),'body')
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

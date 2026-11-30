import sys,json
from pathlib import Path
root=Path(__file__).resolve().parents[2];sys.path.insert(0,str(root/'tools'))
import integration_edge as e
out=root/'runtime/long-server-edge-02';out.mkdir()
private=json.loads((root/'runtime/private-login.json').read_text(encoding='utf-8'))
owned=[];pages=[];browser=None;report={'fictional':True,'sizes':[],'cleanup':[]}
assert all(e.available(p) for p in [8041,5041,5141,9241])
try:
 owned.append(e.launch([str(root/'.venv/Scripts/python.exe'),'tools/lab_runtime.py','serve','--mode','demo','--port','8041'],out/'backend.log'))
 e.wait_until(lambda:e.http_json('http://127.0.0.1:8041/api/system/status'),'server')
 exe=next(p for p in [Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'),Path('C:/Program Files/Microsoft/Edge/Application/msedge.exe')] if p.is_file())
 owned.append(e.launch([str(exe),'--headless=new','--disable-gpu','--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run','--no-default-browser-check','--force-device-scale-factor=1','--user-data-dir='+str(out/'browser-profile'),'--remote-debugging-port=9241','about:blank'],out/'edge.log'))
 version=e.wait_until(lambda:e.http_json('http://127.0.0.1:9241/json/version'),'edge');browser=e.CDP(version['webSocketDebuggerUrl']);report['browser']=browser.call('Browser.getVersion')
 ctx=browser.call('Target.createBrowserContext')['browserContextId'];target=browser.call('Target.createTarget',dict(url='about:blank',browserContextId=ctx))['targetId']
 info=e.wait_until(lambda:next((t for t in e.http_json('http://127.0.0.1:9241/json/list') if t['id']==target),None),'page');head=e.CDP(info['webSocketDebuggerUrl']);pages.append(head);head.call('Page.enable');head.call('Runtime.enable')
 e.login(head,'http://127.0.0.1:8041','Lab_主管',private['password']);e.click(head,'a[href="/management"]');head.wait("!!document.querySelector('a[href=\"/management/servers\"]')",'P09');e.click(head,'a[href="/management/servers"]');head.wait("!!document.querySelector('#name') && !document.querySelector('fieldset').disabled",'P11')
 name="明确虚构超长服务器补充02 A  B '<script>window.reviewInjected=1</script> "+'完整名称'*65
 desc='<img src=x onerror=window.reviewInjected=1> '+('明确虚构长识别说明 '*65)
 e.fill(head,'#name',name);e.fill(head,'#description',desc);e.button(head,'保存服务器');head.wait("document.querySelector('#server-save-feedback')?.innerText.includes('已保存服务器')",'save')
 for route in ['/management/servers','/servers']:
  head.call('Page.navigate',dict(url='http://127.0.0.1:8041'+route));head.wait("!!document.querySelector('.server-list li:last-child')",'saved list')
  for width in [1280,1440,900,640]:
   head.call('Emulation.setDeviceMetricsOverride',dict(width=width,height=720,deviceScaleFactor=1,mobile=False))
   metrics=head.evaluate("(()=>{const row=[...document.querySelectorAll('.server-list li')].find(x=>x.querySelector('h3')?.textContent==="+e.literal(name)+");row.scrollIntoView({block:'start'});return {name:row.querySelector('h3').textContent,description:row.querySelector('p').textContent,pageFits:document.documentElement.scrollWidth<=innerWidth,dpr:devicePixelRatio,injected:window.reviewInjected===undefined,textColor:getComputedStyle(row.querySelector('h3')).color,surface:getComputedStyle(document.querySelector('.server-panel')).backgroundColor}})()")
   assert metrics['name']==name and metrics['description']==desc and metrics['pageFits'] and metrics['dpr']==1 and metrics['injected']
   report['sizes'].append({'route':route,'width':width,'all_text_preserved':True,'no_script_executed':True,'no_page_overflow':True,'text_color':metrics['textColor'],'surface':metrics['surface']})
   e.screenshot(head,out/(( 'management' if route.startswith('/management') else 'member')+'-'+str(width)+'.png'),'.server-list li:last-child')
 report['result']='passed'
finally:
 for p in pages:p.close()
 if browser:
  try:browser.call('Browser.close')
  except Exception:pass
  browser.close()
 for item in reversed(owned):report['cleanup'].append(e.stop(item))
 report['ports_released']={str(p):e.wait_until(lambda p=p:e.available(p),'port release',10) for p in [8041,5041,5141,9241]}
 (out/'result.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False))

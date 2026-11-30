"""本机已安装Edge的CDP自检；独立runtime浏览器配置，无个人浏览器会话。"""
import argparse
import base64
from contextlib import closing
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import socket
import sqlite3
import struct
import subprocess
import time
import urllib.request
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parents[1]
RUNTIME=ROOT/'runtime'
HTTP=urllib.request.build_opener(urllib.request.ProxyHandler({}))
PROFILE_PATH='/api/management/members/profiles'


def http_json(url):
    with HTTP.open(url,timeout=3) as response:return json.load(response)


def wait_until(action,label,seconds=20):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        try:
            value=action()
            if value:return value
        except (OSError,ValueError,RuntimeError):pass
        time.sleep(.08)
    raise RuntimeError('等待超时：'+label)


class CDP:
    def __init__(self,url):
        parsed=urlsplit(url)
        if parsed.hostname!='127.0.0.1':raise RuntimeError('仅允许本机CDP')
        self.sock=socket.create_connection((parsed.hostname,parsed.port),timeout=25)
        key=base64.b64encode(os.urandom(16)).decode()
        request=f'GET {parsed.path} HTTP/1.1\r\nHost: 127.0.0.1:{parsed.port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n'
        self.sock.sendall(request.encode());header=b''
        while not header.endswith(b'\r\n\r\n'):header+=self.sock.recv(1)
        if header.split(b'\r\n',1)[0].split()[1:2]!=[b'101']:raise RuntimeError('CDP握手失败')
        expected=base64.b64encode(hashlib.sha1((key+'258EAFA5-E914-47DA-95CA-C5AB0DC85B11').encode()).digest())
        if expected not in header:raise RuntimeError('CDP握手校验失败')
        self.serial=0;self.responses={}

    def exact(self,length):
        data=b''
        while len(data)<length:
            chunk=self.sock.recv(length-len(data))
            if not chunk:raise RuntimeError('CDP连接结束')
            data+=chunk
        return data

    def frame(self,payload,opcode=1):
        payload=payload.encode() if isinstance(payload,str) else payload
        mask=os.urandom(4);length=len(payload)
        header=bytes([0x80|opcode,0x80|length]) if length<126 else bytes([0x80|opcode,0x80|126])+struct.pack('!H',length) if length<65536 else bytes([0x80|opcode,0x80|127])+struct.pack('!Q',length)
        self.sock.sendall(header+mask+bytes(value^mask[i%4] for i,value in enumerate(payload)))

    def receive(self):
        data=b''
        while True:
            first,second=self.exact(2);opcode=first&15;length=second&127
            if length==126:length=struct.unpack('!H',self.exact(2))[0]
            elif length==127:length=struct.unpack('!Q',self.exact(8))[0]
            mask=self.exact(4) if second&128 else None
            chunk=self.exact(length)
            if mask:chunk=bytes(value^mask[i%4] for i,value in enumerate(chunk))
            if opcode==8:raise RuntimeError('CDP连接关闭')
            if opcode==9:self.frame(chunk,10);continue
            data+=chunk
            if first&128:return json.loads(data)

    def call(self,method,params=None):
        self.serial+=1;identifier=self.serial
        self.frame(json.dumps(dict(id=identifier,method=method,params=params or {})))
        while identifier not in self.responses:
            message=self.receive()
            if 'id' in message:self.responses[message['id']]=message
        response=self.responses.pop(identifier)
        if 'error' in response:raise RuntimeError('CDP命令失败：'+method)
        return response.get('result',{})

    def evaluate(self,expression):
        result=self.call('Runtime.evaluate',dict(expression=expression,awaitPromise=True,returnByValue=True))
        if 'exceptionDetails' in result:raise RuntimeError('浏览器执行步骤失败')
        return result.get('result',{}).get('value')

    def wait(self,expression,label):return wait_until(lambda:self.evaluate(expression),label)
    def close(self):self.sock.close()


def literal(value):return json.dumps(value,ensure_ascii=False)


def fill(page,selector,value):
    page.evaluate("(()=>{const el=document.querySelector("+literal(selector)+");if(!el)throw Error('no field');const proto=el.tagName==='TEXTAREA'?HTMLTextAreaElement.prototype:HTMLInputElement.prototype;Object.getOwnPropertyDescriptor(proto,'value').set.call(el,"+literal(value)+");el.dispatchEvent(new Event('input',{bubbles:true}));return true})()")


def click(page,selector):
    page.evaluate("(()=>{const el=document.querySelector("+literal(selector)+");if(!el||el.disabled)throw Error('no enabled control');el.click();return true})()")


def button(page,text):
    page.evaluate("(()=>{const el=[...document.querySelectorAll('button')].find(x=>x.textContent.trim()==="+literal(text)+");if(!el||el.disabled)throw Error('no enabled button');el.click();return true})()")


def api(page,path,body=None):
    expression="(async()=>{const path="+literal(path)+";"
    if body is not None:
        expression+="const token=(await(await fetch('/api/auth/csrf',{cache:'no-store'})).json()).data.csrf_token;const r=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json','X-CSRFToken':token},body:JSON.stringify("+literal(body)+")});"
    else:expression+="const r=await fetch(path,{cache:'no-store'});"
    expression+="const j=await r.json();return {status:r.status,cache:r.headers.get('Cache-Control'),request_id:j.request_id,code:j.code,data:j.data}})()"
    return page.evaluate(expression)


def login(page,url,name,password):
    page.call('Page.navigate',{'url':url+'/login'})
    page.wait("!!document.querySelector('#identifier') && !document.querySelector('fieldset')?.disabled",'登录表单')
    fill(page,'#identifier',name);fill(page,'#password',password);click(page,'form button[type=submit]')
    page.wait("location.pathname==='/account' && !!document.querySelector('a[href=\"/platform-accounts\"]')",'正常登录')


def choose(page,account_name):
    selector='button[aria-label="核对资料：'+account_name+'"]'
    page.wait('!!document.querySelector('+literal(selector)+')','资料列表')
    click(page,selector)
    page.wait("!!document.querySelector('#profile-platform_account') && !document.querySelector('.profile-panel fieldset').disabled",'所选资料')


def open_management(page):
    click(page,'a[href="/management"]')
    page.wait("!!document.querySelector('a[href=\"/management/members\"]')",'管理主页')
    click(page,'a[href="/management/members"]')
    page.wait("!!document.querySelector('.profile-panel')",'成员管理同页')


def lookup(page,key):
    if page.evaluate('location.pathname')!='/platform-accounts':
        click(page,'a[href="/platform-accounts"]')
    page.wait("!!document.querySelector('#platform_account')",'查找表单')
    fill(page,'#platform_account',key);click(page,'form button[type=submit]')
    page.wait("!!document.querySelector('[data-lookup-result]') || document.querySelector('#lookup-feedback')?.innerText.includes('无对应信息')",'查找结果')
    return page.evaluate("document.querySelector('#lookup-feedback').innerText")


def screenshot(page,path,selector='.profile-panel'):
    page.evaluate('document.querySelector('+literal(selector)+')?.scrollIntoView({block:"start"})')
    image=page.call('Page.captureScreenshot',dict(format='png',captureBeyondViewport=False))['data']
    path.write_bytes(base64.b64decode(image))


def available(port):
    with socket.socket() as sock:
        sock.settimeout(.3);return sock.connect_ex(('127.0.0.1',port))!=0


def launch(command,log):
    stream=log.open('wb')
    process=subprocess.Popen(command,cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
    return process,stream,command


def stop(owned):
    process,stream,command=owned
    if process.poll() is None:
        subprocess.run(['taskkill','/PID',str(process.pid),'/T','/F'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=False)
    try:process.wait(timeout=8)
    except subprocess.TimeoutExpired:raise RuntimeError('本组进程未停止')
    stream.close()
    return dict(pid=process.pid,command=command,exit_code=process.returncode,stopped=True)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--mode',choices=['demo','development'],required=True);args=parser.parse_args()
    mode=args.mode;port=8041 if mode=='demo' else 5141
    ports=[8041,9241] if mode=='demo' else [5041,5141,9241]
    if not all(available(p) for p in ports):raise RuntimeError('本组所需端口已被占用；不结束未知进程')
    directory=RUNTIME/('story17-edge-'+mode+'-'+datetime.now().strftime('%Y%m%dT%H%M%S%f'));directory.mkdir()
    executable=next((p for p in [Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'),Path('C:/Program Files/Microsoft/Edge/Application/msedge.exe')] if p.is_file()),None)
    if executable is None:raise RuntimeError('未找到约定安装位置的Edge；未安装或搜索其他目录')
    private=json.loads((RUNTIME/'private-login.json').read_text(encoding='utf-8'))
    report=dict(mode=mode,observed_at=datetime.now().astimezone().isoformat(),cwd=str(ROOT),automated=True,headless=True,
        human_acceptance=None,independent_review=False,steps=[],screenshots=[],owned_processes=[],cleanup=[])
    owned=[];pages=[];browser=None
    def record(name,**data):report['steps'].append(dict(name=name,passed=True,**data));print('EDGE_STEP '+name,flush=True)
    try:
        command=[str(ROOT/'.venv/Scripts/python.exe'),'tools/lab_runtime.py','serve','--mode',mode,'--port',str(8041 if mode=='demo' else 5041)]
        owned.append(launch(command,directory/'backend.log'))
        if mode=='development':
            os.environ['BACKEND_PORT']='5041'
            owned.append(launch(['npm.cmd','--prefix','frontend','run','dev','--','--port','5141'],directory/'vite.log'))
        url=f'http://127.0.0.1:{port}'
        wait_until(lambda:http_json(url+'/api/system/status'),'服务就绪')
        edge_command=[str(executable),'--headless=new','--disable-gpu','--disable-background-networking','--disable-component-update',
            '--disable-sync','--no-first-run','--no-default-browser-check','--force-device-scale-factor=1','--window-size=1280,720',
            '--user-data-dir='+str(directory/'browser-profile'),'--remote-debugging-port=9241','about:blank']
        owned.append(launch(edge_command,directory/'edge.log'))
        version=wait_until(lambda:http_json('http://127.0.0.1:9241/json/version'),'独立Edge配置')
        browser=CDP(version['webSocketDebuggerUrl']);report['browser_version']=browser.call('Browser.getVersion')
        def page():
            context=browser.call('Target.createBrowserContext')['browserContextId']
            target=browser.call('Target.createTarget',dict(url='about:blank',browserContextId=context))['targetId']
            info=wait_until(lambda:next((t for t in http_json('http://127.0.0.1:9241/json/list') if t['id']==target),None),'浏览器隔离上下文')
            p=CDP(info['webSocketDebuggerUrl']);p.call('Page.enable');p.call('Runtime.enable')
            p.call('Emulation.setDeviceMetricsOverride',dict(width=1280,height=720,deviceScaleFactor=1,mobile=False))
            pages.append(p);return p
        head,viewer=page(),page()
        login(head,url,'Lab_主管',private['password']);login(viewer,url,'Lab_乙',private['password'])
        target=next(r['account_id'] for r in private['accounts'] if r['login_name']=='Lab_甲')
        current=api(head,f'{PROFILE_PATH}/{target}')['data'];old=current['verified_profile']['platform_account']
        expected_email=current['email'];original_group=current['verified_profile']['research_group']
        assert expected_email in lookup(viewer,old)
        open_management(head);choose(head,'Lab_甲')
        record('真实独立会话登录及P09到P10、P08旧关联正向对照')
        # 未保存、取消和离开均不生效。
        fill(head,'#profile-platform_account','NotSaved17_'+mode)
        assert expected_email in lookup(viewer,old)
        button(head,'取消编辑，恢复已保存值')
        assert head.evaluate("document.querySelector('#profile-platform_account').value")==old
        fill(head,'#profile-research_group','离开草稿17')
        click(head,'a[href="/account"]');head.wait("location.pathname==='/account'",'离开P10')
        open_management(head);choose(head,'Lab_甲')
        assert head.evaluate("document.querySelector('#profile-research_group').value")==original_group
        record('未保存查询仍旧关联、取消及离开丢弃草稿')
        fill(head,'#profile-platform_account',' \u3000 ');button(head,'保存已核对关联')
        head.wait("!!document.querySelector('#profile-platform-error')",'字段就近错误')
        assert head.evaluate('document.activeElement.id')=='profile-platform_account'
        fill(head,'#profile-platform_account',old)
        group='明确虚构Edge只改课题组17-'+mode;fill(head,'#profile-research_group',group);button(head,'保存已核对关联')
        head.wait("document.querySelector('#profile-feedback')?.innerText.includes('已保存')",'只改课题组保存')
        assert group in lookup(viewer,old)
        record('空白纠错焦点及沿用原平台账号只改课题组')
        other=next(r['account_id'] for r in private['accounts'] if r['login_name']=='Lab_乙')
        other_key=api(head,f'{PROFILE_PATH}/{other}')['data']['verified_profile']['platform_account']
        fill(head,'#profile-platform_account',other_key);button(head,'保存已核对关联')
        head.wait("document.querySelector('#profile-feedback')?.innerText.includes('已有关联')",'唯一冲突')
        assert api(head,f'{PROFILE_PATH}/{target}')['data']['verified_profile']['platform_account']==old
        button(head,'取消编辑，恢复已保存值');record('真实唯一冲突无写入、草稿可纠正')
        # 另一合法管理员会话先保存，旧页随后提交应409。
        second=page();login(second,url,'Lab_主管',private['password'])
        latest=api(second,f'{PROFILE_PATH}/{target}')['data']['verified_profile']
        assert api(second,f'{PROFILE_PATH}/{target}',dict(platform_account=old,research_group='另一页先保存17',expected_version=latest['version']))['status']==200
        fill(head,'#profile-research_group','不可覆盖的旧草稿17');button(head,'保存已核对关联')
        head.wait("document.querySelector('#profile-feedback')?.innerText.includes('资料已变化')",'旧版冲突')
        button(head,'核对目标当前已保存资料')
        head.wait("document.querySelector('#profile-research_group')?.value==='另一页先保存17'",'冲突后重核')
        record('两合法会话真实旧版本冲突、核对后重新填写')
        # 服务已保存后，仅在当前测试页面丢弃一次fetch响应。
        head.evaluate("window.story17NativeFetch=window.fetch;window.story17Posts=0;window.story17Drop=true;window.fetch=async(...args)=>{const r=await window.story17NativeFetch(...args);if(args[1]?.method==='POST'&&String(args[0]).endsWith("+literal(f'{PROFILE_PATH}/{target}')+")){window.story17Posts++;if(window.story17Drop){window.story17Drop=false;throw new TypeError('fictional response loss17')}}return r};true")
        new_key='FictionalEdge17_'+mode+'_'+str(time.time_ns());new_group='明确虚构响应核对组17-'+mode
        fill(head,'#profile-platform_account',new_key);fill(head,'#profile-research_group',new_group);button(head,'保存已核对关联')
        head.wait("document.querySelector('#profile-feedback')?.innerText.includes('暂未确认提交结果')",'响应丢失未知')
        assert head.evaluate('window.story17Posts')==1
        button(head,'核对目标当前已保存资料')
        head.wait("document.querySelector('#profile-platform_account')?.value==="+literal(new_key),'未知后GET核对')
        assert head.evaluate('window.story17Posts')==1
        head.evaluate('window.fetch=window.story17NativeFetch;true')
        assert new_group in lookup(viewer,new_key) and '无对应信息' in lookup(viewer,old)
        record('真实服务保存后受控丢响应、GET核对且仅一次POST、新旧键查找正确')
        # 真实键盘、三种尺寸、完整长文本和转义。
        long_key="Edge17_'<script>window.injected17=1</script>_"+('长平台账号'*24)+'_'+mode
        long_group='<img src=x onerror=window.injected17=1> '+('明确虚构长课题组'*24)
        fill(head,'#profile-platform_account',long_key);fill(head,'#profile-research_group',long_group)
        head.evaluate("document.querySelector('#profile-platform_account').focus();true")
        order=[]
        for i in range(3):
            head.call('Input.dispatchKeyEvent',dict(type='keyDown',key='Tab',code='Tab',windowsVirtualKeyCode=9))
            head.call('Input.dispatchKeyEvent',dict(type='keyUp',key='Tab',code='Tab',windowsVirtualKeyCode=9))
            order.append(head.evaluate("document.activeElement.id || document.activeElement.textContent.trim()"))
        assert order[0]=='profile-research_group' and order[1]=='保存已核对关联' and order[2]=='取消编辑，恢复已保存值'
        button(head,'保存已核对关联');head.wait("document.querySelector('#profile-feedback')?.innerText.includes('已保存')",'长文本保存')
        assert long_group in lookup(viewer,long_key)
        assert head.evaluate('window.injected17===undefined') and viewer.evaluate('window.injected17===undefined')
        sizes=[]
        for width,height in [(1280,720),(1440,900),(900,720)]:
            head.call('Emulation.setDeviceMetricsOverride',dict(width=width,height=height,deviceScaleFactor=1,mobile=False))
            metrics=head.evaluate("({width:innerWidth,height:innerHeight,dpr:devicePixelRatio,scrollWidth:document.documentElement.scrollWidth,nav:[...document.querySelectorAll('aside a')].map(x=>x.textContent.trim()),controlHeights:[...document.querySelectorAll('.profile-panel input,.profile-panel textarea,.profile-panel button')].map(x=>x.getBoundingClientRect().height),complete:document.querySelector('[data-profile=platform]')?.textContent})")
            assert metrics['width']==width and metrics['height']==height and metrics['dpr']==1
            assert metrics['scrollWidth']<=width and min(metrics['controlHeights'])>=44 and metrics['complete']==long_key
            head.evaluate("document.querySelector('#profile-platform_account').focus();true")
            metrics['focus_outline']=head.evaluate("getComputedStyle(document.querySelector('#profile-platform_account')).outlineWidth")
            image=directory/f'profile-{width}.png';screenshot(head,image)
            report['screenshots'].append(str(image.relative_to(ROOT)))
            form_image=directory/f'profile-form-{width}.png';screenshot(head,form_image,'.profile-panel form')
            report['screenshots'].append(str(form_image.relative_to(ROOT)))
            nav_visible=head.evaluate("(()=>{const el=document.querySelector('aside a[href=\"/management\"]');const r=el.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight})()")
            assert nav_visible
            metrics['management_navigation_visible_while_scrolled']=nav_visible;sizes.append(metrics)
        record('实际Edge三尺寸、100%比例、长文本转义、Tab及44px控件',tab_order=order,sizes=sizes)
        assert head.evaluate('localStorage.length===0 && sessionStorage.length===0')
        assert viewer.evaluate('localStorage.length===0 && sessionStorage.length===0')
        # 匿名/未申请/待审/未通过/撤销/重申管理拒绝有共享正向对照。
        privacy=[]
        for name in [None,'Lab_未申请','Lab_待审','Lab_未通过','Lab_已撤销','Lab_重申']:
            denied=page()
            if name:
                denied.call('Page.navigate',dict(url=url+'/login'))
                denied.wait("!!document.querySelector('#identifier')",'无资格身份登录表单')
                fill(denied,'#identifier',name);fill(denied,'#password',private['password']);click(denied,'form button[type=submit]')
                denied.wait("location.pathname==='/account'",'无资格本人登录')
            else:
                denied.call('Page.navigate',dict(url=url+'/login'));denied.wait("!!document.querySelector('#identifier')",'匿名页面')
            for path in [PROFILE_PATH,f'{PROFILE_PATH}/{target}','/api/platform-accounts/lookup?platform_account='+urllib.parse.quote(long_key)]:
                r=api(denied,path)
                assert r['status']==(401 if name is None else 403) and not r.get('data') and r['cache']=='no-store'
                privacy.append(dict(actor=name or 'anonymous',path=path.split('?')[0],status=r['status'],returned_shared_fields=0))
            denied.call('Page.navigate',dict(url=url+'/management/members'))
            denied.wait("location.pathname!=='/management/members' || document.readyState==='complete'",'无权管理页面')
            assert not denied.evaluate("!!document.querySelector('.profile-panel')")
        record('真实独立身份页面及API隐私矩阵、本地持久存储为空',privacy=privacy)
        # 原active查询者真实撤销：页面不再获取共享内容，随后原账号重申重审恢复前置。
        assert expected_email in lookup(viewer,long_key)
        assert api(head,f'/api/management/members/{other}/revoke',{})['status']==200
        viewer.evaluate("window.dispatchEvent(new Event('pageshow'));true")
        viewer.wait("location.pathname==='/login' && !!document.querySelector('dialog[open]')",'真实撤销旧页提醒')
        assert not viewer.evaluate("!!document.querySelector('[data-lookup-result]')")
        denied=api(viewer,'/api/platform-accounts/lookup?platform_account='+urllib.parse.quote(long_key))
        assert denied['status']==403 and not denied.get('data')
        own=api(viewer,'/api/me/membership-application')['data']['application']
        other_profile=api(head,f'{PROFILE_PATH}/{other}')['data']['verified_profile']
        assert api(viewer,'/api/me/membership-application',dict(platform_account=other_profile['platform_account'],research_group=other_profile['research_group'],expected_version=own['version']))['status']==200
        pending=api(viewer,'/api/me/membership-application')['data']['application']
        assert api(head,f'/api/management/members/applications/{other}/review',dict(decision='approved',reason='',expected_version=pending['version']))['status']==200
        record('真实1.6撤销后旧页清共享、提醒及403；原账号重申重审恢复')
        # 同一整合应用/同一全新虚构库内执行服务器检查，保留子工具真实输出。
        with (directory/'servers-edge.log').open('wb') as log:
            check=subprocess.run(['node','tools/integration_servers_edge.mjs',mode],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,timeout=240)
        assert check.returncode==0,'服务器Edge检查失败，查看本轮servers-edge.log'
        record('同一整合应用服务器管理及成员清单Edge专项通过')
        persisted=api(head,f'{PROFILE_PATH}/{target}')['data']
        with closing(sqlite3.connect(RUNTIME/'baseline.sqlite3')) as third:
            third.row_factory=sqlite3.Row
            p=dict(third.execute('SELECT * FROM verified_profiles WHERE account_id=?',(target,)).fetchone())
            assert p['platform_account']==long_key and p['research_group']==long_group and p['version']==persisted['verified_profile']['version']
            assert not third.execute('PRAGMA foreign_key_check').fetchall()
            headrow=third.execute('SELECT account_id FROM administration_head WHERE slot=1').fetchone()[0]
        report['third_connection']=dict(target=target,profile_version=p['version'],head_id=headrow,foreign_keys=True)
        # 清理长测试值，沿同一真实保存路径留一个可人工检查的短值。
        short=api(head,f'{PROFILE_PATH}/{target}',dict(platform_account=new_key,research_group=new_group,expected_version=p['version']))
        assert short['status']==200
        report['persisted_profile']=short['data']
        # 实际停止并重启本组服务，保留浏览器原Cookie，再读持久化结果。
        services,edge_owned=owned[:-1],owned[-1]
        for item in reversed(services):report['cleanup'].append(stop(item))
        owned=[edge_owned]
        for service_port in ports:
            if service_port!=9241:wait_until(lambda service_port=service_port:available(service_port),'重启前端口释放',10)
        owned.append(launch(command,directory/'restart-backend.log'))
        if mode=='development':
            owned.append(launch(['npm.cmd','--prefix','frontend','run','dev','--','--port','5141'],directory/'restart-vite.log'))
        wait_until(lambda:http_json(url+'/api/system/status'),'重启服务就绪')
        reread=api(head,f'{PROFILE_PATH}/{target}')
        assert reread['status']==200 and reread['data']==short['data']
        head.call('Page.reload',dict(ignoreCache=True))
        head.wait("location.pathname==='/management/members' && !!document.querySelector('.profile-panel')",'重启后的同页深链接')
        choose(head,'Lab_甲')
        assert head.evaluate("document.querySelector('#profile-platform_account').value")==new_key
        assert head.evaluate("document.querySelector('#profile-research_group').value")==new_group
        with (directory/'servers-restart-edge.log').open('wb') as log:
            check=subprocess.run(['node','tools/integration_servers_edge.mjs','restart',mode],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,timeout=120)
        assert check.returncode==0,'服务器重启Edge检查失败'
        record('整合进程重启后成员及管理服务器ID/状态/版本/Z时间与北京时间保持')
        record('实际服务停服重启、原Cookie与深链接及profile版本资料保持')
        report['result']='passed'
    except Exception as error:
        report['result']='failed';report['failure']=dict(type=type(error).__name__,message=str(error))
        if pages:
            try:
                failure=directory/'failure.png';screenshot(pages[0],failure,'body');report['screenshots'].append(str(failure.relative_to(ROOT)))
            except Exception:pass
        raise
    finally:
        for p in pages:p.close()
        if browser:
            try:browser.call('Browser.close')
            except (OSError,RuntimeError):pass
            browser.close()
        for item in reversed(owned):report['cleanup'].append(stop(item))
        report['ports_released']={str(p):wait_until(lambda p=p:available(p),'本组端口释放',10) for p in ports}
        report['finished_at']=datetime.now().astimezone().isoformat()
        (directory/'result.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps(dict(result=report.get('result'),report=str((directory/'result.json').relative_to(ROOT)),ports_released=report['ports_released']),ensure_ascii=False),flush=True)


if __name__=='__main__':main()

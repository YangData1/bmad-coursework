"""主线导出新虚构库的实际HTTP及进程重启检查；凭据仅内存使用，不归档。"""
from pathlib import Path
from datetime import datetime, timezone, timedelta
from contextlib import closing
import hashlib
import http.cookiejar
import json
import os
import re
import socket
import sqlite3
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request

LAB=Path(__file__).resolve().parent.parent
ROOT=LAB/'main-application-01/validation/project'
OUT=Path('D:/UserData/Documents/ChatGPT/软件工程项目/evidence/experiment-a/run-01/integration-01/main-application-01/regression')
RUNTIME=ROOT/'runtime';PORT=8042;BASE='http://127.0.0.1:8042'
def now():return datetime.now(timezone(timedelta(hours=8))).isoformat()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert not (OUT/'http-restart-result.json').exists()
events=[];processes=[];server=None
def event(name,**facts):events.append(dict(check=name,result='pass',recorded_at=now(),**facts))
def free():
    with socket.socket() as s:s.settimeout(.2);return s.connect_ex(('127.0.0.1',PORT))!=0
def opener():return urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
head=opener();member=opener()
def request(client,path,payload=None,expected=200):
    headers={}
    if payload is not None:
        token=request(client,'/api/auth/csrf')['csrf_token'];headers={'Content-Type':'application/json','X-CSRFToken':token}
    req=urllib.request.Request(BASE+path,data=None if payload is None else json.dumps(payload).encode('utf-8'),headers=headers)
    try:
        with client.open(req,timeout=8) as response:status=response.status;body=response.read()
    except urllib.error.HTTPError as error:status=error.code;body=error.read()
    data=json.loads(body)
    assert status==expected, 'HTTP状态与预期不同：'+path+' '+str(status)
    return data.get('data') if status<400 else {'code':data.get('code')}
def public_state():
    path=(RUNTIME/'baseline.sqlite3').resolve()
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
        db.row_factory=sqlite3.Row
        assert not db.execute('PRAGMA foreign_key_check').fetchall()
        def rows(sql):return [dict(r) for r in db.execute(sql)]
        return dict(accounts=rows('SELECT id,login_name,email,auth_version,membership_status,management_role FROM accounts ORDER BY id'),
                    profiles=rows('SELECT * FROM verified_profiles ORDER BY account_id'),
                    head=rows('SELECT * FROM administration_head'),servers=rows('SELECT * FROM servers ORDER BY id'))
env={k:os.environ[k] for k in ['SystemRoot','WINDIR','COMSPEC','PATHEXT'] if k in os.environ}
env.update(PATH=r'D:\nodejs;D:\experiments\python3145;C:\Windows\System32;C:\Windows',
           TEMP=str(RUNTIME/'temp'),TMP=str(RUNTIME/'temp'),PYTHONUTF8='1',PYTHONIOENCODING='utf-8',PYTHONDONTWRITEBYTECODE='1')
command=[str(ROOT/'.venv/Scripts/python.exe'),'tools/lab_runtime.py','serve','--mode','demo','--port',str(PORT)]
def start(label):
    global server
    assert free(),'端口被占用，不结束未知进程'
    with (RUNTIME/(label+'-stdout.log')).open('xb') as stdout,(RUNTIME/(label+'-stderr.log')).open('xb') as stderr:
        server=subprocess.Popen(command,cwd=ROOT,env=env,stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW)
    processes.append(dict(phase=label,launcher_pid=server.pid,command=command,started_at=now()))
    for attempt in range(50):
        assert server.poll() is None,'本轮服务提前退出'
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(BASE+'/login',timeout=1) as r:
                assert r.status==200
            return
        except OSError:time.sleep(.1)
    raise RuntimeError('虚构服务存活超时')
def stop():
    global server
    if server is None:return
    expected=' '.join(command)
    ps=f"""
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new($false)
$labListener=@(Get-NetTCPConnection -LocalPort {PORT} -State Listen -ErrorAction SilentlyContinue)
if($labListener.Count -gt 0){{
 if($labListener.Count -ne 1 -or $labListener[0].LocalAddress -ne '127.0.0.1'){{throw 'Unexpected listener'}}
 $labProcess=Get-CimInstance Win32_Process -Filter ('ProcessId='+$labListener[0].OwningProcess)
 if($labProcess.CommandLine -ne '{expected}' -or ($labProcess.ProcessId -ne {server.pid} -and $labProcess.ParentProcessId -ne {server.pid})){{throw 'Service identity mismatch'}}
 $labProcess|Select-Object ProcessId,ParentProcessId,CommandLine|ConvertTo-Json
 Stop-Process -Id $labProcess.ProcessId
}}
"""
    done=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],env=env,capture_output=True,text=True,encoding='utf-8',timeout=20)
    assert done.returncode==0,'本轮服务身份核验/停止失败，保留进程证据'
    record=json.loads(done.stdout) if done.stdout.strip() else None
    if server.poll() is None:server.terminate()
    server.wait(timeout=5)
    for attempt in range(30):
        if free():break
        time.sleep(.1)
    assert free(),'本轮端口停止后未释放'
    processes.append(dict(stopped_at=now(),listener_verified=record,port_free=True))
    server=None

try:
    start('http-first')
    # 只读本轮prepare新生成的明确虚构凭据，不复制或输出其值。
    private=json.loads((RUNTIME/'private-login.json').read_text(encoding='utf-8'));assert private['fictional'] is True
    pw=private['password']
    request(head,'/api/auth/login',{'identifier':'Lab_主管','password':pw})
    request(member,'/api/auth/login',{'identifier':'Lab_乙','password':pw})
    initial=public_state()
    assert request(member,'/api/servers')['servers']==[]
    event('初始有效成员清单空态',server_count=0)
    old=request(head,'/api/management/members/profiles/2');assert old['verified_profile']['version']==1
    changed=request(head,'/api/management/members/profiles/2',{'platform_account':'MainAdoption-甲-Check','research_group':'明确虚构课题组-主线应用回归','expected_version':1})
    assert changed['account_id']==2 and changed['verified_profile']['version']==2
    event('主管真实HTTP修改原甲关联',account_id=2,profile_version=2)
    key=urllib.parse.urlencode({'platform_account':'MainAdoption-甲-Check'})
    contact=request(member,'/api/platform-accounts/lookup?'+key)['contact']
    assert contact['email']=='fictional-lab-1@example.org' and contact['research_group']=='明确虚构课题组-主线应用回归'
    event('独立有效成员查询新关联及原邮箱')
    assert request(member,'/api/platform-accounts/lookup?platform_account=FictionalPlatform1')['contact'] is None
    event('旧平台键无幽灵关联')
    request(member,'/api/management/members/profiles',expected=403)
    event('普通成员直接读管理资料被拒绝',http_status=403)
    data=request(head,'/api/management/servers',{'name':' 明确虚构主线回归服务器-A 01 ','description':'纯虚构主线采用检查，不对应真实设备。'},expected=201)['server']
    assert data['name']=='明确虚构主线回归服务器-A 01' and data['version']==1 and data['enabled'] in [1,True]
    assert re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z',data['updated_at'])
    event('主管真实HTTP新增清单及三位毫秒Z时间',server_id=data['id'],version=data['version'])
    request(head,'/api/management/servers',{'name':'明确虚构主线回归服务器-A 01','description':'不能覆盖'},expected=409)
    event('同名拒绝不覆盖',http_status=409)
    listing=request(member,'/api/servers')['servers'];assert listing==[data]
    event('独立成员读取同一ID和完整字段',server_count=1)
    request(member,'/api/management/servers',{'name':'明确虚构-越权不得新增'},expected=403)
    assert request(member,'/api/servers')['servers']==listing
    event('普通成员新增被拒绝且清单保持',http_status=403)
    before_restart=public_state()
    assert before_restart['accounts']==initial['accounts'] and before_restart['head']==initial['head']
    assert [x for x in before_restart['profiles'] if x['account_id']!=2]==[x for x in initial['profiles'] if x['account_id']!=2]
    event('资料和清单操作不改变账号资格角色head及他人资料')
    stop();start('http-restarted')
    assert request(head,'/api/management/members/profiles/2')==changed
    event('实际进程重启后原主管Cookie及甲关联版本保持')
    assert request(member,'/api/servers')['servers']==listing
    event('实际进程重启后原成员Cookie及清单ID版本时间保持')
    assert request(member,'/api/platform-accounts/lookup?'+key)['contact']==contact
    event('实际进程重启后当前联系方式保持')
    after_restart=public_state();assert after_restart==before_restart
    event('第三连接重启前后公开落库逐字段相等')
    assets=json.loads((OUT/'build-manifest.json').read_text(encoding='utf-8'))
    for asset in assets:
        path='/account' if asset['path']=='index.html' else '/'+asset['path']
        with member.open(BASE+path,timeout=3) as response:b=response.read()
        assert len(b)==asset['bytes'] and hashlib.sha256(b).hexdigest()==asset['sha256']
    event('HTTP实际提供本轮新构建三文件',build_files=len(assets))
    stop()
    result=dict(completed_at=now(),result='passed',check_count=len(events),checks=events,processes=processes,
                new_fictional_accounts=8,source='已应用主线134项逐项导出',server_port=PORT,server_stopped=True,
                port_free_after=free(),public_before_restart=before_restart,public_after_restart=after_restart,
                cookie_values_archived=False,passwords_codes_config_or_database_archived=False,
                real_smtp_attempts=0,personal_database_used=False,independent_review=False,human_acceptance_not_replaced=True,
                browser_matrix_repeated=False,git_write=False)
    write(OUT/'http-restart-result.json',result)
    print(json.dumps({k:result[k] for k in ['result','check_count','server_stopped','port_free_after','real_smtp_attempts','personal_database_used']},ensure_ascii=False,indent=2))
except Exception as error:
    write(OUT/('http-failure-'+datetime.now().strftime('%H%M%S%f')+'.json'),dict(recorded_at=now(),type=type(error).__name__,message=str(error),completed_checks=events,processes=processes))
    raise
finally:
    if server is not None:stop()

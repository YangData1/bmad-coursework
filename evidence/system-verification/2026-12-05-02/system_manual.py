"""仅本批最新head恢复副本的本人核对助手；不访问个人材料。"""
from batch import *
import socket
import time
import urllib.request

SOURCE=safe(SCRATCH/'restore-source')
PYTHON=safe(SCRATCH/'delivery-checkout/.venv/Scripts/python.exe')
DATABASE=safe(SCRATCH/'restore-source-restored.sqlite3')
STATE=SCRATCH/'manual-service.json'
MANAGE=SOURCE/'backend/manage.py'

def event(name,data):
    folder=OUT/'manual-events';folder.mkdir(exist_ok=True)
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    save(folder/(stamp+'-'+name+'.json'),dict(observed_at=now(),action=name,**data,human_acceptance=None))
def owning(state):
    pid=int(state['pid'])
    command=f"[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new(); (Get-CimInstance Win32_Process -Filter 'ProcessId = {pid}').CommandLine"
    result=subprocess.run(['powershell.exe','-NoProfile','-Command',command],capture_output=True,text=True,encoding='utf-8',errors='replace',env=clean_env(),creationflags=subprocess.CREATE_NO_WINDOW)
    line=result.stdout
    return str(MANAGE).lower() in line.lower() and '--mode demo' in line and '--port '+str(state['port']) in line
def status():
    state=json.loads(STATE.read_text(encoding='utf-8')) if STATE.exists() else {}
    running=bool(state and owning(state))
    print(json.dumps(dict(running=running,source=str(SOURCE),database=str(DATABASE),url=state.get('url'),pid=state.get('pid')),ensure_ascii=True))
    return state,running
def start(quiet=False,port=None):
    if STATE.exists() and owning(json.loads(STATE.read_text(encoding='utf-8'))):raise RuntimeError('本轮服务已运行，请使用status，不重复启动')
    manifest=json.loads((OUT/'candidate-source-manifest.json').read_text(encoding='utf-8'))
    for f in manifest['files']:assert digest(SOURCE/f['path'])==f['sha256'],f['path']
    if port is None:
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    env=clean_env();env['DATABASE_PATH']=str(DATABASE)
    command=[str(PYTHON),'-B',str(MANAGE),'serve','--mode','demo','--port',str(port)]
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');log=SCRATCH/('manual-server-'+stamp+'.log')
    with log.open('wb') as stream:
        process=subprocess.Popen(command,cwd=SOURCE,env=env,stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
    state=dict(pid=process.pid,port=port,url=f'http://127.0.0.1:{port}',database=str(DATABASE),command=command,log=str(log))
    save(STATE,state)
    deadline=time.monotonic()+30
    while time.monotonic()<deadline:
        if process.poll() is not None:raise RuntimeError('本轮服务启动失败，原日志保留')
        try:
            with urllib.request.urlopen(state['url']+'/api/system/status',timeout=1) as response:
                if response.status==200:break
        except OSError:time.sleep(.1)
    else:raise RuntimeError('本轮服务未就绪，保留状态和日志，请核对后stop')
    event('start',state)
    print('最新head恢复副本已启动：'+state['url']+'/login')
    print('主管理员：System_B；原主管理员（现普通成员）：System_Head。')
    if not quiet:
        private=json.loads((SOURCE/'instance/private-system.json').read_text(encoding='utf-8'))
        print('仅本轮虚构账号的内部口令（只在本机使用，不回贴聊天）：'+private['password'])
def stop():
    state,running=status()
    if not running:
        print('本轮指定服务已停止；未操作其他进程。');return
    subprocess.run(['taskkill','/PID',str(state['pid']),'/T','/F'],capture_output=True,env=clean_env(),check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    for _ in range(50):
        if not owning(state):break
        time.sleep(.1)
    assert not owning(state)
    event('stop',dict(pid=state['pid'],stopped=True));print('仅本轮指定PID服务已停止，数据库保留。')
def open_windows():
    state,running=status()
    if not running:raise RuntimeError('先start本轮服务')
    executable=next((p for p in [Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'),Path('C:/Program Files/Microsoft/Edge/Application/msedge.exe')] if p.exists()),None)
    if not executable:raise RuntimeError('未找到稳定Edge')
    for name in ['head','original']:
        profile=safe(SCRATCH/('manual-edge-'+name))
        subprocess.Popen([str(executable),'--new-window','--no-first-run','--no-default-browser-check','--user-data-dir='+str(profile),state['url']+'/login'],creationflags=subprocess.CREATE_NO_WINDOW)
    print('已打开两份专用Edge配置；分别使用System_B和System_Head，不使用个人浏览器配置。')
if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8');p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['start','status','stop','restart','open']);p.add_argument('--quiet',action='store_true');a=p.parse_args()
    if a.action=='start':start(a.quiet)
    elif a.action=='stop':stop()
    elif a.action=='status':status()
    elif a.action=='restart':
        previous=json.loads(STATE.read_text(encoding='utf-8')) if STATE.exists() else {}
        stop();start(a.quiet,previous.get('port'))
    else:open_windows()

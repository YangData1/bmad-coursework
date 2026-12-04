"""3.2人工检查专用虚构副本：版本校验、准备及限定PID启停，不复用技术测试后的库。"""
import argparse
from datetime import datetime,timezone
import hashlib,json,socket,subprocess,sys
from pathlib import Path
from verify_runtime import ROOT,wait_url,flags
from verify_bootstrap_runtime import clean_env
from verify_administration_demotion_runtime import prepare,state,serve,checked_workspace

LOCATION=ROOT/'.analysis/administration-demotion-manual-location.json'


def fingerprint(root,folder):
    return {p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (root/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}


def workspace(check=True):
    path=checked_workspace(Path(json.loads(LOCATION.read_text(encoding='utf-8'))['workspace']))
    if check:
        for folder in ['backend/app','backend/migrations','frontend/dist']:
            if fingerprint(ROOT,folder)!=fingerprint(path,folder):raise RuntimeError('副本版本不同，请停止后prepare新副本；旧库保留')
    return path


def own_process(path):
    record=path/'administration-demotion-process.json'
    if not record.exists():return None
    value=json.loads(record.read_text(encoding='utf-8'));pid=value['pid']
    if type(pid)is not int or pid<1:raise RuntimeError('无效PID')
    r=subprocess.run(['powershell.exe','-NoProfile','-Command',f'[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new(); Get-CimInstance Win32_Process -Filter "ProcessId = {pid}" | Select-Object ProcessId,CommandLine | ConvertTo-Json -Compress'],capture_output=True,text=True,encoding='utf-8',errors='replace',**flags())
    if r.returncode:raise RuntimeError('无法核验PID，拒绝操作')
    if not r.stdout.strip():return None
    command=json.loads(r.stdout).get('CommandLine') or ''
    if str(Path(__file__).resolve()) not in command or str(path) not in command or '--worker' not in command:raise RuntimeError('PID不属于本故事副本，拒绝操作')
    return value


def main():
    sys.stdout.reconfigure(encoding='utf-8');p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['prepare','start','stop','status','open-login','open-browser']);p.add_argument('--port',type=int,default=8032)
    p.add_argument('--profile',choices=['head','head-second','member','viewer','applicant'],default='head');p.add_argument('--worker',action='store_true');p.add_argument('--workspace',type=Path);a=p.parse_args()
    if a.worker:
        if a.action!='start' or a.workspace is None:raise RuntimeError('无效worker参数')
        serve(checked_workspace(a.workspace),'demo',a.port);return
    if a.action=='prepare':
        if LOCATION.exists() and own_process(workspace(False)):raise RuntimeError('先stop原副本')
        stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');output=ROOT/'.analysis'/('administration-demotion-manual-preparation-'+stamp);output.mkdir(parents=True,exist_ok=False)
        path=ROOT/'.analysis'/('review-isolated-administration-demotion-manual-'+stamp);prepare(path,output)
        LOCATION.write_text(json.dumps(dict(workspace=str(path),preparation_output=str(output)),ensure_ascii=False),encoding='utf-8')
        (output/'preparation.json').write_text(json.dumps(dict(state=state(path),human_checks=[],human_acceptance=None,real_mail_attempts=0),ensure_ascii=False,indent=2),encoding='utf-8')
        print('已准备新3.2虚构副本：唯一head、甲/长资料/候选普通成员、乙待审、两服务器及三类登记；没有任命，没有人工结果。');return
    path=workspace(a.action not in ['stop','status'])
    if a.action=='start':
        if not 1024<=a.port<=65535 or own_process(path):raise RuntimeError('端口无效或副本已运行')
        with socket.socket() as probe:probe.bind(('127.0.0.1',a.port))
        command=[sys.executable,str(Path(__file__).resolve()),'start','--worker','--workspace',str(path),'--port',str(a.port)]
        with (path/'manual-server.log').open('a',encoding='utf-8') as stream:process=subprocess.Popen(command,cwd=ROOT,env=clean_env(),stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT,**flags())
        (path/'administration-demotion-process.json').write_text(json.dumps(dict(pid=process.pid,port=a.port)),encoding='utf-8')
        wait_url(f'http://127.0.0.1:{a.port}/api/system/status')
        if process.poll()is not None or own_process(path)is None:raise RuntimeError('虚构副本启动失败，保留现场')
        print(f'3.2虚构副本已启动：http://127.0.0.1:{a.port}/login；只用本工具stop停止。')
    elif a.action=='stop':
        value=own_process(path)
        if value is None:print('本副本没有运行中的已核对进程。');return
        r=subprocess.run(['taskkill','/PID',str(value['pid']),'/T','/F'],capture_output=True,**flags())
        if r.returncode:raise RuntimeError('停止失败，保留现场')
        print('仅停止3.2已核对PID及其进程树，虚构数据库保留。')
    elif a.action=='open-login':subprocess.Popen(['notepad.exe',str(path/'private-login.json')],cwd=ROOT)
    elif a.action=='open-browser':
        value=own_process(path)
        if value is None:raise RuntimeError('先start本副本')
        edge=next((p for p in [Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'),Path('C:/Program Files/Microsoft/Edge/Application/msedge.exe')] if p.is_file()),None)
        if edge is None:raise RuntimeError('未找到稳定Edge')
        subprocess.Popen([str(edge),'--no-first-run','--no-default-browser-check',f'--user-data-dir={path/("edge-manual-"+a.profile)}',f'http://127.0.0.1:{value["port"]}/login'],cwd=ROOT)
    else:
        print(json.dumps(dict(workspace=str(path),process=own_process(path),state=state(path)),ensure_ascii=False,indent=2))


if __name__=='__main__':main()

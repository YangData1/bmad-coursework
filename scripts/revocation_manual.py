"""1.6本人检查工具：仅创建/启动本工具虚构隔离副本，不提供直接改库撤销。"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from urllib.request import urlopen
from urllib.error import HTTPError

from verify_runtime import ROOT, flags, free_port, server, wait_url, run
from verify_bootstrap_runtime import clean_env
from verify_revocation_runtime import checked_workspace, prepare, state

LOCATION=ROOT/'.analysis/revocation-manual-location.json'


def workspace():
    path=checked_workspace(Path(json.loads(LOCATION.read_text(encoding='utf-8'))['workspace']))
    for folder in ['backend/app','backend/migrations','frontend/dist']:
        def hashes(base):
            return {p.relative_to(base).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in (base/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
        if hashes(ROOT)!=hashes(path): raise RuntimeError('当前源码/构建与副本不一致，请另prepare；旧副本保留。')
    return path


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['prepare','start','status','open-login','open-browser','smoke'])
    parser.add_argument('--profile',choices=['head','member','target'],default='member')
    parser.add_argument('--port',type=int,default=8016);parser.add_argument('--output')
    args=parser.parse_args();env=clean_env()
    if args.action=='prepare':
        stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        output=Path(args.output).resolve() if args.output else ROOT/'.analysis'/('revocation-manual-'+stamp)
        if not (output.is_relative_to(ROOT/'evidence/acceptance/1.6') or output.is_relative_to(ROOT/'.analysis')):
            raise RuntimeError('只允许本故事证据或.analysis内的新目录。')
        output.mkdir(parents=True,exist_ok=False)
        path=ROOT/'.analysis'/('review-isolated-revocation-manual-'+stamp)
        prepare(path,output)
        run([sys.executable,str(ROOT/'scripts/verify_revocation_runtime.py'),'--approve-manual','--workspace',str(path)],path,env,output,'approve-original-apis')
        initial=state(path)
        assert all(seq[1]==0 for seq in initial['sequences'])
        LOCATION.write_text(json.dumps(dict(workspace=str(path),preparation_output=str(output)),ensure_ascii=False),encoding='utf-8')
        (output/'preparation.json').write_text(json.dumps(dict(observed_at=datetime.now(timezone.utc).isoformat(),
            initial=initial,mock_deliveries=7,real_mail_attempts=0,revocation_executed=False,human_acceptance=None,
            scope='原API/CLI及真实审核前置；所有撤销留本人在正式P10操作'),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print('虚构隔离前置已准备，MockSMTP7次/真实邮件0；尚未撤销或人工验收。请用open-login本机查看工具新生成的口令。')
        return
    path=workspace()
    if args.action=='open-login':
        # 仅用户显式执行此动作才打开新生成的虚构口令；不打印到聊天或证据。
        subprocess.Popen(['notepad.exe',str(path/'private-login.json')],cwd=ROOT)
    elif args.action=='open-browser':
        edge=next((p for p in [Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'),Path('C:/Program Files/Microsoft/Edge/Application/msedge.exe')] if p.is_file()),None)
        if edge is None: raise RuntimeError('未找到稳定Edge。')
        profile=path/('edge-manual-'+args.profile)
        # 用户显式请求打开可见窗口；三个本地配置独立，不加载日常Edge配置。
        subprocess.Popen([str(edge),'--no-first-run','--no-default-browser-check',f'--user-data-dir={profile}',
                          f'http://127.0.0.1:{args.port}/login'],cwd=ROOT)
    elif args.action=='status':
        print(json.dumps(state(path),ensure_ascii=False,indent=2))
    elif args.action=='smoke':
        output=Path(args.output).resolve();output.mkdir(parents=True,exist_ok=False)
        before=state(path);port=free_port()
        with server([sys.executable,str(ROOT/'scripts/verify_revocation_runtime.py'),'--serve','--workspace',str(path),'--mode','demo','--port',str(port)],path,env,output/'server.log'):
            base=f'http://127.0.0.1:{port}';wait_url(base+'/api/system/status')
            with urlopen(base+'/management/members') as response: assert response.status==200
            try: urlopen(base+'/api/management/members')
            except HTTPError as error: assert error.code==401
            else: raise AssertionError('匿名读取了成员资料')
        assert state(path)==before
        (output/'results.json').write_text(json.dumps(dict(normal_demo_started=True,anonymous_management_status=401,
            business_unchanged=True,human_acceptance=None,real_mail_attempts=0),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print('机器启动检查通过，业务状态不变；不是A本人检查。')
    else:
        print(f'虚构隔离库/MockSMTP；打开 http://127.0.0.1:{args.port}/login ，Ctrl+C停止。',flush=True)
        subprocess.run([sys.executable,str(ROOT/'scripts/verify_revocation_runtime.py'),'--serve','--workspace',str(path),'--mode','demo','--port',str(args.port)],cwd=path,env=env,check=True,**flags())


if __name__=='__main__': main()

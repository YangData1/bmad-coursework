"""1.9本人检查辅助；只连接本故事新建虚构副本和MockSMTP，反馈另记。"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from verify_runtime import ROOT, free_port, server, wait_url
from verify_bootstrap_runtime import clean_env
from verify_password_reset_runtime import prepare, state, serve, checked_workspace

LOCATION = ROOT / '.analysis/password-reset-manual-location.json'


def workspace():
    location = json.loads(LOCATION.read_text(encoding='utf-8'))
    path = checked_workspace(Path(location['workspace']))
    for folder in ['backend/app','backend/migrations','frontend/dist']:
        def hashes(base):
            return {p.relative_to(base).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in (base/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
        if hashes(ROOT)!=hashes(path):
            raise RuntimeError('源码/构建已变化，请另prepare；旧副本保持。')
    return path


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['prepare','start','status','open-login','open-inbox','open-browser','smoke','mail-accepted','mail-failed','mail-unknown'])
    p.add_argument('--profile',choices=['head','old1','old2','resetter'],default='resetter')
    p.add_argument('--port',type=int,default=8019);p.add_argument('--output')
    args=p.parse_args()
    if args.action=='prepare':
        stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        output=Path(args.output).resolve() if args.output else ROOT/'.analysis'/('password-reset-manual-'+stamp)
        if not (output.is_relative_to(ROOT/'evidence/acceptance/1.9') or output.is_relative_to(ROOT/'.analysis')):
            raise RuntimeError('仅允许本故事新证据目录或.analysis。')
        output.mkdir(parents=True,exist_ok=False)
        path=ROOT/'.analysis'/('review-isolated-password-reset-manual-'+stamp)
        prepare(path,output)
        LOCATION.write_text(json.dumps(dict(workspace=str(path),preparation_output=str(output)),ensure_ascii=False),encoding='utf-8')
        (output/'preparation.json').write_text(json.dumps(dict(observed_at=datetime.now(timezone.utc).isoformat(),
            initial=state(path),setup='虚构原API/CLI/审核；未重置/撤销/换邮箱',real_mail_attempts=0,
            mock_registration_deliveries=5,human_checks=[],human_acceptance=None),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print('新建本故事隔离副本，MockSMTP；业务操作留待本人执行，新生成工具口令仅在本机open-login查看。')
        return
    path=workspace()
    if args.action.startswith('mail-'):
        value=args.action.removeprefix('mail-')
        (path/'private-password-reset-control.json').write_text(json.dumps(dict(send_state=value)),encoding='utf-8')
        print('仅本故事MockSMTP结果切为'+value+'，不会连接真实SMTP或发送邮件。')
    elif args.action in {'open-login','open-inbox'}:
        file=path/('private-login.json' if args.action=='open-login' else 'private-password-reset-inbox.json')
        if not file.exists(): raise RuntimeError('尚无Mock邮件，请先在隔离页面获取验证码。')
        # 仅由本人显式调用才打开；不打印秘密到聊天或证据。
        subprocess.Popen(['notepad.exe',str(file)],cwd=ROOT)
    elif args.action=='open-browser':
        edge=next((x for x in [Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'),Path('C:/Program Files/Microsoft/Edge/Application/msedge.exe')] if x.is_file()),None)
        if edge is None: raise RuntimeError('未找到稳定Edge。')
        subprocess.Popen([str(edge),'--no-first-run','--no-default-browser-check',f'--user-data-dir={path/("edge-manual-"+args.profile)}',f'http://127.0.0.1:{args.port}/login'],cwd=ROOT)
    elif args.action=='status':
        print(json.dumps(state(path),ensure_ascii=False,indent=2))
    elif args.action=='smoke':
        output=Path(args.output).resolve()
        if not output.is_relative_to(ROOT/'evidence/acceptance/1.9'): raise RuntimeError('仅允许本故事新smoke目录。')
        output.mkdir(parents=True,exist_ok=False);before=state(path);port=free_port()
        command=[sys.executable,str(Path(__file__).resolve()),'start','--port',str(port)]
        with server(command,ROOT,clean_env(),output/'server.log'):
            wait_url(f'http://127.0.0.1:{port}/api/system/status')
        assert state(path)==before
        (output/'results.json').write_text(json.dumps(dict(normal_demo_started=True,business_unchanged=True,
            real_mail_attempts=0,human_acceptance=None),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print('本故事新人工副本正常demo启动smoke通过，业务未改，不是本人验收。')
    else:
        print(f'仅虚构隔离库/MockSMTP：http://127.0.0.1:{args.port}/login 。当前进程直接运行服务，Ctrl+C停止；同库重启。',flush=True)
        try: serve(path,'demo',args.port)
        except KeyboardInterrupt: print('本次隔离服务已停止。')


if __name__=='__main__': main()

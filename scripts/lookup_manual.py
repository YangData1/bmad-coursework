"""故事1.5人工检查助手；仅本工具虚构隔离副本，不加载个人配置。"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from verify_runtime import ROOT, flags
from verify_bootstrap_runtime import clean_env
from verify_lookup_runtime import checked_workspace, controlled, inspect

LOCATION = ROOT / '.analysis/lookup-manual-location.json'


def workspace():
    path = checked_workspace(Path(json.loads(LOCATION.read_text(encoding='utf-8'))['workspace']))
    for folder in ['backend/app','backend/migrations','frontend/dist']:
        current={p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                 for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
        copied={p.relative_to(path).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in (path/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
        if current != copied: raise RuntimeError('当前源码/构建与人工副本不一致，请重新prepare，旧副本保留。')
    return path


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare','start','status','open-login','target-revoke','query-revoke'])
    parser.add_argument('--port',type=int,default=8015)
    args=parser.parse_args()
    if args.action == 'prepare':
        stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        output=ROOT/'.analysis'/('lookup-manual-preparation-'+stamp)
        result=subprocess.run([sys.executable,str(ROOT/'scripts/verify_lookup_runtime.py'),'--prepare-manual','--output',str(output)],cwd=ROOT,env=clean_env(),capture_output=True,text=True,encoding='utf-8',**flags())
        output.parent.mkdir(exist_ok=True)
        (output.parent/('lookup-manual-preparation-'+stamp+'.log')).write_text(result.stdout+result.stderr,encoding='utf-8')
        if result.returncode: raise RuntimeError('隔离准备失败，见.analysis下本轮日志；旧轮保留。')
        path=workspace()
        state=inspect(path)
        assert [r['membership_status'] for r in state['accounts']] == ['active','active','active','active','none','active','none']
        print('虚构隔离前置已准备：head及四名有效普通成员、pending及未申请账号；MockSMTP7次，真实邮件0。')
        return
    path=workspace()
    if args.action == 'open-login':
        # 用户显式运行才打开本工具生成的虚构口令；不输出到终端/聊天/证据。
        subprocess.Popen(['notepad.exe',str(path/'private-login.json')],cwd=ROOT)
    elif args.action == 'status':
        state=inspect(path)
        print(json.dumps(dict(accounts=state['accounts'],profile_count=len(state['profiles']),head=state['head']),ensure_ascii=False,indent=2))
    elif args.action in {'target-revoke','query-revoke'}: controlled(path,args.action)
    else:
        print(f'仅虚构隔离库/MockSMTP；打开 http://127.0.0.1:{args.port}/login ，Ctrl+C停止。',flush=True)
        subprocess.run([sys.executable,str(ROOT/'scripts/verify_lookup_runtime.py'),'--serve','--workspace',str(path),'--mode','demo','--port',str(args.port)],cwd=ROOT,env=clean_env(),check=True)


if __name__ == '__main__': main()

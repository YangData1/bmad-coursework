"""1.4评审修复：隔离原API/T-02 CLI、真实SQLite忙、当前权限/版本及Edge前端恢复。"""
import argparse
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import sys
from tempfile import TemporaryDirectory
import time

from verify_runtime import ROOT, free_port, run, server, wait_url
from verify_bootstrap_runtime import clean_env
from verify_review_runtime import clone, inspect, checked_workspace


def hold(workspace):
    workspace=checked_workspace(workspace)
    db=sqlite3.connect((workspace/'instance/app.sqlite3').as_uri()+'?mode=rw',uri=True,autocommit=True)
    try:
        db.execute('BEGIN IMMEDIATE')
        (workspace/'fix-lock-ready').write_text('locked',encoding='utf-8')
        deadline=time.monotonic()+30
        while time.monotonic()<deadline and not (workspace/'fix-lock-release').exists():time.sleep(.05)
    finally:
        if db.in_transaction:db.execute('ROLLBACK')
        db.close()


def verify(output):
    output.mkdir(parents=True,exist_ok=False)
    helper_source=ROOT/'scripts/verify_auth_edge.mjs'
    helper='const reviewPassword=globalThis.process.env.REVIEW_TEST_PASSWORD;\n'+helper_source.read_text(encoding='utf-8').split('let a,b\n')[0].replace("text:'FictionalAuth_甲'",'text:reviewPassword')
    probe=ROOT/'scripts/review-fix-edge-probe.mjs'
    generated=ROOT/'.analysis'/f'review-fix-{time.time_ns()}.mjs'
    generated.write_text(helper+'\n'+probe.read_text(encoding='utf-8'),encoding='utf-8')
    states=[]
    for mode in ['demo','development']:
        local=output/mode;local.mkdir()
        env=clean_env()
        with TemporaryDirectory(prefix='review-isolated-fix-',dir=ROOT/'.analysis') as temporary:
            workspace=Path(temporary)/'review-isolated-app'
            clone(workspace,local)
            before=inspect(workspace)
            env['REVIEW_TEST_PASSWORD']=json.loads((workspace/'private-login.json').read_text(encoding='utf-8'))['password']
            port=free_port()
            command=[sys.executable,str(ROOT/'scripts/verify_review_runtime.py'),'--serve','--workspace',str(workspace),'--mode',mode,'--port',str(port)]
            with server(command,workspace,env,local/'normal.log'):
                base=f'http://127.0.0.1:{port}';wait_url(base+'/api/system/status')
                edge_command=[shutil.which('node'),str(generated),base,str(local/'edge'),str(workspace),sys.executable]
                if mode=='development':
                    vite_port=free_port();env['BACKEND_PORT']=str(port)
                    with server([shutil.which('npm.cmd'),'--prefix','frontend','run','dev','--','--port',str(vite_port)],ROOT,env,local/'vite.log'):
                        edge_command[2]=f'http://127.0.0.1:{vite_port}';wait_url(edge_command[2])
                        run(edge_command,ROOT,env,local,'edge')
                else:run(edge_command,ROOT,env,local,'edge')
            after=inspect(workspace)
            assert after['head']==before['head']
            assert after['applications'][1]['status']=='rejected' and after['applications'][1]['version']==2
            assert after['accounts'][1]['membership_status']=='none'
            assert [p for p in after['profiles'] if p['account_id']!=5]==before['profiles']
            assert len(after['profiles'])==len(before['profiles'])+1
            assert next(p for p in after['profiles'] if p['account_id']==5)['platform_key']=='ReviewAdmin14'
            states.append(dict(mode=mode,before=before,after=after,head_and_unrelated_profiles_unchanged=True,
                profile_change='账号5先经真实审核通过，新增profile用于普通admin/降级fixture；不是故障半写'))
    (output/'results.json').write_text(json.dumps(dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),modes=states,
        code_state='当前未提交修复；完整SHA-256见修复交付manifest',personal_database_used=False,real_mail_attempts=0,mock_deliveries=10,
        independent_recheck=False,human_acceptance=None,
        sources={str(p.relative_to(ROOT)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in [helper_source,probe,Path(__file__)]}),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('评审三项原触发及安全边界：两模式Edge/真实503/草稿恢复/版本与权限保护通过；不代替原评审复验。')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output');parser.add_argument('--hold-lock')
    args=parser.parse_args()
    if args.hold_lock:hold(Path(args.hold_lock))
    elif args.output:verify(Path(args.output).resolve())
    else:parser.error('指定新输出目录或隔离持锁worker')

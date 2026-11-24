"""1.6隔离真实撤销两模式运行；原API/CLI前置，绝不加载个人配置或真实SMTP。"""

import argparse
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_runtime import ROOT, free_port, run, server, wait_url
from verify_bootstrap_runtime import clean_env
from verify_review_runtime import clone, checked_workspace, isolated_app, inspect


def state(workspace):
    result = inspect(workspace)
    with closing(sqlite3.connect(checked_workspace(workspace)/'instance/app.sqlite3')) as db:
        result['sequences'] = db.execute('SELECT id,revocation_seq,demotion_seq FROM accounts ORDER BY id').fetchall()
        result['business_tables'] = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    return result


def prepare(workspace, output):
    clone(workspace, output)
    run([sys.executable,str(ROOT/'scripts/verify_lookup_runtime.py'),'--prepare-long','--workspace',str(workspace)],
        workspace,clean_env(),output,'extra-original-apis')


def approve(workspace):
    # 仅人工前置；正式运行用Edge实际审核。没有撤销数据库fixture。
    app=isolated_app(workspace,'demo')
    private=json.loads((workspace/'private-login.json').read_text(encoding='utf-8'))
    c=app.test_client()
    def post(path,body):
        token=c.get('/api/auth/csrf').json['data']['csrf_token']
        r=c.post(path,json=body,headers={'X-CSRFToken':token})
        assert r.status_code==200,r.json['code']
    post('/api/auth/login',dict(identifier='Review_主管',password=private['password']))
    for target in [2,3,4,6]:
        post(f'/api/management/members/applications/{target}/review',dict(decision='approved',reason='',expected_version=1))
    print('虚构成员由正式审核API获批，尚无撤销；真实邮件0。')


def verify(output):
    output.mkdir(parents=True,exist_ok=False)
    env=clean_env();results=[]
    for mode in ['demo','development']:
        with TemporaryDirectory(prefix='review-isolated-revocation-',dir=ROOT/'.analysis') as directory:
            workspace=Path(directory)/'review-isolated-app';local=output/mode;local.mkdir()
            prepare(workspace,local);before=state(workspace)
            private=json.loads((workspace/'private-login.json').read_text(encoding='utf-8'))
            env['REVIEW_TEST_PASSWORD']=private['password'];port=free_port()
            with server([sys.executable,str(Path(__file__).resolve()),'--serve','--workspace',str(workspace),'--mode',mode,'--port',str(port)],workspace,env,local/'normal.log'):
                base=f'http://127.0.0.1:{port}';wait_url(base+'/api/system/status')
                args=[shutil.which('node'),'scripts/verify_revocation_edge.mjs']
                if mode=='development':
                    vite=free_port();env['BACKEND_PORT']=str(port)
                    with server([shutil.which('npm.cmd'),'--prefix','frontend','run','dev','--','--port',str(vite)],ROOT,env,local/'vite.log'):
                        browser=f'http://127.0.0.1:{vite}';wait_url(browser)
                        run(args+[browser,str(local/'edge'),str(workspace),sys.executable],ROOT,env,local,'edge')
                else: run(args+[base,str(local/'edge'),str(workspace),sys.executable],ROOT,env,local,'edge')
            after=state(workspace)
            assert before['head']==after['head']
            assert after['sequences'][1][1]==after['sequences'][2][1]==1
            assert after['accounts'][1]['membership_status']=='active' and after['accounts'][2]['membership_status']=='revoked'
            assert all(a['auth_version']==1 for a in after['accounts'])
            assert 'servers' not in after['business_tables'] and 'registrations' not in after['business_tables']
            with server([sys.executable,str(Path(__file__).resolve()),'--serve','--workspace',str(workspace),'--mode',mode,'--port',str(port)],workspace,env,local/'restart.log'):
                wait_url(base+'/api/system/status');assert state(workspace)==after
            results.append(dict(mode=mode,before=before,after=after,restart_persistent=True))
    result=dict(observed_at=datetime.now(timezone.utc).isoformat(),baseline_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        python=sys.version,sqlite=sqlite3.sqlite_version,modes=results,
        locks={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ['uv.lock','frontend/package-lock.json']},
        setup='原注册/验证/登录/申请API→T-02真实CLI→Edge审核→P10正式撤销→原账号重申拒绝补正重审',
        revocation_fixture_used=False,personal_database_used=False,real_mail_attempts=0,mock_deliveries=14,
        independent_review=False,human_acceptance=None)
    (output/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('1.6两模式正式撤销、真实重申重审、旧页与重启核对通过。')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output');p.add_argument('--workspace')
    p.add_argument('--serve',action='store_true');p.add_argument('--approve-manual',action='store_true')
    p.add_argument('--mode',choices=['demo','development'],default='demo');p.add_argument('--port',type=int,default=8016)
    a=p.parse_args()
    if a.serve:
        from waitress import serve
        serve(isolated_app(Path(a.workspace),a.mode),host='127.0.0.1',port=a.port)
    elif a.approve_manual: approve(checked_workspace(Path(a.workspace)))
    elif a.output: verify(Path(a.output).resolve())
    else: p.error('指定新输出目录或隔离运行参数')

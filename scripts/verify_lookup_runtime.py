"""1.5隔离两模式浏览器自检/人工前置；复用已交付API、CLI及运行工具。"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_runtime import ROOT, free_port, run, server, wait_url
from verify_bootstrap_runtime import clean_env
from verify_review_runtime import clone, checked_workspace, isolated_app, inspect

LONG_PLATFORM = '<img src=x onerror=alert(1)>_' + '长账号' * 28
LONG_GROUP = '<script>fictional</script>明确虚构课题组' + '完整长文本' * 36
LONG_EMAIL = 'long.' + 'x' * 50 + '@fictional-long-contact.example.org'


def prepare_long(workspace):
    app = isolated_app(workspace, 'bootstrap')
    private = json.loads((workspace/'private-login.json').read_text(encoding='utf-8'))
    client = app.test_client()
    def post(path, body):
        token = client.get('/api/auth/csrf').json['data']['csrf_token']
        response = client.post('/api/'+path, json=body, headers={'X-CSRFToken': token})
        assert response.status_code == 200, response.json['code']
        return response.json['data']
    flow=post('auth/register/start',dict(login_name='Lookup_长邮箱',email=LONG_EMAIL,password=private['password']))
    code=re.search(r'验证码：([0-9]{6})',app.extensions['mail'].deliveries[-1]['body']).group(1)
    post('auth/register/complete',{k:flow[k] for k in ('flow_id','flow_token','generation','submission_version','email')}|{'code':code})
    post('auth/login',dict(identifier='Lookup_长邮箱',password=private['password']))
    post('me/membership-application',dict(platform_account=LONG_PLATFORM,research_group=LONG_GROUP,expected_version=None))
    client=app.test_client()
    flow=post('auth/register/start',dict(login_name='Lookup_未申请',email='lookup-none15@example.org',password=private['password']))
    code=re.search(r'验证码：([0-9]{6})',app.extensions['mail'].deliveries[-1]['body']).group(1)
    post('auth/register/complete',{k:flow[k] for k in ('flow_id','flow_token','generation','submission_version','email')}|{'code':code})
    print('长邮箱/HTML特殊字符本人申请及未申请虚构账号：经原注册/验证API新增，MockSMTP2次。')


def controlled(workspace, action):
    """未来1.6未交付；仅已真实审核成员的受控状态，不冒充真实撤销。"""
    path = checked_workspace(workspace) / 'instance/app.sqlite3'
    with sqlite3.connect(path) as db:
        target = 3 if action == 'target-revoke' else 2
        row = db.execute('SELECT membership_status,management_role FROM accounts WHERE id=?', (target,)).fetchone()
        assert row == ('active', 'member')
        db.execute("UPDATE accounts SET membership_status='revoked',revocation_seq=revocation_seq+1 WHERE id=?", (target,))
    print('明确受控撤销状态，仅隔离副本；非1.6真实业务。')


def prepare_members(workspace):
    app = isolated_app(workspace, 'demo')
    from verify_review_runtime import NAMES
    private = json.loads((workspace / 'private-login.json').read_text(encoding='utf-8'))
    client = app.test_client()
    def post(path, body):
        token = client.get('/api/auth/csrf').json['data']['csrf_token']
        response = client.post(path, json=body, headers={'X-CSRFToken': token})
        assert response.status_code == 200, response.json['code']
    post('/api/auth/login', dict(identifier=NAMES[0], password=private['password']))
    for target in [2, 3, 4, 6]:
        post(f'/api/management/members/applications/{target}/review', dict(decision='approved',reason='',expected_version=1))
    print('人工前置经已交付审核API批准甲、乙、长资料和长邮箱；无approved fixture。')


def verify(output):
    output.mkdir(parents=True, exist_ok=False)
    env = clean_env()
    results = []
    for mode in ['demo', 'development']:
        with TemporaryDirectory(prefix='review-isolated-lookup-', dir=ROOT/'.analysis') as temporary:
            workspace = Path(temporary) / 'review-isolated-app'
            local = output / mode
            local.mkdir()
            clone(workspace, local)
            run([sys.executable,str(Path(__file__).resolve()),'--prepare-long','--workspace',str(workspace)],workspace,env,local,'long-original-apis')
            before = inspect(workspace)
            private = json.loads((workspace/'private-login.json').read_text(encoding='utf-8'))
            env['REVIEW_TEST_PASSWORD'] = private['password']
            port = free_port()
            with server([sys.executable, str(Path(__file__).resolve()), '--serve', '--workspace', str(workspace), '--mode', mode, '--port', str(port)], workspace, env, local/'normal.log'):
                base = f'http://127.0.0.1:{port}'
                wait_url(base+'/api/system/status')
                args = [shutil.which('node'), 'scripts/verify_lookup_edge.mjs']
                if mode == 'development':
                    vite = free_port(); env['BACKEND_PORT'] = str(port)
                    with server([shutil.which('npm.cmd'),'--prefix','frontend','run','dev','--','--port',str(vite)], ROOT, env, local/'vite.log'):
                        browser_base = f'http://127.0.0.1:{vite}'
                        wait_url(browser_base)
                        run(args+[browser_base,str(local/'edge'),str(workspace),sys.executable],ROOT,env,local,'edge')
                else:
                    run(args+[base,str(local/'edge'),str(workspace),sys.executable],ROOT,env,local,'edge')
            after = inspect(workspace)
            assert before['head'] == after['head']
            assert [row['membership_status'] for row in after['accounts']] == ['active','revoked','revoked','active','none','active','none']
            assert len(after['profiles']) == 5
            assert all(row['auth_version'] == 1 for row in after['accounts'])
            with server([sys.executable,str(Path(__file__).resolve()),'--serve','--workspace',str(workspace),'--mode',mode,'--port',str(port)],workspace,env,local/'restart.log'):
                wait_url(base+'/api/system/status')
                assert inspect(workspace) == after
            results.append(dict(mode=mode,before=before,after=after,restart_persistent=True))
    (output/'results.json').write_text(json.dumps(dict(
        observed_at=datetime.now(timezone.utc).isoformat(), baseline_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        python=sys.version, sqlite=sqlite3.sqlite_version, modes=results,
        locks={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ['uv.lock','frontend/package-lock.json']},
        mock_deliveries=14, real_mail_attempts=0, personal_database_used=False,
        setup='原注册/登录/申请API→T-02真实CLI→Edge真实审核四成员→独立成员查找',
        controlled_states='目标和查询者撤销仅明确受控状态，不等同1.6真实撤销',
        independent_review=False, human_acceptance=None),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('1.5开发/构建同源模式，真实审核和共享查找、Edge及重启通过。')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output'); parser.add_argument('--workspace')
    parser.add_argument('--serve',action='store_true'); parser.add_argument('--prepare-manual',action='store_true')
    parser.add_argument('--prepare-members',action='store_true')
    parser.add_argument('--prepare-long',action='store_true')
    parser.add_argument('--fixture',choices=['target-revoke','query-revoke'])
    parser.add_argument('--mode',choices=['demo','development'],default='demo'); parser.add_argument('--port',type=int,default=8015)
    args = parser.parse_args()
    if args.serve:
        from waitress import serve
        serve(isolated_app(Path(args.workspace),args.mode),host='127.0.0.1',port=args.port)
    elif args.fixture: controlled(Path(args.workspace),args.fixture)
    elif args.prepare_members: prepare_members(Path(args.workspace))
    elif args.prepare_long: prepare_long(Path(args.workspace))
    elif args.prepare_manual:
        output=Path(args.output).resolve(); output.mkdir(parents=True,exist_ok=False)
        workspace=ROOT/'.analysis'/('review-isolated-lookup-manual-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
        clone(workspace,output)
        run([sys.executable,str(Path(__file__).resolve()),'--prepare-long','--workspace',str(workspace)],workspace,clean_env(),output,'long-original-apis')
        run([sys.executable,str(Path(__file__).resolve()),'--prepare-members','--workspace',str(workspace)],workspace,clean_env(),output,'approve-original-apis')
        (ROOT/'.analysis/lookup-manual-location.json').write_text(json.dumps(dict(workspace=str(workspace)),ensure_ascii=False),encoding='utf-8')
        print('人工前置已准备；位置在.analysis/lookup-manual-location.json；口令仅该隔离副本private-login.json本机查看。')
    elif args.output: verify(Path(args.output).resolve())
    else: parser.error('指定--output新目录或隔离worker参数')

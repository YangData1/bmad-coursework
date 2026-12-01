"""2.2新虚构隔离副本/MockSMTP，正常两模式、真实Edge及同库重启。"""
import argparse
from contextlib import closing
from datetime import datetime, timezone, timedelta
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_runtime import ROOT, free_port, run, server, wait_url
from verify_bootstrap_runtime import clean_env
from verify_review_runtime import clone, isolated_app, checked_workspace, NAMES


def setup_extra(workspace):
    app = isolated_app(workspace, 'development')
    password = json.loads((workspace / 'private-login.json').read_text(encoding='utf-8'))['password']
    client = app.test_client()
    def post(path, body):
        token = client.get('/api/auth/csrf').json['data']['csrf_token']
        response = client.post('/api/' + path, json=body, headers={'X-CSRFToken': token})
        assert response.status_code in [200, 201], response.json['code']
        return response.json['data']
    post('auth/login', {'identifier': NAMES[0], 'password': password})
    with closing(sqlite3.connect(workspace / 'instance/app.sqlite3')) as db:
        targets = db.execute('SELECT account_id FROM membership_applications WHERE status=\'pending\'').fetchall()
    for target in targets:
        post(f'management/members/applications/{target[0]}/review', {'decision': 'approved', 'expected_version': 1, 'reason': ''})
    names = [
        '虚构完整服务器 <script>window.badUsage=true</script> A  B ' + '长名称' * 30,
        '虚构具体预计服务器', '虚构未知结果核对服务器', '虚构切换目标服务器',
        '虚构读取失败服务器', '虚构预计到时服务器', '虚构停用前置服务器',
    ]
    servers = [post('management/servers', {'name': name, 'description': '仅供2.2隔离检查，不连接AutoDL'})['server'] for name in names]
    # 仅创建端拒绝检查的合法停用前置；没有生产停用操作，不计2.7完成。
    with closing(sqlite3.connect(workspace / 'instance/app.sqlite3')) as db:
        db.execute('UPDATE servers SET enabled=0 WHERE id=?', (servers[-1]['id'],)); db.commit()
    (workspace / 'usage-targets.json').write_text(json.dumps(servers, ensure_ascii=False), encoding='utf-8')
    restricted = []
    for index, label in enumerate(['未申', '待审', '未过']):
        own = app.test_client()
        def own_post(path, body):
            token = own.get('/api/auth/csrf').json['data']['csrf_token']
            response = own.post('/api/' + path, json=body, headers={'X-CSRFToken': token})
            assert response.status_code == 200, response.json['code']
            return response.json['data']
        name, address = 'Usage_' + label, f'usage-restricted-{index}@example.org'
        flow = own_post('auth/register/start', {'login_name': name, 'email': address, 'password': password})
        code = re.search(r'验证码：([0-9]{6})', app.extensions['mail'].deliveries[-1]['body']).group(1)
        own_post('auth/register/complete', {key: flow[key] for key in ['flow_id', 'flow_token', 'generation', 'submission_version', 'email']} | {'code': code})
        account = own_post('auth/login', {'identifier': name, 'password': password})['account']
        if index:
            own_post('me/membership-application', {'platform_account': f'UsageRestricted{index}', 'research_group': '虚构未批准', 'expected_version': None})
        if index == 2:
            post(f'management/members/applications/{account["account_id"]}/review', {'decision': 'rejected', 'expected_version': 1, 'reason': '虚构核对不符'})
        restricted.append({'name': name, 'account_id': account['account_id'], 'state': ['none', 'pending', 'rejected'][index]})
    (workspace / 'usage-restricted.json').write_text(json.dumps(restricted, ensure_ascii=False), encoding='utf-8')
    print('2.2虚构前置：真实审核4成员、新增7服务器，另注册未申/待审/未过三账号；停用1项仅测试前置；SMTP真实0。')


def reset_member(workspace):
    app = isolated_app(workspace, 'development')
    client = app.test_client()
    def post(action, body):
        token = client.get('/api/auth/csrf').json['data']['csrf_token']
        response = client.post('/api/auth/password-reset/' + action, json=body, headers={'X-CSRFToken': token})
        assert response.status_code == 200, response.json['code']
        return response.json['data']
    flow = post('start', {'email': 'review-fictional-1@example.org'})
    code = re.search(r'验证码：([0-9]{6})', app.extensions['mail'].deliveries[-1]['body']).group(1)
    grant = post('verify', {key: flow[key] for key in ['flow_id', 'flow_token', 'generation', 'submission_version', 'email']} | {'code': code})
    post('complete', {'reset_grant': grant['reset_grant'], 'password': '虚构重置Usage_22'})
    print('2.2隔离既有API完成Mock找回；秘密不输出，真实SMTP 0。')


def serve(workspace, mode, port):
    from waitress import serve as waitress
    app = isolated_app(workspace, mode)
    waitress(app, host='127.0.0.1', port=port)


def state(workspace):
    with closing(sqlite3.connect(checked_workspace(workspace) / 'instance/app.sqlite3')) as db:
        db.row_factory = sqlite3.Row
        assert db.execute('PRAGMA foreign_key_check').fetchall() == []
        return {name: [dict(row) for row in db.execute(sql)] for name, sql in {
            'registrations': 'SELECT * FROM registrations ORDER BY id',
            'servers': 'SELECT * FROM servers ORDER BY id',
            'accounts': 'SELECT id,login_name,membership_status,management_role,auth_version FROM accounts ORDER BY id',
            'head': 'SELECT * FROM administration_head',
        }.items()}


def prepare(workspace, output):
    clone(workspace, output)
    run([sys.executable, str(Path(__file__).resolve()), '--setup-extra', '--workspace', str(workspace)],
        workspace, clean_env(), output, 'usage-extra-apis')


def verify(output):
    output.mkdir(parents=True, exist_ok=False)
    (ROOT / '.analysis').mkdir(exist_ok=True)
    results = []
    for mode in ['demo', 'development']:
        with TemporaryDirectory(prefix='review-isolated-usage-', dir=ROOT / '.analysis') as temporary:
            workspace = Path(temporary) / 'review-isolated-app'
            local = output / mode; local.mkdir()
            prepare(workspace, local)
            env = clean_env()
            env['USAGE_TEST_PASSWORD'] = json.loads((workspace / 'private-login.json').read_text(encoding='utf-8'))['password']
            port = free_port()
            command = [sys.executable, str(Path(__file__).resolve()), '--serve', '--workspace', str(workspace), '--mode', mode, '--port', str(port)]
            before = state(workspace)
            with server(command, workspace, env, local / 'normal.log'):
                base = f'http://127.0.0.1:{port}'; wait_url(base + '/api/system/status')
                edge = [shutil.which('node'), 'scripts/verify_usage_registration_edge.mjs']
                args = [str(local / 'edge'), str(workspace), sys.executable]
                if mode == 'development':
                    vite_port = free_port(); env['BACKEND_PORT'] = str(port)
                    with server([shutil.which('npm.cmd'), '--prefix', 'frontend', 'run', 'dev', '--', '--port', str(vite_port)], ROOT, env, local / 'vite.log'):
                        vite = f'http://127.0.0.1:{vite_port}'; wait_url(vite)
                        run(edge + [vite] + args, ROOT, env, local, 'edge')
                else:
                    run(edge + [base] + args, ROOT, env, local, 'edge')
            after = state(workspace)
            assert after['head'] == before['head']
            assert len(after['registrations']) >= 6
            with server(command, workspace, env, local / 'restart.log'):
                wait_url(base + '/api/system/status')
                run(edge + [base] + args + ['--restart'], ROOT, env, local, 'edge-restart')
                assert state(workspace) == after
            results.append({'mode': mode, 'before': before, 'after': after, 'restart_persistent': True})
    result = {'observed_at': datetime.now(timezone(timedelta(hours=8))).isoformat(),
              'baseline': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
              'python': sys.version, 'sqlite': sqlite3.sqlite_version,
              'locks': {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in ['uv.lock', 'frontend/package-lock.json']},
              'modes': results, 'personal_database_used': False, 'real_mail_attempts': 0,
              'human_acceptance': None, 'independent_review': False}
    (output / 'results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('2.2两模式/Edge/真实业务及重启验证通过。')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path)
    parser.add_argument('--workspace', type=Path)
    parser.add_argument('--mode', choices=['demo', 'development'], default='demo')
    parser.add_argument('--port', type=int, default=8022)
    for flag in ['setup-extra', 'serve', 'reset-member']:
        parser.add_argument('--' + flag, action='store_true')
    args = parser.parse_args()
    if args.workspace is not None: args.workspace = checked_workspace(args.workspace)
    if args.setup_extra: setup_extra(args.workspace)
    elif args.reset_member: reset_member(args.workspace)
    elif args.serve: serve(args.workspace, args.mode, args.port)
    else: verify(args.output.resolve())

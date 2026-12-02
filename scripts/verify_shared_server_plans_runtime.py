"""2.3虚构隔离API/CLI前置、两模式真实Edge和同库重启；不读取主项目配置。"""
import argparse
from contextlib import closing
from datetime import datetime, timezone, timedelta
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
from verify_review_runtime import clone, isolated_app, checked_workspace, NAMES, PLATFORMS, GROUPS
from verify_usage_registration_runtime import state, serve

NEW_PASSWORD = '虚构共享重置_23'


def actor(app, identifier, password):
    client = app.test_client()
    def post(route, body):
        token = client.get('/api/auth/csrf').json['data']['csrf_token']
        response = client.post('/api/' + route, json=body, headers={'X-CSRFToken': token})
        if response.status_code not in [200, 201]:
            raise RuntimeError('2.3隔离API失败：' + response.json['code'])
        return response.json['data']
    post('auth/login', dict(identifier=identifier, password=password))
    return client, post


def setup_extra(workspace):
    app = isolated_app(workspace, 'development')
    password = json.loads((workspace / 'private-login.json').read_text(encoding='utf-8'))['password']
    _, post = actor(app, NAMES[0], password)
    with closing(sqlite3.connect(workspace / 'instance/app.sqlite3')) as db:
        targets = db.execute("SELECT account_id FROM membership_applications WHERE status='pending'").fetchall()
    for target in targets:
        post(f'management/members/applications/{target[0]}/review', dict(decision='approved', expected_version=1, reason=''))
    names = ['虚构共享完整服务器 <script>window.badShared=true</script> ' + '长完整名称' * 20,
             '虚构共享另一目标', '虚构共享真实空目标', '虚构共享预计到时目标']
    servers = [post('management/servers', dict(name=name, description='2.3虚构人工计划；不连接AutoDL'))['server'] for name in names]
    restricted = []
    for index, label in enumerate(['未申', '待审', '未过']):
        client = app.test_client()
        def register_post(route, body):
            token = client.get('/api/auth/csrf').json['data']['csrf_token']
            result = client.post('/api/' + route, json=body, headers={'X-CSRFToken': token})
            if result.status_code != 200: raise RuntimeError(result.json['code'])
            return result.json['data']
        name, email = 'Shared_' + label, f'shared-restricted-{index}@example.org'
        flow = register_post('auth/register/start', dict(login_name=name, email=email, password=password))
        code = re.search(r'验证码：([0-9]{6})', app.extensions['mail'].deliveries[-1]['body']).group(1)
        register_post('auth/register/complete', {k: flow[k] for k in ['flow_id', 'flow_token', 'generation', 'submission_version', 'email']} | {'code': code})
        own = register_post('auth/login', dict(identifier=name, password=password))['account']
        if index:
            register_post('me/membership-application', dict(platform_account='SharedRestricted' + str(index), research_group='虚构本人未获批', expected_version=None))
        if index == 2:
            post(f'management/members/applications/{own["account_id"]}/review', dict(decision='rejected', expected_version=1, reason='虚构未核对'))
        restricted.append(dict(name=name, account_id=own['account_id'], state=['none', 'pending', 'rejected'][index]))
    (workspace / 'shared-targets.json').write_text(json.dumps(servers, ensure_ascii=False), encoding='utf-8')
    (workspace / 'shared-restricted.json').write_text(json.dumps(restricted, ensure_ascii=False), encoding='utf-8')
    print('2.3前置：原API真实审核4成员、新增4服务器、注册未申/待审/未过；登记留给浏览器创建，真实SMTP 0。')


def mutate(workspace, action):
    app = isolated_app(workspace, 'development')
    login_info = json.loads((workspace / 'private-login.json').read_text(encoding='utf-8'))
    password, accounts = login_info['password'], login_info['accounts']
    if action == 'profile':
        _, post = actor(app, NAMES[0], password)
        post(f'management/members/profiles/{accounts[1]["account_id"]}', dict(
            platform_account='SharedCurrent23 <script>window.badShared=true</script> ' + '完整平台账号' * 15,
            research_group='虚构当前课题组23 <script>window.badShared=true</script> ' + '完整课题组' * 12, expected_version=1))
    elif action in ['email-start', 'email-complete']:
        _, post = actor(app, NAMES[1], password)
        private = workspace / 'private-shared-email.json'
        if action == 'email-start':
            flow = post('me/email-change/start', dict(email='shared-current-contact23@example.org'))
            code = re.search(r'验证码：([0-9]{6})', app.extensions['mail'].deliveries[-1]['body']).group(1)
            private.write_text(json.dumps({k: flow[k] for k in ['flow_id', 'flow_token', 'generation', 'submission_version', 'email']} | {'code': code}), encoding='utf-8')
        else:
            post('me/email-change/complete', json.loads(private.read_text(encoding='utf-8')))
    elif action in ['reset-owner', 'reset-other']:
        target = accounts[1 if action == 'reset-owner' else 2]['account_id']
        with closing(sqlite3.connect(workspace / 'instance/app.sqlite3')) as db:
            address = db.execute('SELECT email FROM accounts WHERE id=?', (target,)).fetchone()[0]
        client = app.test_client()
        def reset(route, body):
            token = client.get('/api/auth/csrf').json['data']['csrf_token']
            result = client.post('/api/auth/password-reset/' + route, json=body, headers={'X-CSRFToken': token})
            if result.status_code != 200: raise RuntimeError(result.json['code'])
            return result.json['data']
        flow = reset('start', dict(email=address))
        code = re.search(r'验证码：([0-9]{6})', app.extensions['mail'].deliveries[-1]['body']).group(1)
        capability = reset('verify', {k: flow[k] for k in ['flow_id', 'flow_token', 'generation', 'submission_version', 'email']} | {'code': code})
        reset('complete', dict(reset_grant=capability['reset_grant'], password=NEW_PASSWORD))
    print('2.3真实身份业务已完成：' + action + '；仅虚构隔离API/MockSMTP，不输出秘密，真实SMTP 0。')


def rendering_note_fixture(workspace):
    """只读展示的合法既有说明前置，不计作2.5更新流程。"""
    targets = json.loads((workspace / 'shared-targets.json').read_text(encoding='utf-8'))
    accounts = json.loads((workspace / 'private-login.json').read_text(encoding='utf-8'))['accounts']
    with closing(sqlite3.connect(workspace / 'instance/app.sqlite3')) as db:
        cursor = db.execute('UPDATE registrations SET change_note=? WHERE account_id=? AND server_id=? AND ended_at IS NULL',
                            ('虚构既有计划说明 <script>window.badShared=true</script>\n只读展示前置，不计更新业务', accounts[1]['account_id'], targets[0]['id']))
        assert cursor.rowcount == 1
        db.commit()
    print('仅2.3合法既有说明渲染fixture；不是2.5真实更新、延期说明或版本验收。')


def prepare(workspace, output):
    clone(workspace, output)
    run([sys.executable, str(Path(__file__).resolve()), '--setup-extra', '--workspace', str(workspace)], workspace, clean_env(), output, 'shared-extra-apis')


def verify(output):
    output.mkdir(parents=True, exist_ok=False)
    (ROOT / '.analysis').mkdir(exist_ok=True)
    results = []
    for mode in ['demo', 'development']:
        with TemporaryDirectory(prefix='review-isolated-shared-', dir=ROOT / '.analysis') as temporary:
            workspace = Path(temporary) / 'review-isolated-app'
            local = output / mode; local.mkdir()
            prepare(workspace, local)
            env = clean_env()
            env['SHARED_TEST_PASSWORD'] = json.loads((workspace / 'private-login.json').read_text(encoding='utf-8'))['password']
            port = free_port()
            command = [sys.executable, str(Path(__file__).resolve()), '--serve', '--workspace', str(workspace), '--mode', mode, '--port', str(port)]
            before = state(workspace)
            edge = [shutil.which('node'), 'scripts/verify_shared_server_plans_edge.mjs']
            args = [str(local / 'edge'), str(workspace), sys.executable]
            with server(command, workspace, env, local / 'normal.log'):
                base = f'http://127.0.0.1:{port}'; wait_url(base + '/api/system/status')
                if mode == 'development':
                    vite_port = free_port(); env['BACKEND_PORT'] = str(port)
                    with server([shutil.which('npm.cmd'), '--prefix', 'frontend', 'run', 'dev', '--', '--port', str(vite_port)], ROOT, env, local / 'vite.log'):
                        vite = f'http://127.0.0.1:{vite_port}'; wait_url(vite)
                        run(edge + [vite] + args, ROOT, env, local, 'edge')
                else:
                    run(edge + [base] + args, ROOT, env, local, 'edge')
            after = state(workspace)
            assert after['head'] == before['head'] and len(after['registrations']) == 4
            # 资料/邮箱/重置/重申只影响身份对象，原四条登记均保持创建值和未结束。
            assert all(r['version'] == 1 and r['created_at'] == r['updated_at'] and r['ended_at'] is None for r in after['registrations'])
            with server(command, workspace, env, local / 'restart.log'):
                wait_url(base + '/api/system/status')
                run(edge + [base] + args + ['--restart'], ROOT, env, local, 'edge-restart')
                assert state(workspace) == after
            results.append(dict(mode=mode, before=before, after=after, restart_persistent=True))
    (output / 'results.json').write_text(json.dumps(dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
        baseline=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), python=sys.version,
        sqlite=sqlite3.sqlite_version, locks={p: hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ['uv.lock', 'frontend/package-lock.json']},
        modes=results, personal_database_used=False, real_mail_attempts=0, independent_review=False, human_acceptance=None), ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print('2.3两模式/Edge/真实多人共享与身份联动及同库重启自检通过。')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path); p.add_argument('--workspace', type=Path)
    p.add_argument('--setup-extra', action='store_true'); p.add_argument('--serve', action='store_true')
    p.add_argument('--rendering-note-fixture', action='store_true')
    p.add_argument('--mode', choices=['demo', 'development'], default='demo'); p.add_argument('--port', type=int, default=8023)
    p.add_argument('--mutate', choices=['profile', 'email-start', 'email-complete', 'reset-owner', 'reset-other'])
    a = p.parse_args()
    if a.workspace is not None: a.workspace = checked_workspace(a.workspace)
    if a.setup_extra: setup_extra(a.workspace)
    elif a.serve: serve(a.workspace, a.mode, a.port)
    elif a.mutate: mutate(a.workspace, a.mutate)
    elif a.rendering_note_fixture: rendering_note_fixture(a.workspace)
    elif a.output: verify(a.output.resolve())
    else: p.error('指定--output新目录或隔离worker参数')

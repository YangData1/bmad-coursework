"""T-02隔离演示：复制当期应用到临时目录，原API准备虚构前置，实跑本机CLI与正常模式。"""

import argparse
from contextlib import closing
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_runtime import ROOT, free_port, http, run, server, wait_url, flags

LOGIN = 'T02_虚构演示'
EMAIL = 't02-fictional@example.org'
PLATFORM = 'T02_FictionalPlatform'
GROUP = 'T02明确虚构课题组'
SOURCE = '虚构隔离演示：按本人测试申请核对；无现实管理员参与'


def clean_env():
    env = {k: v for k, v in os.environ.items() if not k.startswith('SMTP_') and k not in {'APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY', 'PYTHONPATH'}}
    env['PYTHONIOENCODING'] = 'utf-8'
    return env


def worker(workspace, port, credentials):
    local = (ROOT / '.analysis').resolve()
    if not workspace.is_relative_to(local) or not workspace.name.startswith('t02-isolated-') or not credentials.is_relative_to(workspace):
        raise RuntimeError('隔离worker仅允许本工具.analysis下的临时工作区和内部口令文件。')
    sys.path.insert(0, str(workspace / 'backend'))
    from app import create_app
    from app.config import PROJECT_ROOT
    if PROJECT_ROOT != workspace:
        raise RuntimeError('隔离应用根路径不匹配，拒绝运行。')
    from app.data.database import opened
    from app.infrastructure.mail import MockSMTP
    import smtplib
    def forbidden(*args, **kwargs): raise RuntimeError('隔离工具禁止真实SMTP')
    smtplib.SMTP = smtplib.SMTP_SSL = forbidden
    app = create_app({'APP_MODE': 'bootstrap'})
    app.extensions['mail'] = MockSMTP()
    password = secrets.token_urlsafe(24)
    client = app.test_client()
    def post(path, payload):
        token = client.get('/api/auth/csrf').json['data']['csrf_token']
        response = client.post('/api/' + path, json=payload, headers={'X-CSRFToken': token})
        assert response.status_code == 200, response.json['code']
        return response.json['data']
    flow = post('auth/register/start', dict(login_name=LOGIN, email=EMAIL, password=password))
    code = re.search(r'验证码：([0-9]{6})', app.extensions['mail'].deliveries[-1]['body']).group(1)
    post('auth/register/complete', {k: flow[k] for k in ('flow_id', 'flow_token', 'generation', 'submission_version', 'email')} | {'code': code})
    logged = post('auth/login', dict(identifier=LOGIN, password=password))
    post('me/membership-application', dict(platform_account=PLATFORM, research_group=GROUP, expected_version=None))
    with opened(app.config['DATABASE_PATH']) as db:
        row = dict(db.execute('SELECT * FROM accounts').fetchone())
        # 指纹只用于比较不变性；密码、验证码和Cookie不写入证据。
        unchanged = {k: v for k, v in row.items() if k not in {'membership_status', 'management_role'}}
        state = dict(account_id=row['id'], unchanged_fingerprint=hashlib.sha256(json.dumps(unchanged, sort_keys=True).encode()).hexdigest())
    credentials.write_text(json.dumps(dict(password=password, **state), ensure_ascii=False), encoding='utf-8')
    assert logged['account']['role'] == 'member'
    print('隔离前置完成：原注册/验证/登录/本人申请；虚构账号、MockSMTP、没有审批fixture。', flush=True)
    from waitress import serve
    serve(app, host='127.0.0.1', port=port)


def inspect_database(workspace, expected):
    connection = sqlite3.connect(workspace / 'instance/app.sqlite3')
    connection.row_factory = sqlite3.Row
    try:
        account = dict(connection.execute('SELECT * FROM accounts').fetchone())
        unchanged = {k: v for k, v in account.items() if k not in {'membership_status', 'management_role'}}
        assert hashlib.sha256(json.dumps(unchanged, sort_keys=True).encode()).hexdigest() == expected['unchanged_fingerprint']
        assert account['id'] == expected['account_id'] and account['management_role'] == 'admin' and account['membership_status'] == 'active'
        application = dict(connection.execute('SELECT * FROM membership_applications').fetchone())
        profile = dict(connection.execute('SELECT * FROM verified_profiles').fetchone())
        head = dict(connection.execute('SELECT * FROM administration_head').fetchone())
        assert application['status'] == 'approved' and application['version'] == 2
        assert profile['platform_key'] == PLATFORM and profile['research_group'] == GROUP
        assert head == dict(slot=1, account_id=account['id'], version=1)
        assert connection.execute('PRAGMA foreign_key_check').fetchall() == []
        backup = workspace / 'instance/after-head-backup.sqlite3'
        with closing(sqlite3.connect(backup)) as destination: connection.backup(destination)
        # 恢复到另一路径；这里只验证T-02已有关系，不代表未来登记恢复。
        restored = workspace / 'instance/restored.sqlite3'
        with closing(sqlite3.connect(backup)) as source, closing(sqlite3.connect(restored)) as destination: source.backup(destination)
        with closing(sqlite3.connect(restored)) as recovered:
            assert recovered.execute('SELECT * FROM administration_head').fetchall() == [(1, account['id'], 1)]
            assert recovered.execute('PRAGMA foreign_key_check').fetchall() == []
            assert recovered.execute("SELECT status FROM membership_applications").fetchone()[0] == 'approved'
        return dict(account_id=account['id'], unchanged_account_fields=True, application=application,
                    verified_profile=profile, head=head, backup_restore_existing_relations=True)
    finally:
        connection.close()


def verify(output):
    if output.exists(): raise RuntimeError('输出已存在；请指定新目录保留前轮。')
    output.mkdir(parents=True)
    env = clean_env()
    analysis = ROOT / '.analysis'; analysis.mkdir(exist_ok=True)
    with TemporaryDirectory(prefix='t02-isolated-', dir=analysis) as directory:
        workspace = Path(directory)
        shutil.copytree(ROOT / 'backend/app', workspace / 'backend/app', ignore=shutil.ignore_patterns('__pycache__'))
        shutil.copytree(ROOT / 'backend/migrations', workspace / 'backend/migrations')
        shutil.copy2(ROOT / 'backend/manage.py', workspace / 'backend/manage.py')
        shutil.copytree(ROOT / 'frontend/dist', workspace / 'frontend/dist')
        run([sys.executable, 'backend/manage.py', 'configure-local'], workspace, env, output, 'configure-local')
        run([sys.executable, 'backend/manage.py', 'init-db'], workspace, env, output, 'init-db')
        run([sys.executable, 'backend/manage.py', 'serve', '--mode', 'demo'], workspace, env, output, 'no-head-refusal', expected=1)
        credentials = workspace / 'private-test-login.json'
        bootstrap_port = free_port()
        with server([sys.executable, str(Path(__file__).resolve()), '--worker', '--workspace', str(workspace), '--credentials-file', str(credentials), '--port', str(bootstrap_port)], workspace, env, output / 'bootstrap.log'):
            wait_url(f'http://127.0.0.1:{bootstrap_port}/api/system/status')
            assert json.loads(http(f'http://127.0.0.1:{bootstrap_port}/api/system/status')[1])['data']['mode'] == 'bootstrap'
        private = json.loads(credentials.read_text(encoding='utf-8'))
        command = [sys.executable, 'backend/manage.py', 'bootstrap-head', '--mode', 'bootstrap', '--login', LOGIN]
        completed = subprocess.run(command, cwd=workspace, env=env, input=f'1\n{PLATFORM}\n{GROUP}\n{SOURCE}\ny\n', capture_output=True, text=True, encoding='utf-8', timeout=30, **flags())
        (output / 'bootstrap-head.log').write_text('实际manage.py本机交互命令；仅虚构数据。\n退出码：' + str(completed.returncode) + '\n' + completed.stdout + completed.stderr, encoding='utf-8')
        assert completed.returncode == 0 and '初始化成功' in completed.stdout
        state = inspect_database(workspace, private)
        run(command, workspace, env, output, 'repeat-refusal', expected=1)
        env['T02_TEST_PASSWORD'] = private['password']
        for iteration, mode in enumerate(['demo', 'demo', 'development'], 1):
            port = free_port()
            with server([sys.executable, 'backend/manage.py', 'serve', '--mode', mode, '--port', str(port)], workspace, env, output / f'normal-{iteration}-{mode}.log'):
                base = f'http://127.0.0.1:{port}'
                wait_url(base + '/api/system/status')
                assert json.loads(http(base + '/api/system/status')[1])['data']['mode'] == mode
                if iteration in {1, 3}:
                    run([shutil.which('node'), 'scripts/verify_bootstrap_edge.mjs', base, str(output / f'edge-{mode}'), str(private['account_id'])], ROOT, env, output, f'edge-{mode}')
                else:
                    assert http(base + '/login')[0] == 200
                assert http(base + '/api/management/members')[0] == 404
        assert inspect_database(workspace, private)['head'] == state['head']
        result = dict(recorded_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
                      baseline_commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                      python=sys.version, sqlite=sqlite3.sqlite_version, source_workspace='当期应用源码复制到临时隔离目录',
                      locks={p: hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ['uv.lock', 'frontend/package-lock.json']},
                      verified=state, real_mail_attempts=0, mock_mail_deliveries=1, personal_database_used=False,
                      fixture_limit='成功引导无审批fixture；故障/无效状态仅自动测试另标',
                      normal_modes=['demo', 'demo重启', 'development'], bootstrap_stopped_before_normal=True,
                      independent_review=False, human_acceptance=None)
        (output / 'results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print('T-02隔离运行完成：原API前置、真实本机命令、正常模式和重启、Edge原密码同ID/角色/退出；真实邮件0，个人库未使用。')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output'); parser.add_argument('--worker', action='store_true')
    parser.add_argument('--workspace'); parser.add_argument('--credentials-file'); parser.add_argument('--port', type=int)
    args = parser.parse_args()
    if args.worker: worker(Path(args.workspace).resolve(), args.port, Path(args.credentials_file).resolve())
    elif args.output: verify(Path(args.output).resolve())
    else: parser.error('指定--output新目录。')

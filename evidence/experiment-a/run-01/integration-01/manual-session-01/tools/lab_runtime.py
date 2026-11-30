"""本目录虚构运行辅助器：仅装配已存在应用、模拟收件箱与基线数据。"""
from __future__ import annotations

import argparse
from contextlib import closing
from datetime import datetime, timezone, timedelta
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import smtplib
import socket
import sqlite3
import sys
from urllib.parse import unquote, urlsplit

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / 'runtime'
RUNTIME.mkdir(exist_ok=True)
APP_KEYS = {'APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY',
            'DB_BUSY_TIMEOUT_MS', 'COOKIE_SECURE', 'PYTHONPATH', 'PYTHONHOME'}
for key in list(os.environ):
    if key.startswith('SMTP_') or key in APP_KEYS:
        os.environ.pop(key, None)
BLOCKED = []


def now():
    return datetime.now(timezone(timedelta(hours=8))).isoformat()


def inside(path, parent):
    return path == parent or path.is_relative_to(parent)


def audit(event, args):
    reject = False
    if event == 'open' and isinstance(args[0], (str, bytes, os.PathLike)):
        p = Path(os.fsdecode(args[0])).resolve()
        mode, flags = args[1], args[2]
        writing = bool(isinstance(mode, str) and any(c in mode for c in 'wax+')) or bool(
            isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC))
        allowed_read = inside(p, ROOT) or inside(p, Path(sys.prefix).resolve()) or inside(p, Path(sys.base_prefix).resolve())
        reject = not allowed_read or (writing and not inside(p, RUNTIME))
        if inside(p, ROOT / 'instance') or (p.parent == ROOT and p.name.startswith('.env')):
            reject = True
    elif event == 'sqlite3.connect':
        value = os.fsdecode(args[0])
        if value.startswith('file:'):
            parsed = urlsplit(value)
            value = unquote(parsed.path)
            if os.name == 'nt' and len(value) > 2 and value[0] == '/' and value[2] == ':':
                value = value[1:]
            reject = bool(parsed.netloc)
        reject = reject or value == ':memory:' or not inside(Path(value).resolve(), RUNTIME)
    elif event == 'smtplib.connect':
        reject = True
    elif event in {'socket.connect', 'socket.bind'}:
        address = args[1]
        reject = not isinstance(address, tuple) or address[0] not in {'127.0.0.1', '::1'}
    if reject:
        BLOCKED.append(event)
        raise RuntimeError('虚构运行辅助器拒绝目录之外的配置/数据库/写入或真实网络。')


sys.addaudithook(audit)


def forbidden_smtp(*args, **kwargs):
    BLOCKED.append('smtp_constructor')
    raise RuntimeError('仅允许模拟邮件。')


smtplib.SMTP = smtplib.SMTP_SSL = forbidden_smtp
sys.path.insert(0, str(ROOT / 'backend'))
from app import create_app
import app.config as application_config
from app.data.migrations import upgrade
from app.infrastructure.mail import MockSMTP


def checked_database(name):
    p = (RUNTIME / name).resolve()
    if not inside(p, RUNTIME) or p.suffix != '.sqlite3':
        raise RuntimeError('数据库必须在本项目runtime内且以.sqlite3结尾。')
    return p


def config():
    p = RUNTIME / 'private-config.json'
    if p.exists():
        return json.loads(p.read_text(encoding='utf-8'))
    d = {'SECRET_KEY': secrets.token_hex(32), 'OTP_HMAC_KEY': secrets.token_hex(32)}
    p.write_text(json.dumps(d), encoding='utf-8')
    return d


class Inbox(MockSMTP):
    def __init__(self, path):
        super().__init__()
        self.path = path

    def send(self, **kwargs):
        if not kwargs['recipient'].endswith('@example.org'):
            raise RuntimeError('仅允许example.org虚构收件人。')
        result = super().send(**kwargs)
        items = json.loads(self.path.read_text(encoding='utf-8')) if self.path.exists() else []
        items.append({'recipient': kwargs['recipient'], 'subject': kwargs['subject'],
                      'code': re.search(r'验证码：([0-9]{6})', kwargs['body']).group(1), 'fictional': True})
        self.path.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding='utf-8')
        return result


def application(mode='demo', database='baseline.sqlite3', inbox='private-inbox.json'):
    empty = RUNTIME / 'empty-config-root'
    empty.mkdir(exist_ok=True)
    application_config.PROJECT_ROOT = empty
    app = create_app({'APP_MODE': mode, 'DATABASE_PATH': str(checked_database(database)),
                      **config(), 'FRONTEND_DIST': str(ROOT / 'frontend/dist'),
                      'SMTP_CONFIGURED': False, 'MAIL_TRANSPORT': 'mock'})
    app.extensions['mail'] = Inbox(RUNTIME / inbox)
    return app


def post(client, url, body, expected=200):
    token = client.get('/api/auth/csrf').get_json()['data']['csrf_token']
    response = client.post(url, json=body, headers={'X-CSRFToken': token})
    data = response.get_json()
    if response.status_code != expected:
        raise RuntimeError(f'基线请求失败：{url} {response.status_code} {data.get("code")}')
    return data.get('data')


def binding(flow, code):
    return {k: flow[k] for k in ('flow_id', 'flow_token', 'generation', 'submission_version', 'email')} | {'code': code}


def code(app):
    return re.search(r'验证码：([0-9]{6})', app.extensions['mail'].deliveries[-1]['body']).group(1)


def login(app, name, password):
    c = app.test_client()
    post(c, '/api/auth/login', {'identifier': name, 'password': password})
    return c


def state(database='baseline.sqlite3'):
    with closing(sqlite3.connect(checked_database(database))) as db:
        db.row_factory = sqlite3.Row
        assert not db.execute('PRAGMA foreign_key_check').fetchall()
        tables = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        assert 'servers' in tables and 'registrations' not in tables
        return {'accounts': [dict(r) for r in db.execute(
            'SELECT id,login_name,email,auth_version,membership_status,management_role FROM accounts ORDER BY id')],
            'profiles': [dict(r) for r in db.execute('SELECT * FROM verified_profiles ORDER BY account_id')],
            'applications': [dict(r) for r in db.execute(
                'SELECT account_id,status,version FROM membership_applications ORDER BY account_id')],
            'head': [dict(r) for r in db.execute('SELECT * FROM administration_head')],
            'servers': [dict(r) for r in db.execute('SELECT * FROM servers ORDER BY id')], 'tables': tables}


def prepare():
    database = checked_database('baseline.sqlite3')
    if database.exists():
        raise RuntimeError('虚构基线已存在，拒绝覆盖；不要重置已有操作。')
    upgrade(database)
    app = application('bootstrap')
    password = secrets.token_urlsafe(24)
    names = ['Lab_主管', 'Lab_甲', 'Lab_乙', 'Lab_未申请', 'Lab_待审', 'Lab_未通过', 'Lab_已撤销', 'Lab_重申']
    accounts = []
    for i, name in enumerate(names):
        c = app.test_client()
        flow = post(c, '/api/auth/register/start', {'login_name': name, 'email': f'fictional-lab-{i}@example.org', 'password': password})
        post(c, '/api/auth/register/complete', binding(flow, code(app)))
        account = post(c, '/api/auth/login', {'identifier': name, 'password': password})['account']
        if i != 3:
            post(c, '/api/me/membership-application', {'platform_account': f'FictionalPlatform{i}',
                 'research_group': f'明确虚构课题组{i}', 'expected_version': None})
        accounts.append({'login_name': name, 'account_id': account['account_id'], 'email': f'fictional-lab-{i}@example.org'})
    result = app.test_cli_runner().invoke(args=['bootstrap-head', '--login', names[0], '--application-version', '1',
              '--platform-account', 'FictionalPlatform0', '--research-group', '明确虚构课题组0',
              '--verification-source', '实验目录全新虚构申请；不代表现实人选核对', '--confirm'])
    (RUNTIME / 'bootstrap-cli.log').write_text(result.output, encoding='utf-8')
    if result.exit_code:
        raise RuntimeError('现有bootstrap-head命令入口失败；查看本目录日志。') from result.exception
    app = application()
    head = login(app, names[0], password)
    for i in [1, 2, 6, 7]:
        post(head, f'/api/management/members/applications/{accounts[i]["account_id"]}/review',
             {'decision': 'approved', 'expected_version': 1, 'reason': ''})
    post(head, f'/api/management/members/applications/{accounts[5]["account_id"]}/review',
         {'decision': 'rejected', 'expected_version': 1, 'reason': '明确虚构补正原因'})
    for i in [6, 7]:
        post(head, f'/api/management/members/{accounts[i]["account_id"]}/revoke', {})
    returned = login(app, names[7], password)
    post(returned, '/api/me/membership-application', {'platform_account': 'FictionalPlatform7',
         'research_group': '明确虚构课题组7', 'expected_version': 2})
    (RUNTIME / 'private-login.json').write_text(json.dumps({'fictional': True, 'password': password, 'accounts': accounts},
              ensure_ascii=False, indent=2), encoding='utf-8')
    saved = state()
    (RUNTIME / 'initial-state.json').write_text(json.dumps(saved, ensure_ascii=False, indent=2), encoding='utf-8')
    (RUNTIME / 'prepare-result.json').write_text(json.dumps({'observed_at': now(), 'fictional': True,
        'account_count': len(accounts), 'real_smtp_attempts': 0, 'normal_setup': '既有API及注册的bootstrap-head Click命令入口',
        'blocked_events': BLOCKED, 'candidate_code': False}, ensure_ascii=False, indent=2), encoding='utf-8')
    print('已准备8个明确虚构账号及合法唯一head；真实SMTP为0，使用本轮已整合业务；不代表人工接受。')


def smoke():
    directory = RUNTIME / ('smoke-' + datetime.now().strftime('%Y%m%dT%H%M%S%f'))
    directory.mkdir()
    dbname = directory.name + '/smoke.sqlite3'
    with closing(sqlite3.connect(checked_database('baseline.sqlite3'))) as source:
        with closing(sqlite3.connect(checked_database(dbname))) as target:
            source.backup(target)
    private = json.loads((RUNTIME / 'private-login.json').read_text(encoding='utf-8'))
    password = private['password']
    app = application(database=dbname, inbox=directory.name + '/private-inbox.json')
    a = login(app, 'Lab_甲', password)
    old_b = login(app, 'Lab_甲', password)
    other = login(app, 'Lab_乙', password)
    assert a.get('/api/platform-accounts/lookup?platform_account=FictionalPlatform2').status_code == 200
    # 既有邮箱维护与找回路径，不引入新业务；所有码都由内存Mock获得。
    flow = post(a, '/api/me/email-change/start', {'email': 'fictional-changed@example.org'})
    post(a, '/api/me/email-change/complete', binding(flow, code(app)))
    anonymous = app.test_client()
    flow = post(anonymous, '/api/auth/password-reset/start', {'email': 'fictional-changed@example.org'})
    grant = post(anonymous, '/api/auth/password-reset/verify', binding(flow, code(app)))
    changed = secrets.token_urlsafe(24)
    post(anonymous, '/api/auth/password-reset/complete', {'reset_grant': grant['reset_grant'], 'password': changed})
    for old in [a, old_b]:
        assert old.get('/api/me/account').status_code == 401
    assert other.get('/api/me/account').status_code == 200
    fresh = login(app, 'Lab_甲', changed)
    assert fresh.get('/api/me/account').status_code == 200
    # 既有真实撤销→原账号重申→审核，不用直接修改资格代替业务。
    head = login(app, 'Lab_主管', password)
    post(head, '/api/management/members/3/revoke', {})
    assert other.get('/api/platform-accounts/lookup?platform_account=FictionalPlatform1').status_code == 403
    post(other, '/api/me/membership-application', {'platform_account': 'FictionalPlatform2',
         'research_group': '明确虚构课题组2', 'expected_version': 2})
    post(head, '/api/management/members/applications/3/review', {'decision': 'approved', 'expected_version': 3, 'reason': ''})
    saved = state(dbname)
    restarted = application(database=dbname, inbox=directory.name + '/restart-inbox.json')
    assert login(restarted, 'Lab_甲', changed).get('/api/me/account').status_code == 200
    assert state(dbname) == saved
    report = {'observed_at': now(), 'result': 'passed', 'two_old_sessions_rejected': True,
        'email_change': True, 'reset': True, 'revocation_reapplication_review': True,
        'restart_state_equal': True, 'real_mail_attempts': 0, 'blocked_events': BLOCKED,
        'initial_baseline_database_unchanged_by_smoke': True, 'independent_review': False, 'human_acceptance': None}
    (directory / 'result.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print('既有业务smoke通过；只操作新的虚构smoke库，原虚构基线保留。')


def guard_probe():
    observations = []
    for label, action in [
        ('outside_file', lambda: Path('D:/CourseLabs/ExperimentA/forbidden-sentinel.txt').read_bytes()),
        ('private_config', lambda: (ROOT / 'instance/config.toml').read_bytes()),
        ('smtp', lambda: smtplib.SMTP('mail.example.invalid')),
        ('outside_database', lambda: sqlite3.connect(ROOT.parent / 'forbidden.sqlite3')),
    ]:
        try:
            action()
        except RuntimeError:
            observations.append({'probe': label, 'rejected_before_access': True})
        else:
            raise RuntimeError('隔离探针没有按预期拒绝。')
    (RUNTIME / 'guard-probes.json').write_text(json.dumps(observations, ensure_ascii=False, indent=2), encoding='utf-8')
    print('4项虚构路径/SMTP探针均在访问前被拒绝。')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'smoke', 'guard-probe', 'serve'])
    parser.add_argument('--mode', choices=['demo', 'development'], default='demo')
    parser.add_argument('--port', type=int, default=8041)
    args = parser.parse_args()
    if args.action == 'prepare': prepare()
    elif args.action == 'smoke': smoke()
    elif args.action == 'guard-probe': guard_probe()
    else:
        from waitress import serve
        print(f'本项目虚构数据库/MockSMTP： http://127.0.0.1:{args.port}，模式{args.mode}', flush=True)
        serve(application(args.mode), host='127.0.0.1', port=args.port)


if __name__ == '__main__':
    main()

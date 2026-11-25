"""故事1.9真实邮件专用隔离辅助；准备不发信，明确批准后最多一次SMTP尝试。"""

import argparse
from contextlib import closing
from datetime import datetime, timedelta, timezone
from getpass import getpass
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
EVIDENCE = Path(__file__).resolve().parent
LOCATION = ROOT / '.analysis/password-reset-real-mail-location.json'
SEND_PATH = '/api/auth/password-reset/start'
MAIL_PATHS = {SEND_PATH, '/api/auth/register/start', '/api/me/email-change/start'}


def now():
    return datetime.now(timezone(timedelta(hours=8))).isoformat()


def clean_environment():
    for key in list(os.environ):
        if key.startswith('SMTP_') or key in {
            'APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY',
            'COOKIE_SECURE', 'DB_BUSY_TIMEOUT_MS', 'PYTHONPATH',
        }:
            os.environ.pop(key, None)


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def plan_hash(plan):
    keys = ['story', 'workspace', 'database', 'sender', 'recipient', 'port', 'test_account_id', 'max_smtp_attempts']
    value = json.dumps({key: plan[key] for key in keys}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(value.encode()).hexdigest()


def load_plan():
    plan = json.loads(LOCATION.read_text(encoding='utf-8'))
    workspace = Path(plan['workspace']).resolve()
    if (not workspace.is_relative_to((ROOT / '.analysis').resolve())
            or not workspace.name.startswith('review-isolated-password-reset-real-')
            or Path(plan['database']).resolve() != workspace / 'instance/app.sqlite3'
            or plan['story'] != '1.9' or plan['max_smtp_attempts'] != 1
            or plan['port'] != 8029 or plan['test_account_id'] != 2):
        raise RuntimeError('隔离目标或单封邮件范围不符，未发信。')
    return plan


def is_approved(plan):
    path = EVIDENCE / 'send-approval.json'
    if not path.exists():
        return False
    value = json.loads(path.read_text(encoding='utf-8'))
    return (value.get('explicit_user_approval') is True and value.get('story') == '1.9'
            and value.get('approved_smtp_attempts') == 1 and value.get('plan_sha256') == plan_hash(plan))


def budget_path(plan):
    return Path(plan['database']).parent / 'private-real-mail-reservation.json'


def reserve_once(path):
    try:
        with path.open('x', encoding='utf-8') as stream:
            json.dump({'reserved_at': now(), 'max_smtp_attempts': 1}, stream)
        return True
    except FileExistsError:
        return False


def record_send(state):
    write_json(EVIDENCE / 'send-result.json', {
        'observed_at': now(), 'smtp_attempts': 1, 'smtp_state': state,
        'sender_redacted': '118***183@qq.com', 'recipient_redacted': '118***183@qq.com',
        'purpose': '故事1.9：找回并重设本人密码', 'actual_receipt_confirmed': False,
        'human_acceptance': None,
    })


def install_mail_guard(app, plan, adapter, *, approval_check=is_approved, recorder=record_send):
    from flask import g, request
    from app.data.database import get_db
    from app.services.registration_inputs import RegistrationError

    @app.before_request
    def restrict_mail_request():
        if request.method != 'POST' or request.path not in MAIL_PATHS:
            return
        body = request.get_json(silent=True)
        if (request.path != SEND_PATH or not isinstance(body, dict)
                or set(body) != {'email'} or body['email'] != plan['recipient']):
            raise RegistrationError('VALIDATION_ERROR', '本次只允许指定虚构账号当前邮箱的一次找回发码。', 403)
        if not approval_check(plan):
            raise RegistrationError('VALIDATION_ERROR', '本故事尚未取得明确发信确认，未发信。', 403)
        if budget_path(plan).exists():
            raise RegistrationError('VALIDATION_ERROR', '本次单封尝试已使用；请停止，重发需另行确认。', 409)
        account = get_db().execute('SELECT id,email,email_version FROM accounts WHERE id=?',
                                   (plan['test_account_id'],)).fetchone()
        if account is None or account['email'] != plan['recipient'] or account['email_version'] != 2:
            raise RegistrationError('VALIDATION_ERROR', '当前测试账号或邮箱已变化，未发信。', 409)
        g.s19_mail_allowed = True

    class ApprovedResetMail:
        configured = True

        def send(self, *, recipient, subject, body):
            if (not getattr(g, 's19_mail_allowed', False) or not approval_check(plan)
                    or recipient != plan['recipient'] or subject != '重设本人密码验证码'):
                return 'failed'
            if not reserve_once(budget_path(plan)):
                return 'failed'
            result = adapter.send(recipient=recipient, subject=subject, body=body)
            recorder(result)
            return result

    app.extensions['mail'] = ApprovedResetMail()


def import_isolated_app(plan):
    clean_environment()
    workspace = Path(plan['workspace'])
    sys.path.insert(0, str(workspace / 'backend'))
    from app import create_app
    from app.config import PROJECT_ROOT
    if PROJECT_ROOT != workspace:
        raise RuntimeError('应用根路径不符，拒绝读取配置。')
    return create_app


def bind_mock_address(plan):
    sys.path.insert(0, str(ROOT / 'scripts'))
    from verify_review_runtime import isolated_app
    clean_environment()
    workspace = Path(plan['workspace'])
    app = isolated_app(workspace, 'demo')
    private = json.loads((workspace / 'private-login.json').read_text(encoding='utf-8'))
    client = app.test_client()

    def post(path, body):
        token = client.get('/api/auth/csrf').json['data']['csrf_token']
        response = client.post(path, json=body, headers={'X-CSRFToken': token})
        if response.status_code != 200:
            raise RuntimeError('虚构前置API失败：' + response.json['code'])
        return response.json['data']

    post('/api/auth/login', {'identifier': 'Review_甲', 'password': private['password']})
    flow = post('/api/me/email-change/start', {'email': plan['recipient']})
    code = re.search(r'验证码：([0-9]{6})', app.extensions['mail'].deliveries[-1]['body']).group(1)
    post('/api/me/email-change/complete', {
        **{key: flow[key] for key in ['flow_id', 'flow_token', 'generation', 'submission_version', 'email']},
        'code': code,
    })
    print('新虚构库经原换邮箱API准备目标地址；仅内存MockSMTP，真实发信0。')


def check_sources(plan):
    workspace = Path(plan['workspace'])
    for folder in ['backend/app', 'backend/migrations', 'frontend/dist']:
        def hashes(base):
            return {p.relative_to(base).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in (base / folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
        if hashes(ROOT) != hashes(workspace):
            raise RuntimeError('源码或构建已变化，拒绝使用旧副本。')


def start(plan):
    if not is_approved(plan):
        raise SystemExit('本故事尚未取得明确发信确认；未读取授权码、未启动真实SMTP服务、未发信。')
    check_sources(plan)
    if not sys.stdin.isatty():
        raise SystemExit('请在本人本机交互PowerShell运行；不要重定向输入或把授权码写入命令。')
    secret = getpass('请仅在本机输入本次QQ SMTP授权码（隐藏输入，不是QQ登录密码）：')
    if not secret or any(ch.isspace() for ch in secret):
        raise SystemExit('授权码为空或含空白，未启动、未发信。')
    create_app = import_isolated_app(plan)
    app = create_app({
        'APP_MODE': 'demo', 'DATABASE_PATH': plan['database'],
        'SMTP_HOST': 'smtp.qq.com', 'SMTP_PORT': 465, 'SMTP_TLS_MODE': 'ssl',
        'SMTP_USERNAME': plan['sender'], 'SMTP_FROM': plan['sender'],
        'SMTP_APP_PASSWORD': secret, 'SMTP_TIMEOUT_SECONDS': 15,
    })
    from app.infrastructure.mail import QQSMTP
    adapter = app.extensions['mail']
    if not isinstance(adapter, QQSMTP) or Path(app.config['DATABASE_PATH']).resolve() != Path(plan['database']):
        raise RuntimeError('数据库或邮件装配不符，未发信。')
    install_mail_guard(app, plan, adapter)
    from waitress import serve
    print('本故事专用服务：http://127.0.0.1:8029/login 。启动不发信；仅指定目标的一次找回发码。', flush=True)
    try:
        serve(app, host='127.0.0.1', port=plan['port'])
    except KeyboardInterrupt:
        print('本次隔离服务已停止；授权码仅存本进程内存。')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['start', 'open-login', 'open-browser', '_bind-mock', '_smoke'])
    parser.add_argument('--profile', choices=['old1', 'old2', 'resetter', 'head'], default='resetter')
    parser.add_argument('--port', type=int)
    args = parser.parse_args()
    plan = load_plan()
    if args.action == '_bind-mock':
        bind_mock_address(plan)
    elif args.action == '_smoke':
        sys.path.insert(0, str(ROOT / 'scripts'))
        from verify_review_runtime import isolated_app
        clean_environment()
        from waitress import serve
        serve(isolated_app(Path(plan['workspace']), 'demo'), host='127.0.0.1', port=args.port)
    elif args.action == 'start':
        start(plan)
    elif args.action == 'open-login':
        subprocess.Popen(['notepad.exe', str(Path(plan['workspace']) / 'private-login.json')], cwd=ROOT)
    else:
        check_sources(plan)
        edge = next((p for p in [Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'),
                                Path('C:/Program Files/Microsoft/Edge/Application/msedge.exe')] if p.is_file()), None)
        if edge is None:
            raise SystemExit('未找到稳定版Edge。')
        subprocess.Popen([str(edge), '--no-first-run', '--no-default-browser-check',
                          f'--user-data-dir={Path(plan["workspace"]) / ("edge-real-" + args.profile)}',
                          'http://127.0.0.1:8029/login'], cwd=ROOT)


if __name__ == '__main__':
    main()

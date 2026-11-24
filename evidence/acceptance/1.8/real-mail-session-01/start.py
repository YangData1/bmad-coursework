"""本次已授权真实验证入口：只允许指定测试账号/收件地址的一次SMTP尝试。"""

from datetime import datetime, timezone, timedelta
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]


def now():
    return datetime.now(timezone(timedelta(hours=8))).isoformat()


def reserve_once(path):
    try:
        with path.open('x', encoding='utf-8') as file:
            json.dump({'reserved_at': now(), 'limit': 1}, file)
    except FileExistsError:
        return False
    return True


def run():
    location = json.loads((ROOT / '.analysis/email-change-real-mail-location.json').read_text(encoding='utf-8'))
    workspace = Path(location['workspace']).resolve()
    assert workspace.is_relative_to(ROOT / '.analysis') and workspace.name.startswith('review-isolated-email-change-real-')
    assert location['send_approved'] and location['approved_mail_count'] == 1
    # 不继承个人APP/SMTP环境；只从本次新建隔离配置装配应用。
    for key in list(os.environ):
        if key.startswith('SMTP_') or key in {'APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY', 'COOKIE_SECURE', 'DB_BUSY_TIMEOUT_MS'}:
            os.environ.pop(key, None)
    sys.path.insert(0, str(workspace / 'backend'))
    from app import create_app
    from app.config import PROJECT_ROOT
    from app.infrastructure.mail import QQSMTP
    from app.services.registration_inputs import RegistrationError
    from flask import request, session, g
    assert PROJECT_ROOT == workspace
    app = create_app({'APP_MODE': 'demo'})
    assert Path(app.config['DATABASE_PATH']).resolve() == Path(location['database_path']).resolve()
    if not app.config['SMTP_CONFIGURED']:
        raise SystemExit('本次隔离SMTP尚未配置，请先运行configure.py；未发信。')
    assert app.config['SMTP_USERNAME'] == app.config['SMTP_FROM'] == location['sender']
    adapter = app.extensions['mail']
    assert isinstance(adapter, QQSMTP)
    budget = workspace / 'instance/private-one-mail-reservation.json'

    @app.before_request
    def guard_email_request():
        if request.method == 'POST' and request.path in {'/api/auth/register/start', '/api/me/email-change/start'}:
            body = request.get_json(silent=True)
            if (request.path != '/api/me/email-change/start' or session.get('account_id') != location['test_account_id']
                    or not isinstance(body, dict) or set(body) != {'email'} or body['email'] != location['recipient']):
                raise RegistrationError('REAL_MAIL_SCOPE_REJECTED', '本次真实验证仅允许指定测试账号向已确认地址发送换邮箱验证码。', 403)
            if not reserve_once(budget):
                raise RegistrationError('REAL_MAIL_LIMIT_REACHED', '本次1封邮件尝试已使用或已预留，请停止；需要重发时先另行确认。', 409)
            g.real_mail_reserved = True

    class ApprovedMail:
        configured = True

        def send(self, *, recipient, subject, body):
            assert getattr(g, 'real_mail_reserved', False)
            assert recipient == location['recipient'] and subject == '更换本人邮箱验证码'
            result = adapter.send(recipient=recipient, subject=subject, body=body)
            # 仅保存发送元数据；不保存验证码、正文、授权码或完整收件地址。
            evidence = dict(observed_at=now(), smtp_attempts=1, smtp_state=result,
                            sender_redacted='118***183@qq.com', recipient_redacted='118***183@qq.com',
                            purpose='故事1.8本人换邮箱', actual_receipt_confirmed=False, human_acceptance=None)
            (Path(__file__).parent / 'send-result.json').write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            return result

    app.extensions['mail'] = ApprovedMail()
    from waitress import serve
    print('真实QQ专用隔离服务：http://127.0.0.1:8019/login 。启动不发信；仅指定账号的一次发码尝试获授权。', flush=True)
    try:
        serve(app, host='127.0.0.1', port=8019)
    except KeyboardInterrupt:
        print('本次真实验证服务已停止。')


if __name__ == '__main__':
    run()

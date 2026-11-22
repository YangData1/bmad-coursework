"""S11-REVIEW-001页面回归：test模式临时库、MockSMTP、真实SMTP构造阻断。"""

import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'scripts'))
from verify_runtime import free_port, server, wait_url


def worker(port, audit):
    import smtplib
    blocked = []

    def forbidden(*_args, **_kwargs):
        blocked.append(True)
        raise AssertionError('禁止真实SMTP构造')

    smtplib.SMTP = smtplib.SMTP_SSL = forbidden
    sys.path.insert(0, str(ROOT / 'backend'))
    from app import create_app
    from app.infrastructure.mail import MockSMTP
    from app.services import registration
    from waitress import serve
    app = create_app({'APP_MODE': 'test'})
    assert isinstance(app.extensions['mail'], MockSMTP)
    registration.secrets.randbelow = lambda n: 1234

    def write_audit():
        Path(audit).write_text(json.dumps({
            'mode': app.config['APP_MODE'], 'csrf_enabled': app.config['WTF_CSRF_ENABLED'],
            'database_path': str(app.config['DATABASE_PATH']), 'transport': type(app.extensions['mail']).__name__,
            'real_smtp_attempts': len(blocked), 'mock_delivery_count': len(app.extensions['mail'].deliveries),
        }), encoding='utf-8')

    @app.after_request
    def audit_request(response):
        write_audit()
        return response

    write_audit()
    serve(app, host='127.0.0.1', port=port)


def verify(destination):
    destination.mkdir(parents=True, exist_ok=False)
    env = {k: v for k, v in os.environ.items() if not k.startswith('SMTP_') and k not in {'APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY'}}
    env['PYTHONIOENCODING'] = 'utf-8'
    with TemporaryDirectory(prefix='s11-idna-fix-') as directory:
        audit = Path(directory) / 'audit.json'
        port = free_port()
        command = [sys.executable, str(Path(__file__).resolve()), '--worker', '--port', str(port), '--audit', str(audit)]
        with server(command, ROOT, env, destination / 'server.log'):
            base = f'http://127.0.0.1:{port}'
            wait_url(base + '/api/system/status')
            result = subprocess.run([shutil.which('node'), str(HERE / 'verify_idna.mjs'), base, str(destination)], cwd=ROOT, env=env, capture_output=True, text=True, encoding='utf-8', timeout=90)
            (destination / 'browser.log').write_text('退出码：' + str(result.returncode) + '\n' + result.stdout + result.stderr, encoding='utf-8')
            assert result.returncode == 0, '页面回归失败，详见browser.log'
            isolated = json.loads(audit.read_text(encoding='utf-8'))
            assert isolated['mode'] == 'test' and isolated['transport'] == 'MockSMTP'
            assert isolated['csrf_enabled'] is True and isolated['real_smtp_attempts'] == 0
            database = Path(isolated.pop('database_path'))
            db = sqlite3.connect(database.as_uri() + '?mode=ro', uri=True)
            db.row_factory = sqlite3.Row
            try:
                db.execute('BEGIN')
                flows = [dict(row) for row in db.execute('SELECT target_email,target_email_key,current_generation,closed_at FROM email_flows ORDER BY id')]
                accounts = [dict(row) for row in db.execute('SELECT id,email,email_key,membership_status,management_role FROM accounts')]
                counts = dict(db.execute('SELECT send_state,count(*) FROM email_challenges GROUP BY send_state'))
                consumed = db.execute('SELECT count(*) FROM email_challenges WHERE consumed_at IS NOT NULL').fetchone()[0]
                db.execute('ROLLBACK')
            finally:
                db.close()
            assert len(flows) == 5 and len(accounts) == 1 and consumed == 1
            assert counts == {'accepted': 5} and isolated['mock_delivery_count'] == 5
            expected = ['Test@例子。中国', 'ASCII@例子.中国', 'Fullwidth@例子．中国', 'Halfwidth@例子｡中国', 'A。B+Tag@例子。中国']
            assert [f['target_email'] for f in flows] == expected
            assert [f['target_email_key'] for f in flows] == [email.split('@')[0] + '@xn--fsqu00a.xn--fiqs8s' for email in expected]
            assert accounts[0]['email'] == expected[0]
            assert accounts[0]['membership_status'] == 'none' and accounts[0]['management_role'] == 'member'
            report = {
                'recorded_at': datetime.now(timezone(timedelta(hours=8))).isoformat(),
                'baseline_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                'code_state': '故事1.1修复后的未提交工作区；文件指纹见delivery/manifest.json',
                'smtp_isolation': isolated, 'third_connection': {'account_count': 1, 'flows': flows, 'send_states': counts, 'consumed_count': consumed},
                'result': '页面合法输入5项均原样发给start并到第2步，其中1项继续用模拟码注册；前端明显错误及后端非法标签独立拒绝',
                'scope': '实际Edge/真实CSRF和API；test强制临时库及MockSMTP，构造阻断；没有真实发信、没有A人工操作或新评审结论',
            }
            (destination / 'result.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
            print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output')
    parser.add_argument('--worker', action='store_true')
    parser.add_argument('--port', type=int)
    parser.add_argument('--audit')
    args = parser.parse_args()
    if args.worker:
        worker(args.port, args.audit)
    else:
        verify(Path(args.output).resolve())

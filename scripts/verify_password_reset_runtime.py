"""1.9隔离正常模式/真实Edge/重启；只用虚构配置和MockSMTP。"""

import argparse
from contextlib import closing
from datetime import datetime, timezone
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

from verify_runtime import ROOT, free_port, run, server, wait_url
from verify_bootstrap_runtime import clean_env
from verify_review_runtime import clone, checked_workspace, isolated_app
from verify_email_change_runtime import approve


def sanitize_environment():
    # 只清当前工具进程的配置变量名；不读取或继承个人SMTP/数据库配置值。
    for key in list(os.environ):
        if key.startswith('SMTP_') or key in {'APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY','DB_BUSY_TIMEOUT_MS','COOKIE_SECURE','PYTHONPATH'}:
            os.environ.pop(key, None)


def state(workspace):
    with closing(sqlite3.connect(checked_workspace(workspace) / 'instance/app.sqlite3')) as db:
        db.row_factory = sqlite3.Row
        assert db.execute('PRAGMA foreign_key_check').fetchall() == []
        result = {name: [dict(r) for r in db.execute(sql)] for name, sql in {
            'accounts': 'SELECT id,login_name,email,email_version,auth_version,membership_status,management_role,revocation_seq,demotion_seq FROM accounts ORDER BY id',
            'profiles': 'SELECT * FROM verified_profiles', 'applications': 'SELECT * FROM membership_applications',
            'head': 'SELECT * FROM administration_head',
            'flows': 'SELECT id,purpose,account_id,current_generation,email_version,auth_version,closed_at FROM email_flows',
            'challenges': 'SELECT id,flow_id,generation,failed_attempts,consumed_at,invalidated_at,send_state FROM email_challenges',
            'grants': 'SELECT id,account_id,email_version,auth_version,challenge_id,expires_at,consumed_at,invalidated_at FROM reset_grants',
        }.items()}
        # 仅用于前后变化及重启核对，不导出密码hash或能力摘要。
        result['password_fingerprints'] = {r['id']: hashlib.sha256(r['password_hash'].encode()).hexdigest()
                                           for r in db.execute('SELECT id,password_hash FROM accounts')}
        return result


def prepare(workspace, output):
    sanitize_environment()
    clone(workspace, output)
    run([sys.executable, str(Path(__file__).resolve()), '--approve', '--workspace', str(workspace)],
        workspace, clean_env(), output, 'approve-original-api')
    (workspace / 'private-reset-password.json').write_text(json.dumps(dict(new_password=secrets.token_urlsafe(24))), encoding='utf-8')


def serve(workspace, mode, port):
    sanitize_environment()
    from waitress import serve as waitress
    app = isolated_app(workspace, mode)
    from app.infrastructure.mail import MockSMTP
    class PrivateMockInbox(MockSMTP):
        def send(self, **kwargs):
            super().send(**kwargs)
            delivery = dict(recipient=kwargs['recipient'], purpose=kwargs['subject'],
                            code=re.search(r'验证码：([0-9]{6})', kwargs['body']).group(1))
            inbox = workspace / 'private-password-reset-inbox.json'
            previous = json.loads(inbox.read_text(encoding='utf-8')) if inbox.exists() else []
            previous.append(delivery)
            inbox.write_text(json.dumps(previous, ensure_ascii=False), encoding='utf-8')
            control = workspace / 'private-password-reset-control.json'
            options = json.loads(control.read_text(encoding='utf-8')) if control.exists() else {}
            return options.get('send_state', 'accepted')
    app.extensions['mail'] = PrivateMockInbox()
    waitress(app, host='127.0.0.1', port=port)


def verify(output):
    output.mkdir(parents=True, exist_ok=False)
    env = clean_env(); results = []
    for mode in ['demo', 'development']:
        with TemporaryDirectory(prefix='review-isolated-password-reset-', dir=ROOT / '.analysis') as directory:
            workspace = Path(directory) / 'review-isolated-app'
            local = output / mode; local.mkdir()
            prepare(workspace, local)
            before = state(workspace)
            env['REVIEW_TEST_PASSWORD'] = json.loads((workspace / 'private-login.json').read_text(encoding='utf-8'))['password']
            env['PASSWORD_RESET_TEST_NEW_PASSWORD'] = json.loads((workspace / 'private-reset-password.json').read_text(encoding='utf-8'))['new_password']
            port = free_port()
            command = [sys.executable, str(Path(__file__).resolve()), '--serve', '--workspace', str(workspace), '--mode', mode, '--port', str(port)]
            with server(command, workspace, env, local / 'server.log'):
                base = f'http://127.0.0.1:{port}'; wait_url(base + '/api/system/status')
                args = [shutil.which('node'), 'scripts/verify_password_reset_edge.mjs']
                if mode == 'development':
                    vite = free_port(); env['BACKEND_PORT'] = str(port)
                    with server([shutil.which('npm.cmd'), '--prefix', 'frontend', 'run', 'dev', '--', '--port', str(vite)], ROOT, env, local / 'vite.log'):
                        browser = f'http://127.0.0.1:{vite}'; wait_url(browser)
                        run(args + [browser, str(local / 'edge'), str(workspace)], ROOT, env, local, 'edge')
                else:
                    run(args + [base, str(local / 'edge'), str(workspace)], ROOT, env, local, 'edge')
            after = state(workspace)
            assert before['head'] == after['head'] and before['profiles'] == after['profiles']
            assert before['applications'] == after['applications']
            assert [a['auth_version'] for a in after['accounts']] == [2, 2, 2, 1, 1]
            assert after['accounts'][2]['membership_status'] == 'revoked'
            assert all((before['password_fingerprints'][i] != after['password_fingerprints'][i]) == (i in {1,2,3}) for i in before['password_fingerprints'])
            with server(command, workspace, env, local / 'restart.log'):
                wait_url(base + '/api/system/status')
                assert state(workspace) == after
            inbox = json.loads((workspace / 'private-password-reset-inbox.json').read_text(encoding='utf-8'))
            results.append(dict(mode=mode, before=before, after=after, restart_persistent=True, mock_deliveries=len(inbox)))
    result = dict(observed_at=datetime.now(timezone.utc).isoformat(), baseline_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
                  python=sys.version, sqlite=sqlite3.sqlite_version, modes=results,
                  locks={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ['uv.lock','frontend/package-lock.json']},
                  setup='虚构原API注册/登录/申请→T-02真实CLI→正式审核→Edge找回/撤销/换邮箱及旧会话',
                  personal_database_used=False, personal_credentials_read=False, real_mail_attempts=0,
                  independent_review=False, human_acceptance=None)
    (output/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('1.9两模式Edge/两个独立旧登录/正式撤销与换邮箱/不明结果/重启通过；真实邮件0。')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output');p.add_argument('--workspace');p.add_argument('--serve',action='store_true');p.add_argument('--approve',action='store_true')
    p.add_argument('--mode',choices=['demo','development'],default='demo');p.add_argument('--port',type=int,default=8019)
    a=p.parse_args()
    if a.serve: serve(checked_workspace(Path(a.workspace)),a.mode,a.port)
    elif a.approve:
        sanitize_environment()
        approve(checked_workspace(Path(a.workspace)))
    elif a.output: verify(Path(a.output).resolve())
    else: p.error('指定新输出目录或隔离运行参数')

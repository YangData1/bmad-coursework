"""1.8隔离正常模式/真实Edge/重启；不读取个人配置或连接真实SMTP。"""

import argparse
from contextlib import closing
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
from verify_review_runtime import clone, checked_workspace, isolated_app


def state(workspace):
    with closing(sqlite3.connect(checked_workspace(workspace) / 'instance/app.sqlite3')) as db:
        db.row_factory = sqlite3.Row
        assert db.execute('PRAGMA foreign_key_check').fetchall() == []
        return {name: [dict(r) for r in db.execute(sql)] for name, sql in {
            'accounts': 'SELECT id,login_name,email,email_key,email_version,auth_version,membership_status,management_role,revocation_seq,demotion_seq FROM accounts ORDER BY id',
            'profiles': 'SELECT * FROM verified_profiles', 'applications': 'SELECT * FROM membership_applications',
            'head': 'SELECT * FROM administration_head',
            'flows': 'SELECT id,purpose,account_id,current_generation,email_version,closed_at FROM email_flows',
            'challenges': 'SELECT id,flow_id,generation,failed_attempts,consumed_at,invalidated_at,send_state FROM email_challenges',
        }.items()}


def approve(workspace):
    app = isolated_app(workspace, 'demo')
    private = json.loads((workspace / 'private-login.json').read_text(encoding='utf-8'))
    c = app.test_client()
    def post(url, body):
        csrf = c.get('/api/auth/csrf').json['data']['csrf_token']
        r = c.post(url, json=body, headers={'X-CSRFToken': csrf})
        assert r.status_code == 200, r.json['code']
    post('/api/auth/login', dict(identifier='Review_主管', password=private['password']))
    for target in [2, 3]:
        post(f'/api/management/members/applications/{target}/review', dict(decision='approved', expected_version=1, reason=''))
    print('两名虚构成员经正式审核API获批；没有撤销、换邮箱或真实发信。')


def prepare(workspace, output):
    clone(workspace, output)
    run([sys.executable, str(Path(__file__).resolve()), '--approve', '--workspace', str(workspace)], workspace, clean_env(), output, 'approve-original-api')


def serve(workspace, mode, port):
    from waitress import serve as waitress
    app = isolated_app(workspace, mode)
    from app.infrastructure.mail import MockSMTP
    class PrivateMockInbox(MockSMTP):
        def send(self, **kwargs):
            super().send(**kwargs)
            # 仅虚构Mock码的隔离工具收件箱；不进入业务库/API/日志或Git。
            delivery = dict(recipient=kwargs['recipient'], code=re.search(r'验证码：([0-9]{6})', kwargs['body']).group(1))
            inbox = workspace / 'private-email-change-inbox.json'
            previous = json.loads(inbox.read_text(encoding='utf-8')) if inbox.exists() else []
            previous.append(delivery)
            inbox.write_text(json.dumps(previous, ensure_ascii=False), encoding='utf-8')
            control = workspace / 'private-email-change-control.json'
            options = json.loads(control.read_text(encoding='utf-8')) if control.exists() else {}
            return options.get('send_state', 'accepted')
    app.extensions['mail'] = PrivateMockInbox()
    waitress(app, host='127.0.0.1', port=port)


def verify(output):
    output.mkdir(parents=True, exist_ok=False)
    env = clean_env(); results = []
    for mode in ['demo', 'development']:
        with TemporaryDirectory(prefix='review-isolated-email-change-', dir=ROOT / '.analysis') as directory:
            workspace = Path(directory) / 'review-isolated-app'
            local = output / mode; local.mkdir()
            prepare(workspace, local)
            before = state(workspace)
            private = json.loads((workspace / 'private-login.json').read_text(encoding='utf-8'))
            env['REVIEW_TEST_PASSWORD'] = private['password']
            port = free_port()
            command = [sys.executable, str(Path(__file__).resolve()), '--serve', '--workspace', str(workspace), '--mode', mode, '--port', str(port)]
            with server(command, workspace, env, local / 'server.log'):
                base = f'http://127.0.0.1:{port}'; wait_url(base + '/api/system/status')
                args = [shutil.which('node'), 'scripts/verify_email_change_edge.mjs']
                if mode == 'development':
                    vite = free_port(); env['BACKEND_PORT'] = str(port)
                    with server([shutil.which('npm.cmd'), '--prefix', 'frontend', 'run', 'dev', '--', '--port', str(vite)], ROOT, env, local / 'vite.log'):
                        browser = f'http://127.0.0.1:{vite}'; wait_url(browser)
                        run(args + [browser, str(local / 'edge'), str(workspace)], ROOT, env, local, 'edge')
                else:
                    run(args + [base, str(local / 'edge'), str(workspace)], ROOT, env, local, 'edge')
            after = state(workspace)
            assert before['head'] == after['head'] and before['profiles'] == after['profiles']
            assert after['accounts'][1]['email'] == 'member-changed18@example.org'
            assert after['accounts'][2]['email'] == 'revoked-changed18@example.org'
            assert after['accounts'][2]['membership_status'] == 'revoked'
            assert all(a['auth_version'] == 1 for a in after['accounts'])
            with server(command, workspace, env, local / 'restart.log'):
                wait_url(base + '/api/system/status')
                assert state(workspace) == after
            inbox = json.loads((workspace / 'private-email-change-inbox.json').read_text(encoding='utf-8'))
            results.append(dict(mode=mode, before=before, after=after, restart_persistent=True, mock_email_change_deliveries=len(inbox)))
    result = dict(observed_at=datetime.now(timezone.utc).isoformat(), baseline_commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                  python=sys.version, sqlite=sqlite3.sqlite_version, modes=results,
                  locks={p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in ['uv.lock', 'frontend/package-lock.json']},
                  setup='复用虚构原API注册/登录/申请→T-02真实CLI→正式审核→Edge正式撤销/换邮箱/查询/双入口',
                  personal_database_used=False, personal_credentials_read=False, real_mail_attempts=0,
                  independent_review=False, human_acceptance=None)
    (output / 'results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('1.8两模式Edge/正式撤销联动/新旧邮箱登录/当前联系/重启持久化通过；真实邮件0。')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output'); p.add_argument('--workspace'); p.add_argument('--serve', action='store_true'); p.add_argument('--approve', action='store_true')
    p.add_argument('--mode', choices=['demo', 'development'], default='demo'); p.add_argument('--port', type=int, default=8018)
    a = p.parse_args()
    if a.serve: serve(checked_workspace(Path(a.workspace)), a.mode, a.port)
    elif a.approve: approve(checked_workspace(Path(a.workspace)))
    elif a.output: verify(Path(a.output).resolve())
    else: p.error('指定新输出目录或隔离运行参数')

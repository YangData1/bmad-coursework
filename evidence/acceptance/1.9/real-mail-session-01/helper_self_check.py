"""真实邮件辅助的授权/范围/单封限制检查；只在专用检查副库使用Mock。"""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import hashlib
import importlib.util
import json
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys
from threading import Barrier

ROOT = Path(__file__).resolve().parents[4]
OUTPUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'scripts'))
from verify_bootstrap_runtime import clean_env
from verify_review_runtime import isolated_app
from verify_runtime import free_port, server, wait_url


def run():
    spec = importlib.util.spec_from_file_location('s19_real_mail_control', OUTPUT / 'control.py')
    control = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(control)
    plan = control.load_plan()
    workspace = Path(plan['workspace'])
    assert not control.is_approved(plan)
    assert not control.budget_path(plan).exists()
    assert not (OUTPUT / 'send-result.json').exists()

    def original_state():
        with closing(sqlite3.connect(Path(plan['database']).as_uri() + '?mode=ro', uri=True)) as db:
            return {
                'accounts': db.execute('SELECT id,email_version,auth_version,membership_status,management_role FROM accounts ORDER BY id').fetchall(),
                'head': db.execute('SELECT slot,account_id,version FROM administration_head').fetchall(),
                'reset_flows': db.execute("SELECT COUNT(*) FROM email_flows WHERE purpose='reset_password'").fetchone()[0],
                'reset_grants': db.execute('SELECT COUNT(*) FROM reset_grants').fetchone()[0],
            }

    before = original_state()
    copied = workspace / 'helper-check/instance/check.sqlite3'
    copied.parent.mkdir(parents=True, exist_ok=False)
    with closing(sqlite3.connect(Path(plan['database']).as_uri() + '?mode=ro', uri=True)) as source:
        with closing(sqlite3.connect(copied)) as destination:
            source.backup(destination)
    test_plan = {**plan, 'database': str(copied)}
    approved = False
    calls, recorded_states = [], []

    class SpySMTP:
        def send(self, **_kwargs):
            # 不检查、记录或输出验证码正文。
            calls.append('mock-call')
            return 'accepted'

    control.clean_environment()
    app = isolated_app(workspace, 'demo')  # 内部阻断所有真实SMTP构造。
    app.config['DATABASE_PATH'] = copied
    control.install_mail_guard(app, test_plan, SpySMTP(),
                              approval_check=lambda _plan: approved, recorder=recorded_states.append)
    client = app.test_client()

    def post(path, body, *, csrf=True):
        token = client.get('/api/auth/csrf').json['data']['csrf_token']
        return client.post(path, json=body, headers={'X-CSRFToken': token} if csrf else {})

    target = {'email': plan['recipient']}
    assert 400 <= post(control.SEND_PATH, target, csrf=False).status_code < 500
    assert post(control.SEND_PATH, target).status_code == 403
    assert not calls and not control.budget_path(test_plan).exists()
    approved = True  # 仅此内存Mock检查；不创建或修改真实发送批准文件。
    assert post('/api/auth/register/start', target).status_code == 403
    assert post('/api/me/email-change/start', target).status_code == 403
    assert post(control.SEND_PATH, {'email': 'wrong-fictional@example.org'}).status_code == 403
    assert post(control.SEND_PATH, {**target, 'account_id': 3}).status_code == 403
    assert not calls
    assert post(control.SEND_PATH, target).status_code == 200
    assert calls == ['mock-call'] and recorded_states == ['accepted']
    assert control.budget_path(test_plan).exists()
    assert post(control.SEND_PATH, target).status_code == 409
    assert len(calls) == 1

    # 新app读取同一预算文件仍拒绝；不把此项冒称本人重启或真实SMTP。
    restarted = isolated_app(workspace, 'demo')
    restarted.config['DATABASE_PATH'] = copied
    control.install_mail_guard(restarted, test_plan, SpySMTP(),
                              approval_check=lambda _plan: True, recorder=recorded_states.append)
    other = restarted.test_client()
    token = other.get('/api/auth/csrf').json['data']['csrf_token']
    assert other.post(control.SEND_PATH, json=target, headers={'X-CSRFToken': token}).status_code == 409
    assert len(calls) == 1

    barrier = Barrier(2)
    race_path = copied.parent / 'race-reservation.json'
    def reserve():
        barrier.wait(timeout=5)
        return control.reserve_once(race_path)
    with ThreadPoolExecutor(max_workers=2) as executor:
        winners = list(executor.map(lambda _: reserve(), range(2)))
    assert sorted(winners) == [False, True]

    denied = subprocess.run([sys.executable, str(OUTPUT / 'control.py'), 'start'],
                            cwd=ROOT, env=clean_env(), capture_output=True, text=True, encoding='utf-8', timeout=10)
    assert denied.returncode != 0 and '尚未取得明确发信确认' in denied.stderr + denied.stdout
    (OUTPUT / 'pending-approval-denial.log').write_text(denied.stdout + denied.stderr, encoding='utf-8')

    with socket.socket() as check:
        check.bind(('127.0.0.1', 8029))
    port = free_port()
    with server([sys.executable, str(OUTPUT / 'control.py'), '_smoke', '--port', str(port)],
                ROOT, clean_env(), OUTPUT / 'mock-startup-smoke.log'):
        wait_url(f'http://127.0.0.1:{port}/api/system/status')
    assert original_state() == before
    assert not control.is_approved(plan) and not control.budget_path(plan).exists()
    assert not (OUTPUT / 'send-result.json').exists()
    result = {
        'observed_at': control.now(), 'passed': True,
        'checks': ['缺CSRF拒绝', '无批准拒绝且不读授权码', '注册/换邮箱/其他地址/多余字段拒绝',
                   '指定地址一次Mock调用成功', '第二次及新app同预算拒绝', '两个文件预留竞争仅一个胜者',
                   '正常demo实际Waitress启动/停止，仅MockSMTP', '8029端口可用', '正式待验证副本业务未改变'],
        'tool_sha256': hashlib.sha256((OUTPUT / 'control.py').read_bytes()).hexdigest(),
        'database_under_test': str(copied), 'mock_mail_calls': len(calls),
        'actual_qq_environment_unchanged': True, 'actual_qq_send_approved': False,
        'real_mail_attempts': 0, 'human_checks': [], 'human_acceptance': None,
    }
    (OUTPUT / 'helper-self-check.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('邮件辅助检查通过：独立检查副库/Mock，QQ待验证库未改；真实邮件0、未批准。')


if __name__ == '__main__':
    run()

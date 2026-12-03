"""2.5新虚构库/真实API与CLI前置，两模式Edge/第三连接及同库重启。"""
import argparse
from contextlib import closing
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from verify_runtime import ROOT, free_port, run, server, wait_url
from verify_bootstrap_runtime import clean_env
from verify_review_runtime import clone, isolated_app, checked_workspace, NAMES
from verify_usage_registration_runtime import state, serve
from verify_shared_server_plans_runtime import actor


def setup_extra(workspace):
    app = isolated_app(workspace, 'development')
    password = json.loads((workspace/'private-login.json').read_text(encoding='utf-8'))['password']
    _, post = actor(app, NAMES[0], password)
    with closing(sqlite3.connect(workspace/'instance/app.sqlite3')) as db:
        targets = db.execute("SELECT account_id FROM membership_applications WHERE status='pending'").fetchall()
    for target in targets:
        post(f'management/members/applications/{target[0]}/review', dict(decision='approved', expected_version=1, reason=''))
    names = ['虚构更新完整服务器 <script>window.badUpdate=true</script> ' + '长完整名称' * 20,
             '虚构更新另一目标', '虚构更新未知结果目标', '虚构更新短期预计目标']
    servers = [post('management/servers', dict(name=name, description='仅2.5虚构隔离，不连接AutoDL'))['server'] for name in names]
    (workspace/'update-targets.json').write_text(json.dumps(servers, ensure_ascii=False), encoding='utf-8')
    print('2.5新环境：真实注册申请/CLI初始head、真实审核4成员及新增4服务器；登记留给Edge。SMTP真实0。')


def prepare(workspace, output):
    clone(workspace, output)
    run([sys.executable, str(Path(__file__).resolve()), '--setup-extra', '--workspace', str(workspace)],
        workspace, clean_env(), output, 'update-extra-apis')


def verify(output, *, late_only=False):
    output.mkdir(parents=True, exist_ok=False)
    (ROOT/'.analysis').mkdir(exist_ok=True)
    results = []
    for mode in ['demo', 'development']:
        with TemporaryDirectory(prefix='review-isolated-update-', dir=ROOT/'.analysis') as temporary:
            workspace = Path(temporary)/'review-isolated-app'
            local = output/mode; local.mkdir()
            prepare(workspace, local)
            env = clean_env()
            env['UPDATE_TEST_PASSWORD'] = json.loads((workspace/'private-login.json').read_text(encoding='utf-8'))['password']
            port = free_port()
            command = [sys.executable, str(Path(__file__).resolve()), '--serve', '--workspace', str(workspace), '--mode', mode, '--port', str(port)]
            before = state(workspace)
            edge = [shutil.which('node'), 'scripts/verify_update_registration_late_edge.mjs' if late_only else 'scripts/verify_update_registration_edge.mjs']
            args = [str(local/'edge'), str(workspace), sys.executable]
            with server(command, workspace, env, local/'normal.log'):
                base = f'http://127.0.0.1:{port}'; wait_url(base+'/api/system/status')
                if mode == 'development':
                    vite_port = free_port(); env['BACKEND_PORT'] = str(port)
                    with server([shutil.which('npm.cmd'), '--prefix', 'frontend', 'run', 'dev', '--', '--port', str(vite_port)], ROOT, env, local/'vite.log'):
                        vite = f'http://127.0.0.1:{vite_port}'; wait_url(vite)
                        run(edge+[vite]+args, ROOT, env, local, 'edge')
                else: run(edge+[base]+args, ROOT, env, local, 'edge')
            after = state(workspace)
            assert after['head'] == before['head']
            assert any(r['end_kind'] == 'self' for r in after['registrations'])
            recorded = json.loads((local/'edge/result.json').read_text(encoding='utf-8'))
            by_id = {r['id']: r for r in after['registrations']}
            if late_only:
                assert recorded['passed'] and len(recorded['checks']) == 20
                for check in recorded['checks']:
                    original = check['original']
                    row = by_id[check['rid']]
                    assert row['account_id'] == original['account_id'] and row['version'] == original['version']
                    assert row['end_kind'] == original['end_kind'] == 'self'
                    assert row['change_note'] == original['change_note']
                    new = by_id[check['nid']]
                    assert new['account_id'] == check['new_before']['account_id'] and new['end_kind'] == 'self' and new['version'] == 2
            if not late_only:
                for item in recorded['ended'] + recorded['open']:
                    row = by_id[item['id']]
                    for key in ['account_id', 'server_id', 'change_note', 'estimate_kind', 'version', 'end_kind', 'end_reason', 'ended_by']:
                        assert row[key] == item[key]
                    for key in ['expected_end_at', 'created_at', 'updated_at', 'ended_at']:
                        expected = None if item[key] is None else round(datetime.fromisoformat(item[key]).timestamp() * 1000)
                        assert row[key] == expected
                for item in recorded['ended']:
                    row = by_id[item['id']]
                    assert row['account_id'] == item['account_id'] and row['end_kind'] == 'self' and row['version'] == item['version']
                    assert row['end_reason'] == '本人结束' and row['ended_by'] == item['account_id']
                for item in recorded['open']:
                    row = by_id[item['id']]
                    assert row['ended_at'] is None and row['version'] == item['version']
                with server(command, workspace, env, local/'restart.log'):
                    wait_url(base+'/api/system/status')
                    run(edge+[base]+args+['--restart'], ROOT, env, local, 'edge-restart')
                    assert state(workspace) == after
            results.append(dict(mode=mode, before=before, after=after, third_connection_checked=True, restart_persistent=not late_only))
    (output/'results.json').write_text(json.dumps(dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
        baseline=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), python=sys.version,
        sqlite=sqlite3.sqlite_version, locks={p: hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ['uv.lock', 'frontend/package-lock.json']},
        modes=results, personal_database_used=False, real_mail_attempts=0, autodl_operations=0, independent_review=False,
        human_acceptance=None), ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print('2.5两模式晚响应矩阵/第三连接通过。' if late_only else '2.5两模式Edge、真实更新/共享/结束、第三连接及同库重启通过。')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path); p.add_argument('--workspace', type=Path)
    p.add_argument('--late-only', action='store_true')
    p.add_argument('--setup-extra', action='store_true'); p.add_argument('--serve', action='store_true')
    p.add_argument('--mode', choices=['demo', 'development'], default='demo'); p.add_argument('--port', type=int, default=8025)
    a = p.parse_args()
    if a.workspace is not None: a.workspace = checked_workspace(a.workspace)
    if a.setup_extra: setup_extra(a.workspace)
    elif a.serve: serve(a.workspace, a.mode, a.port)
    elif a.output: verify(a.output.resolve(), late_only=a.late_only)
    else: p.error('指定--output新证据目录或隔离worker参数')

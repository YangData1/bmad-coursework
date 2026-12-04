"""2.8虚构真实API/CLI前置、两模式Edge/重启及完整库另路径恢复。"""
import argparse
from contextlib import closing
from datetime import datetime, timezone, timedelta
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from verify_runtime import ROOT, free_port, run, server, wait_url
from verify_bootstrap_runtime import clean_env
from verify_review_runtime import checked_workspace, isolated_app, NAMES, fixture, clone
from verify_server_correction_runtime import state, reset_head
from verify_usage_registration_runtime import serve
from verify_shared_server_plans_runtime import actor


def setup_extra(workspace):
    app = isolated_app(workspace, 'development')
    password = json.loads((workspace/'private-login.json').read_text(encoding='utf-8'))['password']
    head, post = actor(app, NAMES[0], password)
    private = json.loads((workspace/'private-login.json').read_text(encoding='utf-8'))
    for account in private['accounts'][1:]:
        post(f'management/members/applications/{account["account_id"]}/review', dict(decision='approved', expected_version=1, reason=''))
    names = ['虚构2.8原完整服务器 <script>window.badEnabling=true</script> A  B '+'长完整名称'*20,
             '虚构2.8其他服务器保持', '虚构2.8启用结果不明服务器', '虚构2.8读取失败目标']
    servers = [post('management/servers', dict(name=name, description='2.8明确虚构，不连接AutoDL'))['server'] for name in names]
    sid, tid = servers[0]['id'], servers[1]['id']
    owner, own = actor(app, NAMES[1], password)
    old = own(f'servers/{sid}/registrations', dict(estimate_kind='unknown', expected_end_at=None))['registration']
    own(f'registrations/{old["id"]}/end', {})
    registration = own(f'servers/{sid}/registrations', dict(estimate_kind='unknown', expected_end_at=None))['registration']
    token = owner.get('/api/auth/csrf').json['data']['csrf_token']
    updated = owner.patch(f'/api/registrations/{registration["id"]}', json=dict(estimate_kind='at',
        expected_end_at='2090-01-02T20:00+08:00', change_note='2.8真实更新计划', expected_version=1), headers={'X-CSRFToken': token})
    assert updated.status_code == 200
    for name in NAMES[2:4]:
        _, member_post = actor(app, name, password)
        member_post(f'servers/{sid}/registrations', dict(estimate_kind='unknown', expected_end_at=None))
    post(f'management/members/{private["accounts"][2]["account_id"]}/revoke', {})
    post(f'servers/{sid}/registrations', dict(estimate_kind='unknown', expected_end_at=None))
    own(f'servers/{tid}/registrations', dict(estimate_kind='unknown', expected_end_at=None))
    for target in servers[2:]: post(f'management/servers/{target["id"]}/disable', {'expected_version': 1})
    (workspace/'enabling-targets.json').write_text(json.dumps(dict(servers=servers, old=old,
        own=updated.json['data']['registration']), ensure_ascii=False), encoding='utf-8')
    print('2.8虚构API前置：多人/更新/self/撤销遗留/head及T；U/V真实停用，S待浏览器真实停用。')


def prepare(workspace, output):
    clone(workspace, output)
    run([sys.executable, str(Path(__file__).resolve()), '--setup-extra', '--workspace', str(workspace)],
        workspace, clean_env(), output, 'enabling-extra-apis')


def database_fingerprint(path):
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro', uri=True)) as db:
        db.execute('PRAGMA foreign_keys=ON')
        assert not db.execute('PRAGMA foreign_key_check').fetchall()
        assert db.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
        schema = db.execute('SELECT type,name,tbl_name,sql FROM sqlite_master ORDER BY type,name').fetchall()
        tables = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        data = {name: db.execute(f'SELECT * FROM "{name}" ORDER BY 1').fetchall() for name in tables}
        digest = lambda value: hashlib.sha256(json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()
        return dict(schema_sha256=digest(schema), tables={name: dict(rows=len(rows), sha256=digest(rows)) for name, rows in data.items()},
            foreign_keys=True, integrity='ok', partial_index=next(r[3] for r in schema if r[1]=='uq_registration_open_account_server'))


def restore_backup(workspace, output):
    source = workspace/'instance/app.sqlite3'
    backup = workspace/'instance/enabling-current-backup.sqlite3'
    restored = workspace/'instance/enabling-restored.sqlite3'
    assert not backup.exists() and not restored.exists()
    before = database_fingerprint(source)
    with closing(sqlite3.connect(source.as_uri()+'?mode=ro', uri=True)) as original, closing(sqlite3.connect(backup)) as destination:
        original.backup(destination)
    # 已先备份当前现状；另路径从备份恢复，不覆盖源库。
    with closing(sqlite3.connect(backup.as_uri()+'?mode=ro', uri=True)) as original, closing(sqlite3.connect(restored)) as destination:
        original.backup(destination)
    assert database_fingerprint(source) == before == database_fingerprint(backup) == database_fingerprint(restored)
    record = dict(source=str(source), backup=str(backup), restored=str(restored), method='SQLite Connection.backup',
        original_connections_closed_before_backup=True, full_before=before, full_restored=database_fingerprint(restored),
        original_unchanged=True, restore_overwrites_original=False)
    (output/'backup-restoration.json').write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    return restored, before


def verify_restored(workspace, database):
    if database.resolve().parent != (workspace/'instance').resolve() or database.name != 'enabling-restored.sqlite3':
        raise RuntimeError('恢复验证只允许本虚构副本专用另路径')
    os.environ['DATABASE_PATH'] = str(database)
    app = isolated_app(workspace, 'demo')  # 正常启动自动校验迁移和有效唯一head。
    before = state(workspace)
    private = json.loads((workspace/'private-login.json').read_text(encoding='utf-8'))
    targets = json.loads((workspace/'enabling-targets.json').read_text(encoding='utf-8'))
    client, post = actor(app, NAMES[1], private['password'])
    sid = targets['servers'][0]['id']
    for item, kind in [(targets['old'], 'self'), (targets['own'], 'server_disabled')]:
        r = client.get(f'/api/registrations/{item["id"]}')
        assert r.status_code == 200 and r.json['data']['registration']['end_kind'] == kind
    current = client.get(f'/api/servers/{sid}').json['data']
    assert current['server']['enabled'] and current['registration']['end_kind'] is None
    csrf = client.get('/api/auth/csrf').json['data']['csrf_token']
    r = client.post(f'/api/servers/{sid}/registrations', json=dict(estimate_kind='unknown', expected_end_at=None), headers={'X-CSRFToken': csrf})
    assert r.status_code == 409 and r.json['code'] == 'REGISTRATION_EXISTS'
    post(f'registrations/{current["registration"]["id"]}/end', {})
    new = post(f'servers/{sid}/registrations', dict(estimate_kind='unknown', expected_end_at=None))['registration']
    assert new['id'] != current['registration']['id'] and new['server_id'] == sid
    assert state(workspace) == before  # state读取原路径，而本次写入只发生在恢复副本。
    print('2.8另路径正常demo工厂/原ID终态/唯一head/重复拒绝及新登记成功，原库未改。')


def verify(output):
    output.mkdir(parents=True, exist_ok=False); (ROOT/'.analysis').mkdir(exist_ok=True); modes = []
    for mode in ['demo', 'development']:
        with TemporaryDirectory(prefix='review-isolated-enabling-', dir=ROOT/'.analysis') as temporary:
            workspace = Path(temporary)/'review-isolated-app'; local = output/mode; local.mkdir()
            prepare(workspace, local); env = clean_env(); port = free_port(); before = state(workspace)
            command = [sys.executable, str(Path(__file__).resolve()), '--serve', '--workspace', str(workspace), '--mode', mode, '--port', str(port)]
            edge = [shutil.which('node'), 'scripts/verify_server_enabling_edge.mjs']
            args = [str(local/'edge'), str(workspace), sys.executable]
            with server(command, workspace, env, local/'normal.log'):
                base = f'http://127.0.0.1:{port}'; wait_url(base+'/api/system/status')
                if mode == 'development':
                    vite_port = free_port(); env['BACKEND_PORT'] = str(port)
                    with server([shutil.which('npm.cmd'), '--prefix', 'frontend', 'run', 'dev', '--', '--port', str(vite_port)], ROOT, env, local/'vite.log'):
                        vite = f'http://127.0.0.1:{vite_port}'; wait_url(vite); run(edge+[vite]+args, ROOT, env, local, 'edge')
                else: run(edge+[base]+args, ROOT, env, local, 'edge')
            after = state(workspace)
            assert after['head'] == before['head'] and after['profiles'] == before['profiles']
            for old in before['registrations']:
                current = next(r for r in after['registrations'] if r['id'] == old['id'])
                if old['server_id'] != before['servers'][0]['id'] or old['ended_at'] is not None:
                    assert current == old
                else:
                    assert current == old | dict(ended_at=current['ended_at'], updated_at=current['ended_at'],
                        end_kind='server_disabled', end_reason='服务器停用', ended_by=before['head'][0]['account_id'], version=old['version']+1)
            with server(command, workspace, env, local/'restart.log'):
                wait_url(base+'/api/system/status'); run(edge+[base]+args+['--restart'], ROOT, env, local, 'edge-restart')
                assert state(workspace) == after
            restored, original = restore_backup(workspace, local)
            # 同一业务恢复副本在两种正常运行模式下均实际启动，并保持旧记录与schema。
            restore_command = command+['--database', str(restored)]
            with server(restore_command, workspace, env, local/'restored-server.log'):
                wait_url(base+'/api/system/status'); run(edge+[base]+args+['--restored'], ROOT, env, local, 'edge-restored')
            run([sys.executable, str(Path(__file__).resolve()), '--workspace', str(workspace), '--verify-restored', '--database', str(restored)],
                workspace, env, local, 'restored-business')
            assert database_fingerprint(workspace/'instance/app.sqlite3') == original
            modes.append(dict(mode=mode, before=before, after=after, third_connection_checked=True, restart_persistent=True,
                backup_restored=True, source_unchanged=True, edge=json.loads((local/'edge/result.json').read_text(encoding='utf-8'))))
    (output/'results.json').write_text(json.dumps(dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
        baseline=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), python=sys.version, sqlite=sqlite3.sqlite_version,
        locks={p: hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ['uv.lock', 'frontend/package-lock.json']}, modes=modes,
        personal_database_used=False, real_mail_attempts=0, autodl_operations=0, independent_review=False, human_acceptance=None), ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print('2.8两模式Edge/重启/完整库备份另路径恢复及源库保持通过。')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path); p.add_argument('--workspace', type=Path)
    p.add_argument('--setup-extra', action='store_true'); p.add_argument('--serve', action='store_true')
    p.add_argument('--snapshot-output', type=Path); p.add_argument('--verify-restored', action='store_true'); p.add_argument('--database', type=Path)
    p.add_argument('--role', choices=['promote', 'demote']); p.add_argument('--reset-head', action='store_true')
    p.add_argument('--mode', choices=['demo', 'development'], default='demo'); p.add_argument('--port', type=int, default=8028)
    a = p.parse_args()
    if a.workspace is not None: a.workspace = checked_workspace(a.workspace)
    if a.database is not None:
        if a.workspace is None or a.database.resolve() != (a.workspace/'instance/enabling-restored.sqlite3').resolve():
            raise RuntimeError('只允许本虚构副本另路径恢复库')
    if a.setup_extra: setup_extra(a.workspace)
    elif a.serve:
        if a.database is not None: os.environ['DATABASE_PATH'] = str(a.database)
        serve(a.workspace, a.mode, a.port)
    elif a.verify_restored: verify_restored(a.workspace, a.database)
    elif a.snapshot_output: a.snapshot_output.write_text(json.dumps(state(a.workspace), ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    elif a.role: fixture(a.workspace, a.role)
    elif a.reset_head: reset_head(a.workspace)
    elif a.output: verify(a.output.resolve())
    else: p.error('指定--output新证据目录或虚构worker参数')

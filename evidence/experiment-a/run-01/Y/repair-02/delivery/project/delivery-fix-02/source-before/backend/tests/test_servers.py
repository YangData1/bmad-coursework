"""真实注册→申请→引导/审核后使用清单；管理员提升为受控夹具。"""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import sqlite3
from threading import Barrier, Event

import pytest

from app import create_app
from app.data import servers as data
from app.data.database import opened, transaction
from app.data.migrations import MIGRATIONS, scripts, upgrade, validate
from app.services import servers as service
from test_auth import register, login
from test_membership_review import setup, post as review


def post(client, payload=None, *, csrf=True):
    headers = {'X-CSRFToken': client.get('/api/auth/csrf').json['data']['csrf_token']} if csrf else {}
    return client.post('/api/management/servers', json=payload if payload is not None else {'name': '虚构 A  服务器'}, headers=headers)


@pytest.fixture
def directory(setup, app):
    head, _, clients, accounts = setup
    for account in accounts[:2]:
        assert review(head, account['id']).status_code == 200
    # 本次不实现角色任免；只为覆盖既有管理员权限解析使用受控夹具。
    with opened(app.config['DATABASE_PATH']) as db, transaction(db):
        db.execute("UPDATE accounts SET management_role='admin' WHERE id=?", (accounts[0]['id'],))
    return head, clients[0], clients[1], clients[2], accounts


def stored(app):
    with opened(app.config['DATABASE_PATH']) as db:
        return [dict(row) for row in db.execute('SELECT * FROM servers ORDER BY id')]


def test_head_admin_create_second_member_read_and_restart(directory, app):
    head, admin, member, _, _ = directory
    assert member.get('/api/servers').json['data'] == {'servers': []}
    first = post(head, {'name': ' \u3000原平台 A  B\u0085', 'description': '虚构识别说明\n机架 02'})
    assert first.status_code == 201
    server = first.json['data']['server']
    assert server['name'] == '原平台 A  B'
    second = post(admin, {'name': '原平台 a  B'})
    assert second.status_code == 201
    assert second.json['data']['server']['name'] == '原平台 a  B'
    assert second.json['data']['server']['description'] == ''
    expected = [server, second.json['data']['server']]
    for actor in (head, admin, member):
        response = actor.get('/api/servers')
        assert response.status_code == 200 and response.json['data']['servers'] == expected
        assert response.headers['Cache-Control'] == 'no-store'
    with opened(app.config['DATABASE_PATH']) as db:
        assert validate(db) == len(scripts()) and db.execute('PRAGMA foreign_key_check').fetchall() == []
    # 新工厂、新连接、新登录，既有记录及ID保留，不借用旧客户端内存。
    restarted = create_app({key: app.config[key] for key in
        ('APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY')})
    other = restarted.test_client()
    assert login(other, 'Review_申请1').status_code == 200
    assert other.get('/api/servers').json['data']['servers'] == expected


@pytest.mark.parametrize('payload', [{}, {'name': ''}, {'name': ' \u3000\t\u0085'}, {'name': None},
    {'name': 1}, {'name': []}, [], 'server', {'name': 'X', 'description': None},
    {'name': 'X', 'description': {}}, {'name': 'X', 'role': 'admin'}, {'name': 'X', 'id': 99}])
def test_validation_no_partial_record(directory, app, payload):
    response = post(directory[0], payload)
    assert response.status_code == 422 and response.json['code'] == 'VALIDATION_ERROR'
    assert stored(app) == []


def test_exact_name_duplicates_and_no_truncation(directory, app):
    head = directory[0]
    assert post(head, {'name': '  A  B\u3000'}).status_code == 201
    duplicate = post(head, {'name': '\u0085A  B\u001c', 'description': '不覆盖原说明'})
    assert duplicate.status_code == 409 and duplicate.json['code'] == 'SERVER_NAME_EXISTS'
    for name in ['a  B', 'A B', '\ufeffA  B\ufeff', "' OR 1=1 --", '<script>虚构</script>' + '全名' * 200]:
        description = '<img src=x onerror=alert(1)>\n' + '说明' * 300
        response = post(head, {'name': name, 'description': description})
        assert response.status_code == 201
        assert response.json['data']['server']['name'] == name
        assert response.json['data']['server']['description'] == description
    assert len(stored(app)) == 6 and stored(app)[0]['description'] == ''


@pytest.mark.parametrize('identity', ['anonymous', 'none', 'pending', 'rejected', 'revoked', 'revoked_admin', 'reset', 'bootstrap'])
def test_invalid_members_cannot_read_or_write_no_leakage(directory, app, identity):
    head, admin, member, pending, accounts = directory
    assert post(head, {'name': '不可泄露服务器名称', 'description': '不可泄露识别说明'}).status_code == 201
    actor, expected = member, 403
    if identity == 'anonymous':
        actor, expected = app.test_client(), 401
    elif identity == 'none':
        actor = app.test_client()
        register(app, actor, login_name='Server_None', email='server-none@example.org')
        assert login(actor, 'Server_None').status_code == 200
    elif identity in {'pending', 'rejected'}:
        actor = pending
        if identity == 'rejected':
            assert review(head, accounts[2]['id'], 'rejected', reason='虚构未通过').status_code == 200
    elif identity == 'reset':
        with actor.session_transaction() as session:
            session['auth_version'] += 1
        expected = 401
    elif identity == 'bootstrap':
        app.config['APP_MODE'] = 'bootstrap'
        actor = head
    else:
        actor = admin if identity == 'revoked_admin' else member
        account = accounts[0] if identity == 'revoked_admin' else accounts[1]
        with opened(app.config['DATABASE_PATH']) as db, transaction(db):
            db.execute("UPDATE accounts SET membership_status='revoked',management_role='member' WHERE id=?", (account['id'],))
    before = stored(app)
    for response in [actor.get('/api/servers'), post(actor, {'name': '不允许新增'})]:
        assert response.status_code == expected
        assert '不可泄露' not in response.get_data(as_text=True)
    assert stored(app) == before


def test_member_cannot_add_forged_role_csrf_and_unimplemented_operations(directory, app):
    head, _, member, _, _ = directory
    for payload in [{'name': 'X'}, {'name': 'X', 'management_role': 'head'}]:
        with member.session_transaction() as session:
            session['role'] = 'head'
        assert post(member, payload).status_code == 403
    assert post(head, csrf=False).status_code == 422
    assert stored(app) == []
    assert head.get('/api/servers?role=admin').status_code == 422
    assert member.post('/api/servers', json={'name': 'X'}).status_code != 201
    for method in ('patch', 'put', 'delete'):
        token = head.get('/api/auth/csrf').json['data']['csrf_token']
        assert getattr(head, method)('/api/management/servers/1', json={}, headers={'X-CSRFToken': token}).status_code == 404
    assert stored(app) == []


def test_concurrent_duplicate_one_winner(directory, app):
    barrier = Barrier(2)
    def create(actor):
        barrier.wait(timeout=5)
        return post(actor, {'name': '  并发同名  '}).status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(create, directory[:2]))
    assert sorted(results) == [201, 409]
    assert len(stored(app)) == 1 and stored(app)[0]['name'] == '并发同名'


def test_real_revocation_old_member_session_loses_list_and_create(directory, app):
    head, _, member, _, accounts = directory
    assert post(head).status_code == 201
    assert member.get('/api/servers').status_code == 200
    token = head.get('/api/auth/csrf').json['data']['csrf_token']
    assert head.post(f"/api/management/members/{accounts[1]['id']}/revoke", json={}, headers={'X-CSRFToken': token}).status_code == 200
    assert member.get('/api/servers').status_code == 403
    assert post(member).status_code == 403
    assert len(stored(app)) == 1


def test_write_busy_does_not_save_and_can_retry(directory, app):
    app.config['DB_BUSY_TIMEOUT_MS'] = 10
    with opened(app.config['DATABASE_PATH']) as blocker, transaction(blocker):
        response = post(directory[0])
        assert response.status_code == 503 and response.json['code'] == 'DATABASE_BUSY'
        assert stored(app) == []
    assert post(directory[0]).status_code == 201
    assert len(stored(app)) == 1


def test_failure_rolls_back_and_manual_retry(directory, app, monkeypatch):
    original = data.insert
    def broken(*args):
        original(*args)
        raise sqlite3.OperationalError('simulated storage failure')
    monkeypatch.setattr(data, 'insert', broken)
    response = post(directory[0])
    assert response.status_code == 503 and stored(app) == []
    monkeypatch.setattr(data, 'insert', original)
    assert post(directory[0]).status_code == 201 and len(stored(app)) == 1
    monkeypatch.setattr(data, 'listing', lambda _db: (_ for _ in ()).throw(sqlite3.OperationalError('simulated read failure')))
    failed = directory[2].get('/api/servers')
    assert failed.status_code == 503 and failed.json['code'] == 'DATABASE_UNAVAILABLE'
    assert 'data' not in failed.json


@pytest.mark.parametrize('change,expected', [('demote', 403), ('revoke', 403), ('reset', 401)])
def test_waiting_writer_rechecks_latest_permission(directory, app, monkeypatch, change, expected):
    _, admin, _, _, accounts = directory
    entered = Event()
    original = service.get_db
    def traced():
        db = original()
        db.set_trace_callback(lambda sql: entered.set() if sql == 'BEGIN IMMEDIATE' else None)
        return db
    monkeypatch.setattr(service, 'get_db', traced)
    with opened(app.config['DATABASE_PATH']) as blocker:
        blocker.execute('BEGIN IMMEDIATE')
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(post, admin)
            try:
                assert entered.wait(3)
                if change == 'demote':
                    blocker.execute("UPDATE accounts SET management_role='member' WHERE id=?", (accounts[0]['id'],))
                elif change == 'revoke':
                    blocker.execute("UPDATE accounts SET membership_status='revoked',management_role='member' WHERE id=?", (accounts[0]['id'],))
                else:
                    blocker.execute('UPDATE accounts SET auth_version=auth_version+1 WHERE id=?', (accounts[0]['id'],))
            finally:
                blocker.execute('COMMIT')
            assert future.result(timeout=8).status_code == expected
    assert stored(app) == []


def test_upgrade_v5_backup_preserves_old_data_and_repeat(tmp_path):
    old = tmp_path / 'old-chain'
    old.mkdir()
    for path in sorted(MIGRATIONS.glob('*.sql'))[:5]:
        shutil.copyfile(path, old / path.name)
    database = tmp_path / 'v5.sqlite3'
    assert upgrade(database, directory=old)['version'] == 5
    with opened(database) as db:
        db.execute("INSERT INTO accounts(login_name,login_key,email,email_key,password_hash,created_at) VALUES('Migration_Y','migration_y','migration-y@example.org','migration-y@example.org','fixture-hash',1)")
        original_account = tuple(db.execute('SELECT * FROM accounts').fetchone())
        before = [tuple(row) for row in db.execute('SELECT * FROM schema_migrations')]
    result = upgrade(database)
    assert result['version'] == len(scripts()) and result['applied'] == len(scripts()) - 5 and Path(result['backup']).is_file()
    with opened(result['backup']) as backup:
        assert validate(backup, old) == 5
        assert tuple(backup.execute('SELECT * FROM accounts').fetchone()) == original_account
        assert backup.execute("SELECT name FROM sqlite_master WHERE name='servers'").fetchone() is None
    with opened(database) as db:
        assert validate(db) == len(scripts())
        assert tuple(db.execute('SELECT * FROM accounts').fetchone()) == original_account
        assert [tuple(row) for row in db.execute('SELECT * FROM schema_migrations WHERE version<=5')] == before
        assert db.execute('SELECT count(*) FROM servers').fetchone()[0] == 0
    assert upgrade(database)['applied'] == 0

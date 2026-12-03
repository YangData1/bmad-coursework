"""2.2真实API/CLI前置，公共隔离、真实迁移/外键/CSRF；终态和停用仅受控前置。"""
from concurrent.futures import ThreadPoolExecutor
from threading import Event
import json
import sqlite3

import pytest

from app.data.database import opened, transaction
from app.services import usage_registrations as service
from app.data import usage_registrations as data
from test_auth import register, login
from test_membership_review import setup, post as review
from test_servers import post as server_post

FUTURE = {'estimate_kind': 'at', 'expected_end_at': '2090-01-02T03:04:05.123+08:00'}
UNKNOWN = {'estimate_kind': 'unknown', 'expected_end_at': None}


def post(client, server_id, payload=None, *, csrf=True):
    headers = {'X-CSRFToken': client.get('/api/auth/csrf').json['data']['csrf_token']} if csrf else {}
    return client.post(f'/api/servers/{server_id}/registrations', json=UNKNOWN if payload is None else payload, headers=headers)


def rows(app):
    with opened(app.config['DATABASE_PATH']) as third:
        return [dict(row) for row in third.execute('SELECT * FROM registrations ORDER BY id')]


@pytest.fixture
def usage(setup):
    head, head_account, clients, accounts = setup
    for account in accounts[:2]:
        assert review(head, account['id']).status_code == 200
    sid = server_post(head, {'name': '虚构登记服务器 <script>不执行</script>', 'description': '仅测试人工计划'}).json['data']['server']['id']
    return head, clients, accounts, sid, head_account


def test_two_estimates_read_only_current_owner_and_new_server(usage, app):
    head, clients, accounts, sid, _ = usage
    first = post(clients[0], sid, FUTURE)
    assert first.status_code == 201
    saved = first.json['data']['registration']
    assert saved['account_id'] == accounts[0]['id'] and saved['server_id'] == sid
    assert saved['expected_end_at'] == '2090-01-01T19:04:05.123Z'
    assert saved['version'] == 1 and saved['created_at'] == saved['updated_at']
    assert all(saved[k] is None for k in ['ended_at', 'end_kind', 'end_reason', 'ended_by'])
    before = rows(app)
    for path in [f'/api/servers/{sid}', f'/api/servers/{sid}/registrations/mine']:
        response = clients[0].get(path)
        assert response.status_code == 200 and response.json['data']['registration'] == saved
        assert response.headers['Cache-Control'] == 'no-store' and response.json['data']['server_now'].endswith('Z')
    duplicate = post(clients[0], sid, UNKNOWN)
    assert duplicate.status_code == 409 and duplicate.json['code'] == 'REGISTRATION_EXISTS'
    assert duplicate.json['data']['registration'] == saved and rows(app) == before
    assert clients[1].get(f'/api/servers/{sid}').json['data']['registration'] is None
    unknown = post(clients[1], sid)
    assert unknown.status_code == 201 and unknown.json['data']['registration']['expected_end_at'] is None
    assert post(head, sid).status_code == 201
    other = server_post(head, {'name': '另一虚构目标'}).json['data']['server']['id']
    assert post(clients[0], other).status_code == 201
    assert len(rows(app)) == 4 and rows(app)[0] == before[0]
    print('AC01/02/04/09：本人范围、两种预计、多人同台、多台、重复不覆盖及只读时间保持。')


@pytest.mark.parametrize('payload', [[], {}, {'estimate_kind': []}, {'estimate_kind': 'invalid'},
    {'estimate_kind': 'at'}, {'estimate_kind': 'at', 'expected_end_at': 42},
    {'estimate_kind': 'at', 'expected_end_at': '2090-01-01T12:00'},
    {'estimate_kind': 'at', 'expected_end_at': '2090-02-30T12:00+08:00'},
    {'estimate_kind': 'at', 'expected_end_at': '2090-01-01'},
    {'estimate_kind': 'at', 'expected_end_at': '2090-W01-1T12:00Z'},
    {'estimate_kind': 'at', 'expected_end_at': '2090-01-01T12:00+08:99'},
    {'estimate_kind': 'unknown', 'expected_end_at': '2090-01-01T00:00Z'},
    UNKNOWN | {'ended_at': 1}, UNKNOWN | {'version': 99}, UNKNOWN | {'created_at': 1},
    UNKNOWN | {'change_note': '不接受初次说明'}])
def test_invalid_input_no_write(usage, app, payload):
    response = post(usage[1][0], usage[3], payload)
    assert response.status_code == 422 and rows(app) == []


@pytest.mark.parametrize('offset,expected', [(-1, 422), (0, 422), (1, 201)])
def test_exact_transaction_time_and_derived_overdue(usage, app, monkeypatch, offset, expected):
    from datetime import datetime, timezone
    clock = 1800000000000
    monkeypatch.setattr(service, 'now_ms', lambda: clock)
    value = datetime.fromtimestamp((clock + offset) / 1000, timezone.utc).isoformat(timespec='milliseconds')
    response = post(usage[1][0], usage[3], {'estimate_kind': 'at', 'expected_end_at': value})
    assert response.status_code == expected
    if expected == 201:
        before = rows(app)
        for at in [clock, clock + 1, clock + 100000]:
            monkeypatch.setattr(service, 'now_ms', lambda: at)
            item = usage[1][0].get(f'/api/servers/{usage[3]}').json['data']
            assert item['server_now'] == service.iso(at)
            assert item['registration'] == response.json['data']['registration']
            assert rows(app) == before
    else:
        assert rows(app) == []


@pytest.mark.parametrize('field', ['account_id', 'server_id', 'role', 'active', 'membership_status'])
@pytest.mark.parametrize('actor', ['member', 'admin', 'head'])
def test_forged_identity_forbidden_even_managers(usage, app, field, actor):
    head, clients, accounts, sid, _ = usage
    client = head if actor == 'head' else clients[0]
    if actor == 'admin':
        with opened(app.config['DATABASE_PATH']) as db, transaction(db):
            db.execute("UPDATE accounts SET management_role='admin' WHERE id=?", (accounts[0]['id'],))
    result = post(client, sid, UNKNOWN | {field: accounts[1]['id']})
    assert result.status_code == 403 and not result.json.get('data') and not rows(app)


def test_csrf_target_failure_no_write_and_management_permission(usage, app):
    client, sid = usage[1][0], usage[3]
    assert post(client, sid, csrf=False).json['code'] == 'CSRF_INVALID'
    assert client.post(f'/api/servers/{sid}/registrations', json=UNKNOWN, headers={'X-CSRFToken': 'fake'}).status_code == 422
    assert post(client, sid + 999).status_code == 404
    assert client.get(f'/api/servers/{sid}?account_id=1').status_code == 422
    with opened(app.config['DATABASE_PATH']) as db, transaction(db):
        db.execute('UPDATE servers SET enabled=0 WHERE id=?', (sid,))
    assert client.get(f'/api/servers/{sid}').json['data']['server']['enabled'] is False
    assert post(client, sid).json['code'] == 'SERVER_DISABLED'
    token = client.get('/api/auth/csrf').json['data']['csrf_token']
    for path in [f'/api/management/servers/{sid}/disable']:
        response = client.post(path, json={}, headers={'X-CSRFToken': token})
        assert response.status_code == 403 and not response.json.get('data')
    assert not rows(app)


@pytest.mark.parametrize('identity', ['anonymous', 'none', 'pending', 'rejected', 'revoked', 'reapply_pending', 'reapply_rejected', 'reset'])
def test_nfr1_actual_registration_profile_email_positive_and_zero_leak(usage, app, identity):
    from test_membership import post as apply
    from test_membership_revocation import revoke
    head, clients, accounts, sid, _ = usage
    actor = clients[0]
    assert post(actor, sid, FUTURE).status_code == 201
    detail = actor.get(f'/api/servers/{sid}').json['data']
    contact = clients[1].get('/api/platform-accounts/lookup', query_string={'platform_account': 'Platform14_0'}).json['data']['contact']
    assert detail['registration']['expected_end_at'] == '2090-01-01T19:04:05.123Z'
    assert contact['email'] == accounts[0]['email'] and contact['research_group'] == '虚构申请组0'
    expected = 403
    if identity == 'anonymous':
        actor = app.test_client(); expected = 401
    elif identity == 'none':
        actor = app.test_client()
        register(app, actor, login_name='Usage_None', email='usage-none@example.org')
        assert login(actor, 'Usage_None').status_code == 200
    elif identity in ['pending', 'rejected']:
        actor = clients[2]
        if identity == 'rejected':
            assert review(head, accounts[2]['id'], 'rejected', reason='虚构核对不符').status_code == 200
    elif identity == 'reset':
        with opened(app.config['DATABASE_PATH']) as db:
            db.execute('UPDATE accounts SET auth_version=auth_version+1 WHERE id=?', (accounts[0]['id'],))
        expected = 401
    else:
        assert revoke(head, accounts[0]['id']).status_code == 200
        if identity.startswith('reapply'):
            assert apply(actor, {'platform_account': 'Platform14_0', 'research_group': '虚构再申', 'expected_version': 2}).status_code == 200
            if identity == 'reapply_rejected':
                assert review(head, accounts[0]['id'], 'rejected', version=3, reason='仍待核对').status_code == 200
    before = rows(app)
    paths = ['/api/servers', f'/api/servers/{sid}', f'/api/servers/{sid}/registrations/mine',
             '/api/platform-accounts/lookup?platform_account=Platform14_0', '/api/servers/999999']
    observed = []
    for path in paths:
        result = actor.get(path)
        assert result.status_code == expected and not result.json.get('data')
        assert all(marker not in result.text for marker in [contact['email'], contact['research_group'], '2090-01-01T19:04:05.123Z'])
        observed.append({'path': path, 'status': result.status_code, 'code': result.json['code'], 'leaked_fields': 0})
    result = post(actor, sid, UNKNOWN | {'active': True, 'role': 'head'})
    assert result.status_code == expected and not result.json.get('data') and rows(app) == before
    observed.append({'path': f'/api/servers/{sid}/registrations', 'status': result.status_code, 'code': result.json['code'], 'leaked_fields': 0})
    print('NFR1 ' + json.dumps({'identity': identity, 'positive_registration_id': detail['registration']['id'], 'positive_contact': True, 'requests': observed}, ensure_ascii=False))


def test_rollback_busy_partial_unique_and_non_unique_not_misreported(usage, app, monkeypatch):
    client, sid = usage[1][0], usage[3]
    original = data.insert
    def broken(*args):
        original(*args)
        raise sqlite3.OperationalError('虚构插入后故障')
    monkeypatch.setattr(data, 'insert', broken)
    assert post(client, sid).json['code'] == 'DATABASE_UNAVAILABLE' and not rows(app)
    monkeypatch.setattr(data, 'insert', original)
    app.config['DB_BUSY_TIMEOUT_MS'] = 10
    with opened(app.config['DATABASE_PATH']) as blocker, transaction(blocker):
        assert post(client, sid).json['code'] == 'DATABASE_BUSY' and not rows(app)
    assert post(client, sid).status_code == 201
    original_row = rows(app)
    # 绕过服务查重以实际触发部分唯一兜底，不伪造SQL错误。
    original_open = data.own_open
    calls = [0]
    def skip_once(*args):
        calls[0] += 1
        return None if calls[0] == 1 else original_open(*args)
    monkeypatch.setattr(data, 'own_open', skip_once)
    assert post(client, sid).json['code'] == 'REGISTRATION_EXISTS' and rows(app) == original_row
    monkeypatch.setattr(data, 'own_open', original_open)
    other = usage[1][1]
    def invalid(db, account, server, kind, expected, now):
        return original(db, 9999999, server, kind, expected, now)
    monkeypatch.setattr(data, 'insert', invalid)
    assert post(other, sid).json['code'] == 'INTERNAL_ERROR' and rows(app) == original_row


@pytest.mark.parametrize('change,expected', [('revoke', 403), ('reset', 401), ('disable', 409), ('time', 422)])
def test_waiting_writer_latest_state_and_time(usage, app, monkeypatch, change, expected):
    head, clients, accounts, sid, _ = usage
    entered = Event()
    original = service.get_db
    clock = [1800000000000]
    monkeypatch.setattr(service, 'now_ms', lambda: clock[0])
    def traced():
        db = original()
        db.set_trace_callback(lambda sql: entered.set() if sql == 'BEGIN IMMEDIATE' else None)
        return db
    monkeypatch.setattr(service, 'get_db', traced)
    payload = {'estimate_kind': 'at', 'expected_end_at': service.iso(clock[0] + 1)} if change == 'time' else UNKNOWN
    with opened(app.config['DATABASE_PATH']) as blocker:
        blocker.execute('BEGIN IMMEDIATE')
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(post, clients[0], sid, payload)
            try:
                assert entered.wait(5)
                if change == 'revoke':
                    # 当前等待端复核fixture；完整真实撤销业务另由continuity测试覆盖。
                    blocker.execute("UPDATE accounts SET membership_status='revoked' WHERE id=?", (accounts[0]['id'],))
                elif change == 'reset':
                    blocker.execute('UPDATE accounts SET auth_version=auth_version+1 WHERE id=?', (accounts[0]['id'],))
                elif change == 'disable':
                    blocker.execute('UPDATE servers SET enabled=0 WHERE id=?', (sid,))
                else:
                    clock[0] += 1
            finally:
                blocker.execute('COMMIT')
            result = future.result(timeout=10)
    assert result.status_code == expected and not rows(app)
    print('AC08/03等待端复核', change, result.json['code'])


@pytest.mark.parametrize('change', ['revoke', 'reset'])
def test_real_identity_change_before_waiting_request_takes_transaction(usage, app, monkeypatch, change):
    from test_membership_revocation import revoke
    from test_password_reset import grant, complete
    head, clients, accounts, sid, _ = usage
    entered, release = Event(), Event()
    original = service.get_db
    def waiting():
        db = original()
        entered.set()
        assert release.wait(10)
        return db
    monkeypatch.setattr(service, 'get_db', waiting)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(post, clients[0], sid)
        try:
            assert entered.wait(5)
            if change == 'revoke':
                assert revoke(head, accounts[0]['id']).status_code == 200
            else:
                reset = app.test_client()
                _, _, capability = grant(app, reset, accounts[0]['email'])
                assert complete(reset, capability).status_code == 200
        finally:
            release.set()
        response = future.result(10)
    assert response.status_code == (403 if change == 'revoke' else 401) and rows(app) == []
    print('AC08真实请求已发起→等待获事务→既有API', change, '提交→创建端读取最新身份并拒绝；第三连接无登记。')


def test_ended_fixture_not_blocking_new_create_and_old_row_unchanged(usage, app):
    client, sid = usage[1][0], usage[3]
    assert post(client, sid, FUTURE).status_code == 201
    original = rows(app)[0]
    with opened(app.config['DATABASE_PATH']) as db:
        db.execute("UPDATE registrations SET ended_at=updated_at+1,end_kind='self',ended_by=account_id WHERE id=?", (original['id'],))
    ended = rows(app)[0]
    assert client.get(f'/api/servers/{sid}').json['data']['registration'] is None
    result = post(client, sid)
    assert result.status_code == 201 and result.json['data']['registration']['id'] != ended['id']
    assert rows(app)[0] == ended and len(rows(app)) == 2
    print('AC04：合法终态仅测试前置→真实创建新条；旧行不变，不计本人结束业务通过。')

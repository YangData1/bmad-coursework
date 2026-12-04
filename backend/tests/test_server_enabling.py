"""2.8真实停用→启用→新登记，完整终态与当前授权矩阵。"""
from contextlib import contextmanager
import json
import pytest
from app.data import servers as data
from app.data.database import opened, transaction
from app.services import servers as service
from test_auth import login, register
from test_membership_review import setup, post as review
from test_membership import post as apply
from test_usage_registrations import usage, post as create
from test_update_registrations import update, AT
from test_end_registrations import end
from test_server_correction import correction, patch
from test_server_disabling import disabling, disable, snapshot


def enable(client, sid, body=None, *, csrf=True, query=''):
    headers = {'X-CSRFToken': client.get('/api/auth/csrf').json['data']['csrf_token']} if csrf else {}
    return client.post(f'/api/management/servers/{sid}/enable{query}',
                       json={'expected_version': 2} if body is None else body, headers=headers)


def read(client, sid):
    return client.get(f'/api/management/servers/{sid}')


@pytest.fixture
def enabling(disabling):
    assert disable(disabling[0], disabling[3]).status_code == 200
    return disabling


def test_original_only_old_fields_repeat_new_plan_and_old_requests(enabling, app):
    head, clients, accounts, sid, other, old, own, actor = enabling
    before = snapshot(app)
    response = enable(head, sid)
    assert response.status_code == 200 and response.json['code'] == 'SERVER_ENABLED'
    assert response.headers['Cache-Control'] == 'no-store'
    after = snapshot(app)
    expected = json.loads(json.dumps(before))
    row = next(r for r in expected['servers'] if r['id'] == sid)
    row.update(enabled=1, version=3, updated_at=after['servers'][0]['updated_at'])
    assert after == expected and row['updated_at'] >= before['servers'][0]['updated_at']
    for _ in range(2):
        assert enable(head, sid).json['code'] == 'ALREADY_ENABLED'
        assert read(head, sid).json['data'] == response.json['data'] and snapshot(app) == after
    detail = clients[0].get(f'/api/servers/{sid}').json['data']
    assert detail['plans'] == [] and detail['registration'] is None and detail['server']['enabled']
    for item, kind in [(old, 'self'), (own, 'server_disabled')]:
        r = clients[0].get(f'/api/registrations/{item["id"]}').json['data']['registration']
        assert r['end_kind'] == kind
    n = create(clients[0], sid, AT).json['data']['registration']
    assert n['id'] not in [r['id'] for r in before['registrations']] and n['version'] == 1
    assert n['server_id'] == sid and n['account_id'] == accounts[0]['id']
    assert n['created_at'] == n['updated_at'] and n['ended_at'] is None
    fresh = snapshot(app)
    for item in [old, own]:
        assert update(clients[0], item['id'], dict(AT, expected_version=item['version'])).json['code'] == 'REGISTRATION_ENDED'
        assert end(clients[0], item['id']).json['code'] == 'ALREADY_ENDED'
    assert create(clients[0], sid).json['code'] == 'REGISTRATION_EXISTS'
    assert snapshot(app) == fresh
    assert create(head, sid).status_code == 201
    assert {p['account_id'] for p in clients[0].get(f'/api/servers/{sid}').json['data']['plans']} == {accounts[0]['id'], actor['id']}
    assert snapshot(app)['registrations'][:len(before['registrations'])] == before['registrations']
    print('ENABLE AC02/03/04 完整前后快照、只改原行、旧终态保持、新ID/唯一/多人共享、旧R不伤N。')


def test_cross_cycles_and_correction_version_chain(enabling, app):
    head, clients, _, sid, other, *_ = enabling
    closed = snapshot(app)['registrations']
    assert patch(head, sid, dict(name='虚构停用态修正', description='完整说明', expected_version=2)).status_code == 200
    assert enable(head, sid).json['code'] == 'VERSION_CONFLICT'
    assert enable(head, sid, {'expected_version': 3}).status_code == 200
    stable = snapshot(app)
    assert disable(head, sid).json['code'] == 'VERSION_CONFLICT'
    assert patch(head, sid, dict(name='不应覆盖', expected_version=3)).json['code'] == 'VERSION_CONFLICT'
    assert snapshot(app) == stable
    assert patch(head, sid, dict(name='虚构启用后修正', description='原ID', expected_version=4)).status_code == 200
    assert read(head, sid).json['data']['server']['enabled']
    n = create(clients[0], sid).json['data']['registration']
    assert disable(head, sid, {'expected_version': 5}).status_code == 200
    again = snapshot(app)
    assert enable(head, sid, {'expected_version': 3}).json['code'] == 'VERSION_CONFLICT'
    assert snapshot(app) == again and again['registrations'][:len(closed)] == closed
    assert again['registrations'][-1]['id'] == n['id'] and again['registrations'][-1]['end_kind'] == 'server_disabled'
    assert enable(head, sid, {'expected_version': 6}).status_code == 200
    assert patch(head, other['id'], dict(name='虚构启用后修正', expected_version=1)).json['code'] == 'SERVER_NAME_EXISTS'
    assert snapshot(app)['registrations'] == again['registrations']
    print('ENABLE AC07/08 真实修正/停用/启用多周期及旧相反请求409、刷新当前版本后再操作。')


@pytest.mark.parametrize('body', [{}, [], True, {'expected_version': True}, {'expected_version': 0},
    {'expected_version': -1}, {'expected_version': '2'}, {'expected_version': 2.0},
    {'expected_version': None}, {'expected_version': 2, 'extra': 1}])
def test_invalid_payload_no_write(enabling, app, body):
    before = snapshot(app)
    assert enable(enabling[0], enabling[3], body).status_code == 422
    assert snapshot(app) == before


@pytest.mark.parametrize('field', ['id', 'server_id', 'enabled', 'account_id', 'role', 'registrations',
    'ended_at', 'end_kind', 'end_reason', 'ended_by', 'membership_status', 'management_role', 'restore'])
def test_forbidden_restoration_fields(enabling, app, field):
    before = snapshot(app)
    r = enable(enabling[0], enabling[3], {'expected_version': 2, field: 1})
    assert r.status_code == 403 and not r.json.get('data') and snapshot(app) == before


def test_target_query_csrf(enabling, app):
    head, _, _, sid, *_ = enabling
    before = snapshot(app)
    assert enable(head, sid, csrf=False).json['code'] == 'CSRF_INVALID'
    assert head.post(f'/api/management/servers/{sid}/enable', json={'expected_version': 2},
                     headers={'X-CSRFToken': 'incorrect'}).json['code'] == 'CSRF_INVALID'
    assert enable(head, sid, query='?version=2').status_code == 422
    for target, code in [('999', 'SERVER_NOT_FOUND'), ('0', 'VALIDATION_ERROR'), ('x', 'VALIDATION_ERROR'),
                         ('9223372036854775808', 'VALIDATION_ERROR')]:
        assert enable(head, target).json['code'] == code
    assert snapshot(app) == before


@pytest.mark.parametrize('identity', ['anonymous', 'none', 'pending', 'rejected', 'revoked', 'reapply_pending', 'reapply_rejected', 'member', 'reset'])
def test_current_auth_and_enabled_member_boundaries(enabling, app, identity):
    head, clients, accounts, sid, *_ = enabling
    assert enable(head, sid).status_code == 200
    assert create(head, sid).status_code == 201
    positive = head.get(f'/api/servers/{sid}').json['data']
    assert positive['plans'] and accounts[0]['email'] in json.dumps(head.get('/api/platform-accounts/lookup?platform_account=Platform14_0').json)
    if identity == 'anonymous': client = app.test_client()
    elif identity == 'none':
        client = app.test_client(); register(app, client, login_name='EnableNone', email='enable-none@example.org')
        assert login(client, 'EnableNone').status_code == 200
    elif identity in ['pending', 'rejected']:
        client = clients[2]
        if identity == 'rejected': assert review(head, accounts[2]['id'], 'rejected', reason='虚构拒绝').status_code == 200
    elif identity in ['revoked', 'reapply_pending', 'reapply_rejected']:
        client = clients[1]
        if identity.startswith('reapply_'):
            assert apply(client, dict(platform_account='Platform14_1', research_group='虚构重新申请28', expected_version=2)).status_code == 200
            if identity == 'reapply_rejected':
                assert review(head, accounts[1]['id'], 'rejected', version=3, reason='虚构重申未通过').status_code == 200
    else: client = clients[0]
    if identity == 'reset':
        from test_password_reset import grant, complete
        _, _, cap = grant(app, app.test_client(), accounts[0]['email'])
        assert complete(app.test_client(), cap).status_code == 200
    before = snapshot(app)
    for r in [read(client, sid), enable(client, sid), enable(client, 999)]:
        assert r.status_code == (401 if identity in ['anonymous', 'reset'] else 403)
        assert not r.json.get('data') and r.headers['Cache-Control'] == 'no-store'
        assert not any(a['email'] in json.dumps(r.json) for a in accounts)
        assert before['servers'][0]['name'] not in json.dumps(r.json, ensure_ascii=False)
    for r in [client.get(f'/api/servers/{sid}'), create(client, sid)]:
        if identity == 'member': assert r.status_code in [200, 201]
        else:
            assert r.status_code == (401 if identity in ['anonymous', 'reset'] else 403)
            assert not r.json.get('data')
    if identity != 'member': assert snapshot(app) == before
    print('ENABLE NFR1', identity, '真实共享正向、管理拒绝零对象/邮箱/登记，启用不恢复资格。')


def test_ordinary_admin_positive(enabling, app):
    _, clients, accounts, sid, *_ = enabling
    with opened(app.config['DATABASE_PATH']) as db:
        db.execute("UPDATE accounts SET management_role='admin' WHERE id=?", (accounts[0]['id'],))
    before = snapshot(app)
    assert enable(clients[0], sid).json['code'] == 'SERVER_ENABLED'
    assert snapshot(app)['registrations'] == before['registrations']
    assert snapshot(app)['administration_head'] == before['administration_head']


@pytest.mark.parametrize('stage', ['after-server', 'before-commit'])
def test_fault_rollback_connection_closed(enabling, app, monkeypatch, stage):
    before = snapshot(app); connections = []; original_get = service.get_db
    def tracked():
        db = original_get(); connections.append(db); return db
    monkeypatch.setattr(service, 'get_db', tracked)
    if stage == 'after-server':
        original = data.enable
        def fail(*args):
            original(*args); raise RuntimeError('虚构启用更新后故障')
        monkeypatch.setattr(data, 'enable', fail)
    else:
        @contextmanager
        def fail_commit(db):
            with transaction(db):
                yield db
                raise RuntimeError('虚构提交前故障')
        monkeypatch.setattr(service, 'transaction', fail_commit)
    r = enable(enabling[0], enabling[3])
    assert r.status_code == 500 and r.json['code'] == 'INTERNAL_ERROR'
    assert snapshot(app) == before
    for db in connections:
        with pytest.raises(Exception): db.execute('SELECT 1')
    print('ENABLE_ROLLBACK', stage, '全业务快照恢复及请求连接关闭')


def test_busy_503_no_write(enabling, app):
    before = snapshot(app); app.config['DB_BUSY_TIMEOUT_MS'] = 20
    with opened(app.config['DATABASE_PATH']) as db, transaction(db):
        r = enable(enabling[0], enabling[3])
        assert r.status_code == 503 and r.json['code'] == 'DATABASE_BUSY'
    assert snapshot(app) == before

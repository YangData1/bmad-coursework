"""3.3真实任命候选、当前授权/目标快照、唯一归属和失败保护。"""
import json
import sqlite3
import pytest
from app.data.database import opened
from app.data import administration as data
from app.services import administration as service
from test_auth import login, register
from test_membership_review import setup, post as review
from test_usage_registrations import usage, post as create
from test_administration import appoint, PATH
from test_administration_demotion import demote, payload as demotion_payload
from test_server_disabling import snapshot
from test_membership_revocation import revoke
from test_membership import post as apply

TRANSFER = '/api/management/head/transfer'


def payload(head, target):
    return {'account_id': target, **demotion_payload(head, target)}


def transfer(head, body, *, csrf=True, query=''):
    headers = {'X-CSRFToken': head.get('/api/auth/csrf').json['data']['csrf_token']} if csrf else {}
    return head.post(TRANSFER + query, json=body, headers=headers)


@pytest.fixture
def transfer_ready(usage):
    head, clients, accounts, sid, original = usage
    assert appoint(head, accounts[0]['id']).status_code == 200
    return head, clients, accounts, sid, original


def assert_transfer_only(before, after, target):
    for table in before:
        expected = [r | dict(account_id=target, version=r['version']+1) for r in before[table]] if table == 'administration_head' else before[table]
        assert after[table] == expected, table
    assert len(after['administration_head']) == 1


def test_transfer_only_head_and_version_old_sessions_and_request_boundary(transfer_ready, app):
    head, clients, accounts, sid, original = transfer_ready
    target = accounts[0]['id']; new = clients[0]
    for c in [head, new, clients[1]]: assert create(c, sid).status_code == 201
    body = payload(head, target); before = snapshot(app)
    result = transfer(head, body)
    assert result.status_code == 200 and result.json['code'] == 'HEAD_TRANSFERRED'
    assert result.json['data']['previous_head']['role'] == 'admin'
    assert result.json['data']['previous_head']['account_id'] == original['id']
    assert result.json['data']['target']['role'] == 'head'
    after = snapshot(app); assert_transfer_only(before, after, target)
    for c, role in [(head, 'admin'), (new, 'head')]:
        ctx = c.get('/api/auth/context').json['data']
        assert ctx['account']['role'] == role and ctx['permissions']['management'] and ctx['permissions']['shared']
        assert 'identity_notice' not in ctx
        assert c.get(f'/api/servers/{sid}').json['data']['plans']
    for url in [PATH, f'{PATH}/{target}']:
        assert head.get(url).status_code == 403
    assert transfer(head, body).status_code == 403 and snapshot(app) == after
    assert new.get(PATH).status_code == 200
    assert snapshot(app) == after
    assert result.headers['Cache-Control'] == 'no-store'
    assert not any(secret in result.text for secret in ['password_hash', 'auth_version', 'email_key', 'email_flows'])
    print('HEAD_TRANSFER AC02/05: only slot1 owner/version changed; original sessions admin/head; no notices; read no write.')


@pytest.mark.parametrize('kind', ['self','member','none','revoked','missing','head_version','revocation_seq','demotion_seq','expected_member','expected_none'])
def test_invalid_target_or_snapshot_never_mutates(transfer_ready, app, kind):
    head, _, accounts, _, original = transfer_ready; target = accounts[0]['id']; body = payload(head, target)
    if kind == 'self': body['account_id'] = original['id']
    elif kind == 'member': body['account_id'] = accounts[1]['id']
    elif kind == 'none': body['account_id'] = accounts[2]['id']
    elif kind == 'missing': body['account_id'] = 999999
    elif kind == 'revoked':
        assert demote(head, target).status_code == 200 and revoke(head, target).status_code == 200
    elif kind == 'expected_member': body['expected_management_role'] = 'member'
    elif kind == 'expected_none': body['expected_membership_status'] = 'none'
    else: body['expected_' + kind] += 1
    before = snapshot(app); r = transfer(head, body)
    assert r.status_code == (404 if kind == 'missing' else 409)
    assert snapshot(app) == before


@pytest.mark.parametrize('extra', [dict(role='head'),dict(actor_id=1),dict(membership_status='active'),dict(registrations=[]),
    dict(account_id=True),dict(account_id=0),dict(account_id='2'),dict(expected_head_version=True),dict(expected_demotion_seq=-1),dict(expected_revocation_seq='0')])
def test_fields_csrf_and_queries(transfer_ready, app, extra):
    head, _, accounts, *_ = transfer_ready; body = payload(head, accounts[0]['id']); before = snapshot(app)
    assert transfer(head, body | extra).status_code == 422
    assert transfer(head, body, query='?role=head').status_code == 422
    assert transfer(head, body, csrf=False).json['code'] == 'CSRF_INVALID'
    assert head.post(TRANSFER, json=body, headers={'X-CSRFToken':'bad'}).json['code'] == 'CSRF_INVALID'
    assert snapshot(app) == before


@pytest.mark.parametrize('kind', ['anonymous','none','pending','rejected','revoked','reapply_pending','reapply_rejected','member','admin','demoted','reset','previous_head'])
def test_nfr1_current_roles_positive_and_zero_unauthorized_data(transfer_ready, app, kind):
    from test_password_reset import grant, complete
    head, clients, accounts, sid, _ = transfer_ready; target = accounts[0]['id']; actor = clients[1]
    assert create(clients[0], sid).status_code == 201
    assert clients[1].get(f'/api/servers/{sid}').json['data']['plans']
    body = payload(head, target)
    if kind == 'anonymous': actor = app.test_client()
    elif kind == 'none':
        actor = app.test_client(); register(app, actor, login_name='TransferNone', email='transfer-none@example.org'); login(actor, 'TransferNone')
    elif kind in ['pending','rejected']:
        actor = clients[2]
        if kind == 'rejected': assert review(head, accounts[2]['id'], 'rejected', reason='私有交接测试原因').status_code == 200
    elif kind == 'revoked' or kind.startswith('reapply'):
        assert revoke(head, accounts[1]['id']).status_code == 200
        if kind.startswith('reapply'):
            assert apply(actor, dict(platform_account='Platform14_1', research_group='虚构重申', expected_version=2)).status_code == 200
            if kind.endswith('rejected'): assert review(head, accounts[1]['id'], 'rejected', version=3, reason='仍不符').status_code == 200
    elif kind in ['admin','demoted']:
        assert appoint(head, accounts[1]['id']).status_code == 200
        if kind == 'demoted': assert demote(head, accounts[1]['id']).status_code == 200
    elif kind == 'reset':
        actor = head; reset = app.test_client(); _, _, cap = grant(app, reset, 'head14@example.org'); assert complete(reset, cap).status_code == 200
    elif kind == 'previous_head':
        actor = head; assert transfer(head, body).status_code == 200
    before = snapshot(app); status = 401 if kind in ['anonymous','reset'] else 403
    for url in [PATH, f'{PATH}/{target}', f'{PATH}/999999']:
        r = actor.get(url); assert r.status_code == status and not r.json.get('data')
        assert not any(x in r.text for x in ['Platform14_', 'apply14-', '私有交接测试原因'])
    assert transfer(actor, body).status_code == status and snapshot(app) == before
    shared_status = 200 if kind in ['member','admin','demoted','previous_head'] else status
    for url in ['/api/servers', f'/api/servers/{sid}', '/api/platform-accounts/lookup?platform_account=Platform14_0']:
        r = actor.get(url); assert r.status_code == shared_status
        if shared_status != 200: assert not r.json.get('data')
    print('HEAD_TRANSFER_NFR1', json.dumps(dict(identity=kind, unauthorized_shared_items=0, valid_shared_positive=True)))


@pytest.mark.parametrize('stage', ['before','after','integrity'])
def test_injected_failure_before_or_after_update_rolls_back_all(transfer_ready, app, monkeypatch, stage):
    head, _, accounts, *_ = transfer_ready; body = payload(head, accounts[0]['id']); before = snapshot(app)
    original = data.transfer_head
    def fail(db, target):
        if stage != 'before': original(db, target)
        raise sqlite3.IntegrityError('fictional constraint') if stage == 'integrity' else RuntimeError('fictional middle failure')
    monkeypatch.setattr(data, 'transfer_head', fail)
    if stage == 'integrity': assert transfer(head, body).status_code == 409
    else:
        result = transfer(head, body)
        assert result.status_code == 500 and result.json['code'] == 'INTERNAL_ERROR' and not result.json.get('data')
    assert snapshot(app) == before


def test_busy_is_503_not_conflict_or_saved(transfer_ready, app):
    head, _, accounts, *_ = transfer_ready; body = payload(head, accounts[0]['id']); before = snapshot(app)
    app.config['DB_BUSY_TIMEOUT_MS'] = 30
    with opened(app.config['DATABASE_PATH']) as lock:
        lock.execute('BEGIN IMMEDIATE')
        response = transfer(head, body)
        assert response.status_code == 503 and response.json['code'] == 'DATABASE_BUSY'
    assert snapshot(app) == before

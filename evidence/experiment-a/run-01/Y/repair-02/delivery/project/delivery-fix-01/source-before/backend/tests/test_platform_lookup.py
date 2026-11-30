"""1.5：正常资料经真实注册/申请/审核；未来撤销/角色仅受控状态。"""

import json
import sqlite3

import pytest

from app.data.database import opened, transaction
from app.services import platform_lookup as service
from test_auth import register, login
from test_bootstrap_head import snapshot
from test_membership import post as apply
from test_membership_review import setup, post as review

PATH = '/api/platform-accounts/lookup'


def lookup(client, key='Platform14_1', **extra):
    return client.get(PATH, query_string={'platform_account': key} | extra)


@pytest.fixture
def members(setup):
    head, _, clients, accounts = setup
    for target in accounts[:2]:
        assert review(head, target['id']).status_code == 200
    return head, clients, accounts


def test_real_membership_chain_exact_contact_read_only(members, app):
    head, clients, accounts = members
    before = snapshot(app.config['DATABASE_PATH'])
    for actor in [head, clients[0]]:
        response = lookup(actor)
        assert response.status_code == 200
        assert response.json['data'] == {'query': 'Platform14_1', 'contact': {
            'platform_account': 'Platform14_1', 'research_group': '虚构申请组1',
            'email': accounts[1]['email'], 'member_disabled': False}}
        assert response.headers['Cache-Control'] == 'no-store'
    assert snapshot(app.config['DATABASE_PATH']) == before
    with opened(app.config['DATABASE_PATH']) as third:
        assert not third.execute("SELECT name FROM sqlite_master WHERE name='registrations'").fetchall()
        assert third.execute('SELECT count(*) FROM servers').fetchone()[0] == 0
        assert third.execute('PRAGMA foreign_key_check').fetchall() == []
    print('AC01/02/07/08/10：原注册→申请→CLI→真实审核两成员，精确联系信息及第三连接只读核对。')


@pytest.mark.parametrize('key,found', [('  Platform14_1\u3000', True), ('platform14_1', False),
    ('\u0085Platform14_1\u0085', True), ('\u001cPlatform14_1\u001f', True), ('\ufeffPlatform14_1\ufeff', False),
    ('Platform14_ 1', False), ('不存在', False), ("' OR 1=1 --", False), ('<script>alert(1)</script>', False)])
def test_exact_trim_case_and_special_characters(members, key, found):
    response = lookup(members[1][0], key)
    assert response.status_code == 200
    assert (response.json['data']['contact'] is not None) is found
    assert response.json['data']['query'] == key.strip()


@pytest.mark.parametrize('params', [{}, {'platform_account': ''}, {'platform_account': '\u3000 \t'},
    {'platform_account': ['x','y']}, {'platform_account': 'x', 'role':'admin'}])
def test_bad_input_no_write(members, app, params):
    before = snapshot(app.config['DATABASE_PATH'])
    response = members[1][0].get(PATH, query_string=params)
    assert response.status_code == 422 and response.json['field_errors']['platform_account']
    assert snapshot(app.config['DATABASE_PATH']) == before


def test_special_and_long_verified_fields_not_truncated(members, app):
    head, clients, accounts = members
    # 第三申请先正常拒绝，再由本人真实补正/审核，非直接构造profile。
    assert review(head, accounts[2]['id'], 'rejected', reason='虚构资料补正').status_code == 200
    key = '<img src=x onerror=alert(1)> 平台' + '长' * 240
    group = '<script>fictional</script>' + '虚构课题组' * 100
    assert apply(clients[2], dict(platform_account=key, research_group=group, expected_version=2)).status_code == 200
    assert review(head, accounts[2]['id'], version=3).status_code == 200
    result = lookup(clients[0], key).json['data']['contact']
    assert result['research_group'] == group and result['platform_account'] == key
    assert result['email'] == accounts[2]['email']


def test_target_revoked_reapplication_draft_cannot_replace_profile(members, app):
    head, clients, accounts = members
    target = accounts[1]['id']
    with opened(app.config['DATABASE_PATH']) as db, transaction(db):
        db.execute("UPDATE accounts SET membership_status='revoked', revocation_seq=revocation_seq+1 WHERE id=?", (target,))
    assert apply(clients[1], dict(platform_account='UnverifiedDraft15', research_group='不公开草稿15', expected_version=2)).status_code == 200
    for decision in ['pending', 'rejected']:
        if decision == 'rejected': assert review(head, target, 'rejected', version=3, reason='不公开原因15').status_code == 200
        result = lookup(clients[0]).json['data']['contact']
        assert result['member_disabled'] and result['email'] == accounts[1]['email']
        assert result['research_group'] == '虚构申请组1'
        assert lookup(clients[0], 'UnverifiedDraft15').json['data']['contact'] is None
        assert lookup(clients[1]).status_code == 403
    print('AC02/05：目标受控撤销后仍可联系；真实重申/未通过草稿和原因不公开；本人无共享权。')


@pytest.mark.parametrize('identity', ['anonymous','none','pending','rejected','revoked','reapply_pending','reapply_rejected','reset','admin'])
def test_authorization_matrix_zero_leakage_with_positive_control(members, app, identity):
    head, clients, accounts = members
    actor = clients[0]
    expected = 403
    if identity == 'anonymous': actor = app.test_client(); expected = 401
    elif identity == 'none':
        actor = app.test_client(); register(app, actor, login_name='Lookup_None', email='none15@example.org'); login(actor, 'Lookup_None')
    elif identity in {'pending','rejected'}:
        actor = clients[2]
        if identity == 'rejected': assert review(head, accounts[2]['id'], 'rejected', reason='私有原因').status_code == 200
    elif identity == 'reset':
        with actor.session_transaction() as cookie: cookie['auth_version'] += 1
        expected = 401
    elif identity == 'admin':
        with opened(app.config['DATABASE_PATH']) as db, transaction(db):
            db.execute("UPDATE accounts SET management_role='admin' WHERE id=?", (accounts[0]['id'],))
        expected = 200
    else:
        with opened(app.config['DATABASE_PATH']) as db, transaction(db):
            db.execute("UPDATE accounts SET membership_status='revoked', revocation_seq=revocation_seq+1 WHERE id=?", (accounts[0]['id'],))
        if identity.startswith('reapply'):
            assert apply(actor, dict(platform_account='Platform14_0', research_group='重申草稿', expected_version=2)).status_code == 200
            if identity.endswith('rejected'): assert review(head, accounts[0]['id'], 'rejected', version=3, reason='本人原因').status_code == 200
    assert lookup(head).json['data']['contact']['email'] == accounts[1]['email']
    before = snapshot(app.config['DATABASE_PATH'])
    checks=[]
    for key in ['Platform14_1','无对应']:
        for extra in [{}, {'active':'true','role':'admin','account_id':accounts[1]['id']}]:
            response = lookup(actor, key, **extra)
            assert response.status_code == (422 if expected == 200 and extra else expected)
            assert response.headers['Cache-Control'] == 'no-store'
            text = json.dumps(response.json, ensure_ascii=False)
            leaked = sum(value in text for value in [accounts[1]['email'], '虚构申请组1']) if expected != 200 else 0
            checks.append(dict(target='existing' if key=='Platform14_1' else 'missing',forged_url=bool(extra),status=response.status_code,unauthorized_shared_values=leaked))
            if expected != 200:
                assert not response.json.get('data')
                assert all(value not in text for value in [accounts[1]['email'], '虚构申请组1', 'Platform14_1'])
    forged_body=actor.get(PATH,query_string={'platform_account':'Platform14_1'},json={'membership_status':'active','role':'admin','account_id':accounts[1]['id']})
    assert forged_body.status_code == expected
    if expected != 200: assert not forged_body.json.get('data')
    assert snapshot(app.config['DATABASE_PATH']) == before
    print('S15_MATRIX '+json.dumps(dict(identity=identity,positive_control=True,checks=checks,forged_body_status=forged_body.status_code,forged_body_shared_values=0 if expected!=200 else None),ensure_ascii=False))


def test_same_read_snapshot_and_no_write_lock(members, app, monkeypatch):
    _, clients, accounts = members
    with opened(app.config['DATABASE_PATH']) as db:
        db.execute('PRAGMA journal_mode=WAL')  # 仅测试库，允许在旧读取快照期间提交受控变化。
    original = service.data.lookup
    statements = []
    def controlled(db, key):
        assert db.in_transaction and db.total_changes == 0
        db.set_trace_callback(statements.append)
        with opened(app.config['DATABASE_PATH'], 100) as other, transaction(other):
            other.execute("UPDATE accounts SET membership_status='revoked',revocation_seq=revocation_seq+1 WHERE id=?", (accounts[0]['id'],))
            other.execute("UPDATE verified_profiles SET research_group='新核对状态15' WHERE account_id=?", (accounts[1]['id'],))
        return original(db, key)
    monkeypatch.setattr(service.data, 'lookup', controlled)
    first = lookup(clients[0])
    assert first.json['data']['contact']['research_group'] == '虚构申请组1'
    assert lookup(clients[0]).status_code == 403
    assert all(not sql.startswith(('UPDATE','INSERT','BEGIN IMMEDIATE')) for sql in statements)
    assert clients[0].get('/api/auth/context').json['data']['identity_notice'] == 'membership_revoked'
    assert clients[0].get('/api/me/membership-application').status_code == 200
    print('AC06：同一只读快照，独立写连接可提交；撤销后开始的新请求拒绝，本人登录仍有效。')


def test_failure_not_empty_or_sensitive_log_and_bootstrap_denied(members, app, monkeypatch, caplog):
    head, clients, _ = members
    original = service.data.lookup
    def fail(*_): raise sqlite3.OperationalError('含模拟敏感值15')
    monkeypatch.setattr(service.data, 'lookup', fail)
    response = lookup(clients[0])
    assert response.status_code == 503 and response.json['code'] == 'DATABASE_UNAVAILABLE'
    assert '含模拟敏感值15' not in response.text + caplog.text
    assert 'Platform14_1' not in caplog.text
    monkeypatch.setattr(service.data, 'lookup', original)
    assert lookup(clients[0]).status_code == 200
    app.config['APP_MODE'] = 'bootstrap'
    assert lookup(head).status_code == lookup(clients[0]).status_code == 403

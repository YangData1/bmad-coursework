"""1.8真实请求/文件库：绑定、时间、异常、同一身份及正式撤销联动。"""

import json
import re
import sqlite3

import pytest

from app.data.database import opened
from app.infrastructure.mail import MailDependency
from app.services import email_change as service
from test_auth import register, login
from test_registration import rows
from test_membership_review import setup, post as review
from test_membership_revocation import revoke

PATH = '/api/me/email-change/'


def post(client, action, body):
    csrf = client.get('/api/auth/csrf').json['data']['csrf_token']
    return client.post(PATH + action, json=body, headers={'X-CSRFToken': csrf})


def binding(flow, code):
    return {k: flow[k] for k in ('flow_id', 'flow_token', 'generation', 'submission_version', 'email')} | {'code': code}


def start(app, client, email='changed18@example.org'):
    response = post(client, 'start', {'email': email})
    assert response.status_code == 200, response.json['code']
    code = re.search(r'验证码：([0-9]{6})', app.extensions['mail'].deliveries[-1]['body']).group(1)
    return response.json['data'], code


@pytest.fixture
def owner(app, client):
    account = register(app, client, login_name='Change_甲', email='original18@example.org')
    assert login(client, 'Change_甲').status_code == 200
    return client, account


def test_old_until_verified_and_atomic_identity_and_sessions(owner, app, monkeypatch):
    own, original = owner
    other = app.test_client()
    assert login(other, 'Change_甲').status_code == 200
    before = rows(app, 'accounts')
    monkeypatch.setattr(service.secrets, 'randbelow', lambda _: 1234)
    flow, code = start(app, own)
    assert code == '001234' and rows(app, 'accounts') == before
    assert own.get('/api/me/account').json['data']['account']['email'] == original['email']
    assert login(app.test_client(), original['email']).status_code == 200
    assert post(own, 'complete', binding(flow, code)).json['code'] == 'EMAIL_CHANGED'
    saved = rows(app, 'accounts')[0]
    assert {k: v for k, v in saved.items() if k not in {'email', 'email_key', 'email_version'}} == {k: v for k, v in before[0].items() if k not in {'email', 'email_key', 'email_version'}}
    assert saved['email'] == flow['email'] and saved['email_version'] == 2
    for c in [own, other]:
        assert c.get('/api/me/account').json['data']['account']['account_id'] == saved['id']
    for identifier in [saved['email'], original['login_name']]:
        assert login(app.test_client(), identifier).json['data']['account']['account_id'] == saved['id']
    assert login(app.test_client(), original['email']).status_code == 401
    assert post(own, 'complete', binding(flow, code)).status_code == 409
    challenge = [c for c in rows(app, 'email_challenges') if c['flow_id'] == flow['flow_id']][0]
    assert challenge['consumed_at'] is not None and challenge['invalidated_at'] is None
    assert len(rows(app, 'accounts')) == 1
    assert code not in flow.values() and 'code_mac' not in flow and 'password_hash' not in json.dumps(flow)


@pytest.mark.parametrize('address', ['', 'bad', '\nalpha@example.org', 'a@exa\rmple.org', None, 1])
def test_invalid_email_keeps_old_and_flow(owner, app, address):
    own, _ = owner
    before = rows(app, 'accounts'), rows(app, 'email_flows')
    response = post(own, 'start', {'email': address})
    assert response.status_code == 422 and 'email' in response.json['field_errors']
    assert (rows(app, 'accounts'), rows(app, 'email_flows')) == before


def test_normalization_and_duplicate_at_prepare_and_finish(owner, app):
    own, _ = owner
    flow, code = start(app, own, ' Local.Name+tag@例子。公司.cn ')
    assert rows(app, 'email_flows')[-1]['target_email_key'] == 'Local.Name+tag@xn--fsqu00a.xn--55qx5d.cn'
    competitor = app.test_client()
    registered = register(app, competitor, login_name='Occupy18', email='Local.Name+tag@xn--fsqu00a.xn--55qx5d.cn')
    before = rows(app, 'accounts')
    response = post(own, 'complete', binding(flow, code))
    assert response.status_code == 409 and response.json['code'] == 'EMAIL_REGISTERED'
    assert 'Occupy18' not in response.text and registered['email'] not in response.text
    assert rows(app, 'accounts') == before
    assert rows(app, 'email_challenges')[-2]['consumed_at'] is None
    assert post(own, 'start', {'email': registered['email']}).json['code'] == 'EMAIL_REGISTERED'
    assert post(own, 'start', {'email': owner[1]['email']}).json['code'] == 'EMAIL_UNCHANGED'


def test_auth_csrf_whitelist_and_cross_account_purpose_target(owner, app):
    own, _ = owner
    flow, code = start(app, own)
    other = app.test_client()
    register(app, other, login_name='Change_乙', email='other18@example.org')
    login(other, 'Change_乙')
    before = rows(app, 'accounts')
    for action, body in [('start', {'email': 'x@example.org'}), ('complete', binding(flow, code))]:
        anonymous = app.test_client()
        assert post(anonymous, action, body).status_code == 401
        for headers in [{}, {'X-CSRFToken': 'bad'}]:
            assert own.post(PATH + action, json=body, headers=headers).json['code'] == 'CSRF_INVALID'
        assert post(own, action, body | {'account_id': 99}).status_code in {409, 422}
    assert post(other, 'complete', binding(flow, code)).json['code'] == 'FLOW_INVALID'
    for key, value in [('email', 'other-target@example.org'), ('generation', 2), ('flow_token', 'x' * 43)]:
        assert post(own, 'complete', binding(flow, code) | {key: value}).json['code'] == 'FLOW_INVALID'
    registration = next(f for f in rows(app, 'email_flows') if f['purpose'] == 'register')
    assert post(own, 'complete', binding(flow, code) | {'flow_id': registration['id']}).json['code'] == 'FLOW_INVALID'
    with own.session_transaction() as session:
        session['auth_version'] = 0
    assert post(own, 'start', {'email': 'x@example.org'}).json['code'] == 'SESSION_RESET'
    assert post(own, 'complete', binding(flow, code)).json['code'] == 'SESSION_RESET'
    assert rows(app, 'accounts') == before


@pytest.mark.parametrize('code', [123456, '１２３４５６', '12345', '1234567', ' 123456', '12345a', None])
def test_ascii_string_format(owner, app, code):
    flow, _ = start(app, owner[0])
    assert post(owner[0], 'complete', binding(flow, code)).status_code == 422
    assert rows(app, 'email_challenges')[-1]['failed_attempts'] == 0


@pytest.mark.parametrize('elapsed,expected', [(599999, 200), (600000, 409), (600001, 409)])
def test_expiry_boundary(owner, app, monkeypatch, elapsed, expected):
    clock = [1_800_000_000_000]
    monkeypatch.setattr(service, 'now_ms', lambda: clock[0])
    flow, code = start(app, owner[0])
    clock[0] += elapsed
    assert post(owner[0], 'complete', binding(flow, code)).status_code == expected
    assert rows(app, 'accounts')[0]['email_version'] == (2 if expected == 200 else 1)


def test_fifth_error_is_committed(owner, app):
    flow, code = start(app, owner[0])
    wrong = '000000' if code != '000000' else '000001'
    for i in range(1, 6):
        assert post(owner[0], 'complete', binding(flow, wrong)).status_code == 422
        current = rows(app, 'email_challenges')[-1]
        assert current['failed_attempts'] == i and (current['invalidated_at'] is not None) == (i == 5)
    assert post(owner[0], 'complete', binding(flow, code)).json['code'] == 'CODE_UNAVAILABLE'
    assert rows(app, 'accounts')[0]['email_version'] == 1


@pytest.mark.parametrize('send_state,expected', [('accepted', 200), ('unknown', 200), ('failed', 409)])
def test_resend_boundaries_distinct_code_and_failed_no_restore(owner, app, monkeypatch, send_state, expected):
    clock = [1_800_000_000_000]
    monkeypatch.setattr(service, 'now_ms', lambda: clock[0])
    candidates = iter([1234, 1234, 9876])
    monkeypatch.setattr(service.secrets, 'randbelow', lambda _: next(candidates))
    first, code = start(app, owner[0])
    before = rows(app, 'email_flows'), rows(app, 'email_challenges')
    clock[0] += 59999
    response = post(owner[0], 'start', {'email': first['email']})
    assert response.json['code'] == 'RESEND_TOO_EARLY' and 'flow_token' not in response.text
    assert (rows(app, 'email_flows'), rows(app, 'email_challenges')) == before
    clock[0] += 1
    mail = app.extensions['mail']; original = mail.send
    def send(**kwargs):
        original(**kwargs)
        return send_state
    monkeypatch.setattr(mail, 'send', send)
    second, new_code = start(app, owner[0])
    assert new_code == '009876' and new_code != code and second['flow_token'] != first['flow_token']
    assert post(owner[0], 'complete', binding(first, code)).json['code'] == 'FLOW_INVALID'
    assert post(owner[0], 'complete', binding(second, new_code)).status_code == expected


def test_unconfigured_and_callback_failure_prepared_usable(owner, app, monkeypatch):
    mail = app.extensions['mail']
    app.extensions['mail'] = MailDependency()
    count = len(rows(app, 'email_flows'))
    assert post(owner[0], 'start', {'email': 'new@example.org'}).json['code'] == 'MAIL_NOT_CONFIGURED'
    assert len(rows(app, 'email_flows')) == count
    app.extensions['mail'] = mail
    def fail(*_):
        raise sqlite3.OperationalError('明确虚构回写失败')
    monkeypatch.setattr(service, 'send_callback', fail)
    flow, code = start(app, owner[0])
    assert flow['send_state'] == 'unknown' and rows(app, 'email_challenges')[-1]['send_state'] == 'prepared'
    assert post(owner[0], 'complete', binding(flow, code)).status_code == 200


@pytest.mark.parametrize('phase', ['replace_email', 'consume', 'close_old_capabilities'])
def test_fault_rolls_back_all_then_retry(owner, app, monkeypatch, phase):
    first, _ = start(app, owner[0], 'other-flow18@example.org')
    flow, code = start(app, owner[0])
    before = {table: rows(app, table) for table in ['accounts', 'email_flows', 'email_challenges']}
    original = getattr(service.data, phase)
    def fail(*args):
        original(*args)
        raise RuntimeError('明确虚构中段故障')
    monkeypatch.setattr(service.data, phase, fail)
    assert post(owner[0], 'complete', binding(flow, code)).status_code == 500
    assert {table: rows(app, table) for table in before} == before
    monkeypatch.setattr(service.data, phase, original)
    assert post(owner[0], 'complete', binding(flow, code)).status_code == 200
    assert all(f['closed_at'] is not None for f in rows(app, 'email_flows'))
    assert any(c['flow_id'] == first['flow_id'] and c['invalidated_at'] is not None for c in rows(app, 'email_challenges'))


def test_real_revocation_contact_login_and_head_preserved(setup, app):
    head, original_head, clients, accounts = setup
    for account in accounts[:2]:
        assert review(head, account['id']).status_code == 200
    own, target = clients[0], accounts[0]['id']
    assert revoke(head, target).status_code == 200
    before = {table: rows(app, table) for table in ['accounts', 'verified_profiles', 'membership_applications', 'administration_head']}
    flow, code = start(app, own)
    lookup = '/api/platform-accounts/lookup?platform_account=Platform14_0'
    assert clients[1].get(lookup).json['data']['contact']['email'] == accounts[0]['email']
    assert post(own, 'complete', binding(flow, code)).status_code == 200
    assert own.get('/api/auth/context').json['data']['account']['membership_status'] == 'revoked'
    contact = clients[1].get(lookup).json['data']['contact']
    assert contact['email'] == flow['email'] and contact['member_disabled']
    denied = own.get(lookup)
    assert denied.status_code == 403 and not denied.json.get('data') and contact['email'] not in denied.text
    for table in before.keys() - {'accounts'}:
        assert rows(app, table) == before[table]
    head_flow, head_code = start(app, head, 'head-changed18@example.org')
    assert post(head, 'complete', binding(head_flow, head_code)).json['data']['account']['role'] == 'head'
    assert rows(app, 'administration_head') == before['administration_head']
    assert all(a['auth_version'] == 1 for a in rows(app, 'accounts'))
    assert login(app.test_client(), flow['email']).json['data']['account']['account_id'] == target
    assert own.get('/api/me/account').headers['Cache-Control'] == 'no-store'
    with opened(app.config['DATABASE_PATH']) as db:
        assert not db.execute("SELECT name FROM sqlite_master WHERE name='registrations'").fetchall()
        assert db.execute('SELECT count(*) FROM servers').fetchone()[0] == 0
    print('正式撤销→本人换邮箱→有效成员新联系/停用提示→撤销本人403，head换址保持唯一归属；原资格/角色/profile/申请/登录版本保持。')

"""1.2：真实注册/迁移/CSRF与隔离会话。SQL状态推进仅为正式AC允许的测试前置。"""

from concurrent.futures import ThreadPoolExecutor
import json
from threading import Event

from flask import request
import pytest
from werkzeug.security import generate_password_hash

from app.data.database import opened, transaction, get_db
from app.services import auth
from app.services.registration_inputs import RegistrationError
from test_registration import start, binding, post, rows, DETAILS


def auth_post(client, path, body=None, token=None):
    if path == 'notices/ack' and body is None:
        body = {'notice_snapshot': client.get('/api/auth/context').json['data']['identity_notice_snapshot']}
    token = token or client.get('/api/auth/csrf').json['data']['csrf_token']
    return client.post('/api/auth/' + path, json=body or {}, headers={'X-CSRFToken': token})


def register(app, client, **changes):
    flow, code = start(app, client, **changes)
    assert post(client, 'complete', binding(flow, code)).json['code'] == 'REGISTERED'
    return rows(app, 'accounts')[-1]


def login(client, identifier=DETAILS['login_name'], password=DETAILS['password']):
    return auth_post(client, 'login', dict(identifier=identifier, password=password))


def test_dual_identifier_stable_identity_independent_sessions_and_logout(app, client, caplog):
    a = register(app, client)
    other = app.test_client()
    b = register(app, other, login_name='Other_乙', email='other@example.org')
    before = rows(app, 'accounts')
    for value in [DETAILS['email'], '  USER_甲  ']:
        response = login(client, value)
        assert response.status_code == 200
        context = client.get('/api/me/account')
        assert context.json['data']['account'] == dict(account_id=a['id'], login_name=a['login_name'],
            email=a['email'], email_version=1, membership_status='none', management_role='member', role='member')
        assert context.json['data']['permissions'] == dict(own_account=True, shared=False, management=False, head=False)
        assert context.headers['Cache-Control'] == 'no-store'
    for value in ['other@example.org', 'other_乙']:
        assert login(other, value).json['data']['account']['account_id'] == b['id']
    token = client.get('/api/auth/csrf').json['data']['csrf_token']
    assert auth_post(client, 'logout', token=token).json['code'] == 'LOGGED_OUT'
    assert client.get('/api/me/account').status_code == 401
    assert client.get('/api/auth/context').status_code == 401
    assert other.get('/api/me/account').json['data']['account']['account_id'] == b['id']
    assert rows(app, 'accounts') == before
    assert DETAILS['password'] not in caplog.text
    print('AC01/07/11: 双入口稳定ID；独立注册账号隔离；退出不改库、不注销另一人；模拟SMTP。')


@pytest.mark.parametrize('identifier', ['  A.B+X@EXAMPLE.ORG  ', 'A.B+X@example.org'])
def test_email_domain_only_normalized(app, client, identifier):
    register(app, client, email='A.B+X@example.org')
    assert login(client, identifier).status_code == 200
    assert login(client, 'a.b+x@example.org').json['code'] == 'INVALID_CREDENTIALS'
    assert login(client, 'ABX@example.org').json['code'] == 'INVALID_CREDENTIALS'


@pytest.mark.parametrize('separator', ['.', '\u3002', '\uff0e', '\uff61'])
def test_login_preserves_idna_separator_fix(app, client, separator):
    register(app, client, email='Test@例子.中国')
    assert login(client, 'Test@例子' + separator + '中国').status_code == 200


@pytest.mark.parametrize('password', ['密码Abcdef', '  密码abcdef  ', '  密码ABCDEF  ', '  密码Abcdef '])
def test_password_never_trimmed_or_case_folded(app, client, password):
    register(app, client)
    assert login(client, password=password).json['code'] == 'INVALID_CREDENTIALS'
    assert client.get('/api/auth/context').status_code == 401


@pytest.mark.parametrize('identifier,password,field', [('', DETAILS['password'], 'identifier'),
    ('a b', DETAILS['password'], 'identifier'), ('a@b', DETAILS['password'], 'identifier'),
    ('foo@example.org\r\nBcc:x@example.org', DETAILS['password'], 'identifier'),
    (None, DETAILS['password'], 'identifier'), ('good', '', 'password'),
    ('good', '１２３４５６７８', 'password'), ('good', ' '*8, 'password'),
    ('good', 'a'*129, 'password')])
def test_invalid_inputs(client, identifier, password, field):
    response = login(client, identifier, password)
    assert response.status_code == 422 and field in response.json['field_errors']
    assert client.get('/api/auth/context').status_code == 401


def test_unfinished_flow_unknown_identifier_and_extra_fields(app, client):
    start(app, client)
    assert login(client).json['code'] == 'INVALID_CREDENTIALS'
    assert login(client, 'not_registered').json['code'] == 'INVALID_CREDENTIALS'
    for extra in [{'role': 'admin'}, {'account_id': 1}, {'membership_status': 'active'}, {'platform_account': 'x'}]:
        response = auth_post(client, 'login', dict(identifier=DETAILS['email'], password=DETAILS['password']) | extra)
        assert response.status_code == 422
        assert not response.json.get('data')
    assert rows(app, 'accounts') == []


def test_csrf_rotation_minimal_cookie_and_rejections_preserve_session(app, client):
    register(app, client)
    old = client.get('/api/auth/csrf').json['data']['csrf_token']
    with client.session_transaction() as session:
        session['unrelated_old'] = 'must disappear'
    for headers in [{}, {'X-CSRFToken': 'incorrect'}]:
        assert client.post('/api/auth/login', json=dict(identifier=DETAILS['email'], password=DETAILS['password']), headers=headers).json['code'] == 'CSRF_INVALID'
        assert client.get('/api/auth/context').status_code == 401
    response = login(client)
    cookie = response.headers['Set-Cookie']
    assert 'HttpOnly' in cookie and 'SameSite=Lax' in cookie and 'Path=/' in cookie and 'Secure' not in cookie
    assert 'Expires' not in cookie and 'Max-Age' not in cookie
    with client.session_transaction() as session:
        assert set(session) == {'account_id', 'auth_version', 'seen_revocation_seq', 'seen_demotion_seq'}
    for headers in [{}, {'X-CSRFToken': 'incorrect'}, {'X-CSRFToken': old}]:
        assert client.post('/api/auth/logout', json={}, headers=headers).json['code'] == 'CSRF_INVALID'
        assert client.get('/api/auth/context').status_code == 200
    new = client.get('/api/auth/csrf').json['data']['csrf_token']
    assert new != old
    assert auth_post(client, 'logout', token=new).status_code == 200
    with client.session_transaction() as session:
        assert not session


def test_cookie_tamper_version_and_forged_role(app, client):
    register(app, client)
    assert login(client).status_code == 200
    cookie = client.get_cookie('session').value
    client.set_cookie('session', cookie[:-5] + 'wrong')
    response = client.get('/api/me/account')
    assert response.status_code == 401 and not response.json.get('data')
    client.set_cookie('session', cookie)
    with client.session_transaction() as session:
        session.update(role='head', membership_status='active')  # 更强：测试签名合法但旧角色也不可授权。
    assert client.get('/api/auth/context').json['data']['permissions']['shared'] is False
    with client.session_transaction() as session:
        session['auth_version'] += 1
    assert client.get('/api/me/account').json['code'] == 'SESSION_RESET'


@pytest.mark.parametrize('change', ['hash', 'version', 'both'])
def test_login_password_version_race_real_independent_connection(app, client, monkeypatch, change):
    account = register(app, client)
    reached, resume = Event(), Event()
    original = auth.check_password_hash
    new_password = 'NewPassword_新'
    new_hash = generate_password_hash(new_password)
    def paused(hash_value, password):
        result = original(hash_value, password)
        reached.set()
        assert resume.wait(10)
        return result
    monkeypatch.setattr(auth, 'check_password_hash', paused)
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(login, client)
        assert reached.wait(10)
        try:
            with opened(app.config['DATABASE_PATH']) as db, transaction(db):
                if change in {'hash', 'both'}:
                    db.execute('UPDATE accounts SET password_hash=? WHERE id=?', (new_hash, account['id']))
                if change in {'version', 'both'}:
                    db.execute('UPDATE accounts SET auth_version=auth_version+1 WHERE id=?', (account['id'],))
        finally:
            resume.set()
        assert pending.result(timeout=10).json['code'] == 'LOGIN_CHANGED'
    assert client.get('/api/me/account').status_code == 401
    monkeypatch.setattr(auth, 'check_password_hash', original)
    assert login(client, password=new_password if change != 'version' else DETAILS['password']).status_code == 200
    print(f'AC06 {change}: 哈希验证暂停时独立连接可写；推进后旧验证拒绝，新凭据可用。非真实找回。')


def test_old_version_new_request_and_current_roles_from_database(app, client):
    account = register(app, client)
    assert login(client).status_code == 200
    with opened(app.config['DATABASE_PATH']) as db, transaction(db):
        db.execute("UPDATE accounts SET membership_status='revoked',revocation_seq=1 WHERE id=?", (account['id'],))
    assert client.get('/api/me/account').json['data']['account']['membership_status'] == 'revoked'
    assert login(client).json['data']['account']['membership_status'] == 'revoked'
    with opened(app.config['DATABASE_PATH']) as db, transaction(db):
        db.execute('UPDATE accounts SET auth_version=auth_version+1 WHERE id=?', (account['id'],))
    assert client.get('/api/me/account').json['code'] == 'SESSION_RESET'
    print('AC05/06：受控撤销及版本推进仅测试状态；未实现撤销/找回业务。')


def test_scope_head_parse_and_bootstrap_boundary_using_labelled_fixture(app, client):
    # 测试专用受保护入口，不在产品注册任何共享/管理业务。
    @app.get('/api/test-scope')
    def probe():
        try:
            with transaction(get_db(), write=False):
                auth.require_scope(get_db(), request.args['scope'])
            return {'allowed': True}
        except RegistrationError as error:
            return {'code': error.code}, error.status
    account = register(app, client)
    assert client.get('/api/test-scope?scope=shared').status_code == 401
    login(client)
    assert client.get('/api/test-scope?scope=shared').status_code == 403
    with opened(app.config['DATABASE_PATH']) as db, transaction(db):
        db.execute("UPDATE accounts SET membership_status='active',management_role='admin' WHERE id=?", (account['id'],))
        db.execute('INSERT INTO administration_head VALUES(1,?,1)', (account['id'],))
    context = client.get('/api/auth/context').json['data']
    assert context['account']['role'] == 'head' and context['permissions']['head'] is True
    app.config['APP_MODE'] = 'bootstrap'
    for scope in ('shared', 'management', 'head'):
        assert client.get('/api/test-scope?scope=' + scope).status_code == 403
    assert client.get('/api/me/account').status_code == 200
    print('AC05：仅test夹具模拟active/admin/head解析；bootstrap共享/管理仍拒绝。非真实审核或T-02。')


def test_context_database_failure_not_empty_or_revoked(app, client, monkeypatch):
    import sqlite3
    register(app, client); login(client)
    monkeypatch.setattr(auth.data, 'by_id', lambda *args: (_ for _ in ()).throw(sqlite3.OperationalError('fixture failure')))
    response = client.get('/api/auth/context')
    assert response.status_code == 503 and response.json['code'] == 'DATABASE_UNAVAILABLE'
    assert not response.json.get('data')
    assert 'revoked' not in response.text

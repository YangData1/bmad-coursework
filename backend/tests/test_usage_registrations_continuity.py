"""E1-R1/R2/R3：本故事真实登记接续既有真实身份业务，不以fixture冒充联动。"""
import pytest

from app import create_app
from app.data.database import opened
from test_auth import login
from test_membership_review import setup, post as review
from test_membership import post as apply
from test_membership_revocation import revoke
from test_member_profile import post as profile_post
from test_email_change import start as email_start, post as email_post, binding
from test_password_reset import grant, complete, NEW_PASSWORD
from test_usage_registrations import usage, post, rows, FUTURE


def assert_retained(app, before):
    assert rows(app) == before


def test_real_revocation_reapplication_rejection_reset_reapproval(usage, app):
    head, clients, accounts, sid, _ = usage
    owner, target = clients[0], accounts[0]['id']
    assert post(owner, sid, FUTURE).status_code == 201
    before = rows(app)
    assert revoke(head, target).status_code == 200
    assert_retained(app, before)
    assert login(owner, accounts[0]['login_name']).status_code == 200
    assert owner.get(f'/api/servers/{sid}').status_code == 403 and post(owner, sid).status_code == 403
    assert apply(owner, {'platform_account': 'Platform14_0', 'research_group': '虚构重申组', 'expected_version': 2}).status_code == 200
    assert owner.get(f'/api/servers/{sid}').status_code == 403
    assert review(head, target, 'rejected', version=3, reason='虚构资料待补正').status_code == 200
    assert owner.get(f'/api/servers/{sid}').status_code == 403
    reset = app.test_client()
    _, _, capability = grant(app, reset, accounts[0]['email'])
    assert complete(reset, capability).status_code == 200
    assert owner.get(f'/api/servers/{sid}').status_code == 401
    assert login(owner, accounts[0]['login_name'], NEW_PASSWORD).status_code == 200
    assert owner.get(f'/api/servers/{sid}').status_code == 403 and post(owner, sid).status_code == 403
    assert apply(owner, {'platform_account': 'Platform14_0', 'research_group': '虚构再核对', 'expected_version': 4}).status_code == 200
    assert review(head, target, version=5).status_code == 200
    context = owner.get('/api/auth/context').json['data']['account']
    assert context['account_id'] == target and context['role'] == 'member' and context['membership_status'] == 'active'
    assert owner.get(f'/api/servers/{sid}').json['data']['registration']['id'] == before[0]['id']
    assert post(owner, sid).json['code'] == 'REGISTRATION_EXISTS'
    assert_retained(app, before)
    print('AC11/E1-R1真实创建→撤销→登录→重申/拒绝→找回不恢复→补正/重审；未结束原行逐字段保持。')


@pytest.mark.parametrize('kind', ['member', 'head'])
def test_real_profile_email_password_stable_ownership_both_login_and_restart(usage, app, kind):
    head, clients, accounts, sid, head_account = usage
    owner, account = (clients[0], accounts[0]) if kind == 'member' else (head, head_account)
    assert post(owner, sid, FUTURE).status_code == 201
    before = rows(app)
    old = app.test_client()
    assert login(old, account['login_name']).status_code == 200
    platform = 'Usage_Changed_' + kind
    assert profile_post(head, account['id'], platform, '虚构当前课题组').status_code == 200
    assert_retained(app, before)
    address = 'usage-new-' + kind + '@example.org'
    flow, code = email_start(app, owner, address)
    assert email_post(owner, 'complete', binding(flow, code)).status_code == 200
    assert_retained(app, before)
    contact = clients[1].get('/api/platform-accounts/lookup', query_string={'platform_account': platform}).json['data']['contact']
    assert contact['research_group'] == '虚构当前课题组' and contact['email'] == address
    assert owner.get('/api/me/account').json['data']['account']['email'] == address
    reset = app.test_client()
    _, _, capability = grant(app, reset, address)
    assert complete(reset, capability).status_code == 200
    for actor in [owner, old]:
        assert actor.get(f'/api/servers/{sid}').json['code'] == 'SESSION_RESET'
        assert post(actor, sid).status_code == 401
    for identifier in [account['login_name'], address]:
        fresh = app.test_client()
        assert login(fresh, identifier, NEW_PASSWORD).json['data']['account']['account_id'] == account['id']
        assert fresh.get(f'/api/servers/{sid}').json['data']['registration'] == service_row(before[0])
    assert_retained(app, before)
    restarted = create_app({key: app.config[key] for key in ['APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY']})
    fresh = restarted.test_client()
    assert login(fresh, address, NEW_PASSWORD).status_code == 200
    assert fresh.get(f'/api/servers/{sid}').json['data']['registration']['id'] == before[0]['id']
    with opened(app.config['DATABASE_PATH']) as third:
        assert not third.execute('PRAGMA foreign_key_check').fetchall()
    assert_retained(app, before)
    print('AC12/E1-R2真实登记→核对关联→Mock验证换邮箱→找回→双入口/旧登录拒绝→同库重启；', kind)


def service_row(row):
    from app.services.usage_registrations import serialize
    return serialize(row)

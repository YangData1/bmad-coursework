"""真实self终态与未结束N，经已交付身份维护/再创建/重启保持。"""
from app import create_app
from app.data.database import opened
from test_auth import login
from test_membership_review import setup, post as review
from test_membership import post as apply
from test_membership_revocation import revoke
from test_member_profile import post as profile_post
from test_email_change import start as email_start, post as email_post, binding
from test_password_reset import grant, complete, NEW_PASSWORD
from test_servers import post as server_post
from test_usage_registrations import usage, post, rows, FUTURE
from test_end_registrations import end


def test_actual_terminal_reapplication_profile_email_reset_new_and_restart(usage, app):
    head, clients, accounts, sid, _ = usage
    owner, account = clients[0], accounts[0]
    rid = post(owner, sid, FUTURE).json['data']['registration']['id']
    assert end(owner, rid).status_code == 200
    other_sid = server_post(head, {'name': '虚构未结束保留目标24'}).json['data']['server']['id']
    assert post(owner, other_sid).status_code == 201
    original = rows(app)
    assert revoke(head, account['id']).status_code == 200
    assert end(owner, rid).status_code == 403
    assert apply(owner, {'platform_account': 'Platform14_0', 'research_group': '虚构重申24', 'expected_version': 2}).status_code == 200
    assert owner.get(f'/api/registrations/{rid}').status_code == 403
    assert review(head, account['id'], 'rejected', version=3, reason='虚构补正').status_code == 200
    assert apply(owner, {'platform_account': 'Platform14_0', 'research_group': '虚构重审24', 'expected_version': 4}).status_code == 200
    assert review(head, account['id'], version=5).status_code == 200
    assert rows(app) == original
    assert owner.get(f'/api/servers/{sid}').json['data']['registration'] is None
    assert owner.get(f'/api/servers/{other_sid}').json['data']['registration']['id'] == original[1]['id']
    assert profile_post(head, account['id'], 'EndCurrent24', '虚构核对24', version=2).status_code == 200
    flow, code = email_start(app, owner, 'end-current24@example.org')
    assert email_post(owner, 'complete', binding(flow, code)).status_code == 200
    reset = app.test_client(); _, _, capability = grant(app, reset, 'end-current24@example.org')
    assert complete(reset, capability).status_code == 200
    assert owner.get(f'/api/registrations/{rid}').status_code == 401
    assert login(owner, 'end-current24@example.org', NEW_PASSWORD).status_code == 200
    assert rows(app) == original
    assert owner.get(f'/api/registrations/{rid}').json['data']['registration']['end_kind'] == 'self'
    new = post(owner, sid).json['data']['registration']
    assert new['id'] != rid and rows(app)[:2] == original
    frozen = rows(app)
    assert end(owner, rid).json['code'] == 'ALREADY_ENDED' and rows(app) == frozen
    restarted = create_app({key: app.config[key] for key in ['APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY']})
    fresh = restarted.test_client(); assert login(fresh, account['login_name'], NEW_PASSWORD).status_code == 200
    assert fresh.get(f'/api/registrations/{rid}').json['data']['registration']['ended_at'] is not None
    assert fresh.get(f'/api/servers/{sid}').json['data']['registration']['id'] == new['id']
    assert rows(app) == frozen
    with opened(app.config['DATABASE_PATH']) as third:
        assert not third.execute('PRAGMA foreign_key_check').fetchall()
        assert third.execute('SELECT count(*) FROM administration_head').fetchone()[0] == 1
    print('AC12/14 E1-R1/R2真实终态R+未结束N→撤销/重申/拒绝/补正/重审→核对→Mock换邮箱/找回→新建→旧请求→同库重启通过。')

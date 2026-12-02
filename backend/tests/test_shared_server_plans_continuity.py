"""共享表经真实资格/资料/邮箱/密码业务变化，登记逐字段保持。"""
from app import create_app
from app.data.database import opened
from test_auth import login
from test_membership_review import setup, post as review
from test_membership import post as apply
from test_membership_revocation import revoke
from test_member_profile import post as profile_post
from test_email_change import start as email_start, post as email_post, binding
from test_password_reset import grant, complete, NEW_PASSWORD
from test_usage_registrations import usage, post, rows
from test_shared_server_plans import shared, detail, assert_contact


def test_real_revocation_draft_rejection_reset_reapproval_shared_history(shared, app):
    head, clients, accounts, sid, _ = shared
    owner, observer, aid = clients[0], clients[2], accounts[0]['id']
    before = rows(app)
    assert revoke(head, aid).status_code == 200
    for step in ['revoked', 'pending', 'rejected', 'reset']:
        if step == 'pending':
            assert login(owner, accounts[0]['login_name']).status_code == 200
            assert apply(owner, dict(platform_account='DraftOnly23', research_group='草稿不得公开23', expected_version=2)).status_code == 200
        elif step == 'rejected':
            assert review(head, aid, 'rejected', 3, '虚构私有审核原因23').status_code == 200
        elif step == 'reset':
            _, _, capability = grant(app, app.test_client(), accounts[0]['email'])
            assert complete(app.test_client(), capability).status_code == 200
            assert owner.get(f'/api/servers/{sid}').status_code == 401
            assert login(owner, accounts[0]['login_name'], NEW_PASSWORD).status_code == 200
        item = assert_contact(observer, sid, aid, 'Platform14_0', '虚构申请组0', accounts[0]['email'], True)
        assert item['id'] == before[0]['id'] and rows(app) == before
        assert owner.get(f'/api/servers/{sid}').status_code == 403 and post(owner, sid).status_code == 403
        assert '草稿不得公开23' not in str(detail(observer, sid))
    assert apply(owner, dict(platform_account='Platform14_0', research_group='真实重审已核对23', expected_version=4)).status_code == 200
    assert review(head, aid, version=5).status_code == 200
    assert_contact(observer, sid, aid, 'Platform14_0', '真实重审已核对23', accounts[0]['email'])
    assert detail(owner, sid)['registration']['id'] == before[0]['id']
    context = owner.get('/api/auth/context').json['data']['account']
    assert context['account_id'] == aid and context['role'] == 'member'
    assert post(owner, sid).status_code == 409 and rows(app) == before
    print('AC05/E1-R1：真实撤销→原账号登录/重申/拒绝→Mock找回仍无权→再获批，遗留/当前联系/原登记保持。')


def test_current_profile_email_before_after_password_restart_stable_account(shared, app):
    head, clients, accounts, sid, _ = shared
    owner, observer, account = clients[0], clients[2], accounts[0]
    before = rows(app)
    assert_contact(observer, sid, account['id'], 'Platform14_0', '虚构申请组0', account['email'])
    assert profile_post(head, account['id'], 'SharedChanged23 <script>', '虚构新组23 <script>').status_code == 200
    assert_contact(observer, sid, account['id'], 'SharedChanged23 <script>', '虚构新组23 <script>', account['email'])
    flow, code = email_start(app, owner, 'shared-current23@example.org')
    assert_contact(observer, sid, account['id'], 'SharedChanged23 <script>', '虚构新组23 <script>', account['email'])
    assert email_post(owner, 'complete', binding(flow, code)).status_code == 200
    assert_contact(observer, sid, account['id'], 'SharedChanged23 <script>', '虚构新组23 <script>', 'shared-current23@example.org')
    _, _, capability = grant(app, app.test_client(), 'shared-current23@example.org')
    assert complete(app.test_client(), capability).status_code == 200
    assert owner.get(f'/api/servers/{sid}').json['code'] == 'SESSION_RESET'
    assert_contact(observer, sid, account['id'], 'SharedChanged23 <script>', '虚构新组23 <script>', 'shared-current23@example.org')
    assert rows(app) == before
    restarted = create_app({k: app.config[k] for k in ['APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY']})
    for identifier in [account['login_name'], 'shared-current23@example.org']:
        fresh = restarted.test_client()
        assert login(fresh, identifier, NEW_PASSWORD).status_code == 200
        assert detail(fresh, sid)['registration']['id'] == before[0]['id']
        assert detail(fresh, sid)['plans'][0]['account_id'] == account['id']
    with opened(app.config['DATABASE_PATH']) as third:
        assert not third.execute('PRAGMA foreign_key_check').fetchall()
    assert rows(app) == before
    print('AC06/13/E1-R2：真实关联核对/Mock换邮箱前后/找回/双登录入口/同库重启，当前联系同源、稳定账号归属。')

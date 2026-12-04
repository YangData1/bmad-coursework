"""完整F7/E1-R4：真实三类登记、身份维护、交接后离组及最新归属启动。"""
import pytest
import sqlite3
from app import create_app
from app.config import ConfigurationError
from app.data.database import opened
from test_head_transfer import transfer_ready, usage, setup, payload, transfer, assert_transfer_only
from test_administration import appoint, PATH
from test_administration_demotion import demote
from test_usage_registrations import post as create
from test_end_registrations import end
from test_update_registrations import update, AT
from test_server_disabling import disable, snapshot
from test_server_enabling import enable
from test_servers import post as new_server
from test_membership_review import post as review
from test_membership_revocation import revoke
from test_membership import post as apply
from test_member_profile import post as profile
from test_auth import login


def three_states(head, new, sid):
    ids = {}
    for label, client in [('old',head),('new',new)]:
        ended = create(client, sid).json['data']['registration']; assert end(client, ended['id']).status_code == 200
        closed = create(client, sid).json['data']['registration']; ids[label] = {'self':ended,'server_disabled':closed}
    assert disable(head, sid).status_code == 200 and enable(head, sid).status_code == 200
    for label, client in [('old',head),('new',new)]: ids[label]['open'] = create(client, sid).json['data']['registration']
    return ids


def test_both_parties_three_states_real_member_and_management_work(transfer_ready, app):
    head, clients, accounts, sid, original = transfer_ready; new = clients[0]; target = accounts[0]['id']
    ids = three_states(head, new, sid); assert create(clients[1], sid).status_code == 201
    body = payload(head, target); before = snapshot(app); assert transfer(head, body).status_code == 200
    assert_transfer_only(before, snapshot(app), target)
    for label, client in [('old',head),('new',new)]:
        for kind, record in ids[label].items():
            r = client.get(f'/api/registrations/{record["id"]}').json['data']['registration']
            assert r['end_kind'] == (None if kind == 'open' else kind)
        mine = ids[label]['open']; other = ids['new' if label == 'old' else 'old']['open']
        assert create(client, sid).json['code'] == 'REGISTRATION_EXISTS'
        assert update(client, other['id'], dict(AT,expected_version=1)).status_code == 403
        assert end(client, other['id']).status_code == 403
        assert update(client, mine['id'], dict(AT,expected_version=1)).status_code == 200
        assert end(client, mine['id']).status_code == 200
        assert create(client, sid).status_code == 201
        assert new_server(client, {'name':f'交接后{label}普通管理'}).status_code == 201
    assert review(head, accounts[2]['id']).status_code == 200
    assert appoint(new, accounts[1]['id']).status_code == 200 and demote(new, accounts[1]['id']).status_code == 200
    after = snapshot(app)
    old_ids = {r['id'] for group in ids.values() for kind,r in group.items() if kind != 'open'}
    assert [r for r in before['registrations'] if r['id'] in old_ids] == [r for r in after['registrations'] if r['id'] in old_ids]
    assert head.get(PATH).status_code == 403 and new.get(PATH).status_code == 200
    print('HEAD_TRANSFER AC05/12/17: real both-party self/disabled/open; old sessions shared/ordinary management/own writes; other ownership denied.')


@pytest.mark.parametrize('finish_first', [False,True])
def test_complete_f7_transfer_then_demote_then_revoke_reapply(finish_first, transfer_ready, app):
    head, clients, accounts, sid, original = transfer_ready; new = clients[0]; target = accounts[0]['id']; h = original['id']
    ids = three_states(head, new, sid)
    assert demote(head, h).status_code == 409 and revoke(head, h).status_code == 403
    assert transfer(head, payload(head, target)).status_code == 200
    assert revoke(new, h).status_code == 403
    if finish_first: assert end(head, ids['old']['open']['id']).status_code == 200
    before = snapshot(app)
    assert demote(new, h).status_code == 200
    notice = head.get('/api/auth/context').json['data']; assert notice['identity_notice'] == 'management_demoted' and notice['permissions']['shared']
    assert revoke(new, h).status_code == 200
    ctx = head.get('/api/auth/context').json['data']; assert ctx['identity_notice'] == 'membership_revoked' and not ctx['permissions']['shared']
    assert head.get(f'/api/servers/{sid}').status_code == 403 and create(head, sid).status_code == 403
    plans = new.get(f'/api/servers/{sid}').json['data']['plans']
    if not finish_first: assert any(p['account_id'] == h and p['member_disabled'] for p in plans)
    assert snapshot(app)['registrations'] == before['registrations']
    assert apply(head, dict(platform_account='Head14',research_group='原主管重新申请',expected_version=2)).status_code == 200
    assert review(new, h, 'rejected', version=3, reason='需补正').status_code == 200
    assert head.get(f'/api/servers/{sid}').status_code == 403
    assert apply(head, dict(platform_account='Head14',research_group='原主管补正',expected_version=4)).status_code == 200
    assert review(new, h, version=5).status_code == 200
    restored = head.get('/api/auth/context').json['data']; assert restored['account']['role'] == 'member' and restored['permissions']['shared']
    assert not restored['permissions']['management'] and not restored['permissions']['head']
    after = snapshot(app); assert after['registrations'] == before['registrations']
    assert after['administration_head'][0]['account_id'] == target
    print('HEAD_TRANSFER_F7', 'normal_self_finish' if finish_first else 'unfinished_does_not_block_revocation', 'real transfer/demotion/revoke/reapply/reject/correct/approve; original stable IDs and three states.')


@pytest.mark.parametrize('kind', ['profile','email','password'])
def test_target_identity_maintenance_does_not_invalidate_role_snapshot(transfer_ready, app, kind):
    from test_email_change import start as email_start, post as email_post, binding
    from test_password_reset import grant, complete, NEW_PASSWORD
    head, clients, accounts, sid, _ = transfer_ready; target = accounts[0]['id']; new = clients[0]
    ids = three_states(head, new, sid); body = payload(head, target)
    if kind == 'profile': assert profile(head, target, 'TransferChanged33', '交接前核对关联').status_code == 200
    elif kind == 'email':
        flow, code = email_start(app, new, 'transfer-current33@example.org'); assert email_post(new, 'complete', binding(flow, code)).status_code == 200
    else:
        reset = app.test_client(); _, _, cap = grant(app, reset, accounts[0]['email']); assert complete(reset, cap).status_code == 200
        assert new.get('/api/auth/context').json['code'] == 'SESSION_RESET'
    before = snapshot(app); assert transfer(head, body).status_code == 200
    assert_transfer_only(before, snapshot(app), target)
    if kind == 'password': assert login(new, 'Review_申请0', NEW_PASSWORD).status_code == 200
    assert new.get('/api/auth/context').json['data']['account']['role'] == 'head'
    assert snapshot(app)['registrations'] == before['registrations']


def test_latest_head_guard_bootstrap_restart_and_invalid_fault_copy(transfer_ready, app, tmp_path):
    head, clients, accounts, _, _ = transfer_ready; target = accounts[0]['id']
    assert transfer(head, payload(head, target)).status_code == 200
    new = clients[0]; assert demote(new, target).status_code == 409 and revoke(new, target).status_code == 403
    before = snapshot(app)
    with opened(app.config['DATABASE_PATH']) as db:
        for sql in ['DELETE FROM administration_head', 'UPDATE administration_head SET account_id=NULL',
                    f"UPDATE accounts SET management_role='member' WHERE id={target}", f'DELETE FROM accounts WHERE id={target}']:
            with pytest.raises(sqlite3.IntegrityError): db.execute(sql)
    assert snapshot(app) == before

    app.config['APP_MODE'] = 'bootstrap'
    result = app.test_cli_runner().invoke(args=['bootstrap-head','--login','Review_主管'])
    assert result.exit_code != 0 and 'HEAD_EXISTS' in result.output
    app.config['APP_MODE'] = 'development'
    config = {k: app.config[k] for k in ['APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY']}
    restarted = create_app(config); again = restarted.test_client(); assert login(again, 'Review_申请0').status_code == 200
    assert again.get('/api/auth/context').json['data']['account']['role'] == 'head' and snapshot(app) == before
    # 明确损坏的另一路径故障副本，只验证启动防护，不作为业务交接路径。
    fault = tmp_path/'fault-head.sqlite3'
    with opened(app.config['DATABASE_PATH']) as source, sqlite3.connect(fault) as destination: source.backup(destination)
    with sqlite3.connect(fault) as db:
        db.execute('DROP TRIGGER head_delete_guard'); db.execute('DELETE FROM administration_head')
    with pytest.raises(ConfigurationError): create_app(config | {'DATABASE_PATH':fault})
    assert snapshot(app) == before

def test_target_real_demotion_reappointment_rejects_old_snapshot_without_revocation(transfer_ready, app):
    head, clients, accounts, *_ = transfer_ready; target = accounts[0]['id']; old = payload(head, target)
    assert demote(head, target).status_code == 200 and appoint(head, target).status_code == 200
    fresh = payload(head, target)
    assert fresh['expected_revocation_seq'] == old['expected_revocation_seq']
    assert fresh['expected_demotion_seq'] == old['expected_demotion_seq'] + 1
    before = snapshot(app); assert transfer(head, old).status_code == 409 and snapshot(app) == before
    assert transfer(head, fresh).status_code == 200


def test_actual_old_notice_ack_across_head_period_cannot_swallow_new_demotion(transfer_ready, app):
    from test_auth import auth_post
    head, clients, accounts, _, original = transfer_ready; new = clients[0]; target = accounts[0]['id']; old_id = original['id']
    assert transfer(head, payload(head, target)).status_code == 200
    assert demote(new, old_id).status_code == 200
    old_notice = head.get('/api/auth/context').json['data']['identity_notice_snapshot']
    assert appoint(new, old_id).status_code == 200 and transfer(new, payload(new, old_id)).status_code == 200
    response = auth_post(head, 'notices/ack', {'notice_snapshot':old_notice})
    assert response.status_code == 200 and response.json['data']['account']['role'] == 'head' and 'identity_notice' not in response.json['data']
    assert transfer(head, payload(head, target)).status_code == 200 and demote(new, old_id).status_code == 200
    response = auth_post(head, 'notices/ack', {'notice_snapshot':old_notice})
    assert response.status_code == 200 and response.json['data']['identity_notice'] == 'management_demoted'
    assert response.json['data']['identity_notice_snapshot'] != old_notice

"""3.3真实独立连接取锁两序、归属周期和等待目标周期。"""
import json
from concurrent.futures import ThreadPoolExecutor
from threading import Event
import pytest
from app.services import administration, servers, usage_registrations, membership_review, membership_revocation, member_profile, password_reset
from app.data.database import transaction
from test_head_transfer import transfer_ready, usage, setup, transfer, payload, assert_transfer_only
from test_administration import appoint, payload as appointment_payload
from test_administration_demotion import demote, payload as demotion_payload
from test_server_correction_concurrency import overlap
from test_server_disabling import snapshot, disable
from test_server_enabling import enable
from test_server_correction import patch
from test_servers import post as new_server
from test_membership_review import post as review
from test_membership_revocation import revoke
from test_member_profile import post as profile
from test_usage_registrations import post as create
from test_end_registrations import end
from test_update_registrations import update, AT
from test_auth import login


@pytest.mark.parametrize('same', [False, True])
@pytest.mark.parametrize('first', [0, 1])
def test_concurrent_transfers_one_commit(transfer_ready, app, monkeypatch, same, first):
    head, clients, accounts, _, _ = transfer_ready; a, b = [x['id'] for x in accounts[:2]]
    assert appoint(head, b).status_code == 200
    second = app.test_client(); assert login(second, 'Review_主管').status_code == 200
    pa, pb = payload(head, a), payload(head, a if same else b); before = snapshot(app)
    results, trace, connections = overlap(monkeypatch, [lambda: transfer(head, pa), lambda: transfer(second, pb)], [administration]*2, first)
    assert results[first].status_code == 200 and results[1-first].status_code == 403
    winner = (pa, pb)[first]['account_id']; assert_transfer_only(before, snapshot(app), winner)
    monkeypatch.setattr(administration, 'transaction', transaction)
    assert transfer(head, pa).status_code == 403
    print('HEAD_TRANSFER_OVERLAP', json.dumps(dict(same_target=same, first=first, trace=trace, connections=connections, third_checked=True, codes=[r.json['code'] for r in results])))


@pytest.mark.parametrize('kind', ['appoint','demote','demote_target'])
@pytest.mark.parametrize('first', [0,1])
def test_real_role_action_and_transfer_both_lock_orders(transfer_ready, app, monkeypatch, kind, first):
    head, clients, accounts, _, _ = transfer_ready; b, c = [x['id'] for x in accounts[:2]]
    if kind == 'demote': assert appoint(head, c).status_code == 200
    second = app.test_client(); assert login(second, 'Review_主管').status_code == 200
    target = b if kind == 'demote_target' else c
    rb = (appointment_payload if kind == 'appoint' else demotion_payload)(head, target); tb = payload(head, b)
    role = appoint if kind == 'appoint' else demote
    before = snapshot(app)
    result, trace, _ = overlap(monkeypatch, [lambda: role(head, target, rb), lambda: transfer(second, tb)], [administration]*2, first)
    assert result[0].status_code == (200 if first == 0 else 403)
    assert result[1].status_code == (409 if first == 0 and kind == 'demote_target' else 200)
    after = snapshot(app)
    assert after['registrations'] == before['registrations'] and after['verified_profiles'] == before['verified_profiles']
    assert after['administration_head'][0]['account_id'] == (before['administration_head'][0]['account_id'] if first == 0 and kind == 'demote_target' else b)
    if first == 1: assert after['accounts'] == before['accounts']
    print('HEAD_TRANSFER_ROLE_ORDER', json.dumps(dict(kind=kind, first=first, trace=trace, codes=[r.json['code'] for r in result], third_checked=True)))


@pytest.mark.parametrize('kind', ['review','revoke','profile','new','correct','disable','enable','create','update','end'])
@pytest.mark.parametrize('actor_new', [False,True])
@pytest.mark.parametrize('first', [0,1])
def test_both_parties_management_and_own_writes_remain_legal(transfer_ready, app, monkeypatch, kind, actor_new, first):
    head, clients, accounts, sid, original = transfer_ready; own = clients[0] if actor_new else head
    own_id = accounts[0]['id'] if actor_new else original['id']; target = accounts[0]['id']; other = accounts[1]['id']
    if kind in ['disable','update','end']: reg = create(own, sid).json['data']['registration']
    if kind == 'enable': assert disable(head, sid).status_code == 200
    action, module = {
        'review': (lambda: review(own, accounts[2]['id']), membership_review),
        'revoke': (lambda: revoke(own, other), membership_revocation),
        'profile': (lambda: profile(own, other, 'TransferCurrent33', '真实交接核对组'), member_profile),
        'new': (lambda: new_server(own, {'name':'真实交接普通管理'}), servers),
        'correct': (lambda: patch(own, sid), servers),
        'disable': (lambda: disable(own, sid), servers),
        'enable': (lambda: enable(own, sid), servers),
        'create': (lambda: create(own, sid), usage_registrations),
        'update': (lambda: update(own, reg['id'], dict(AT, expected_version=1)), usage_registrations),
        'end': (lambda: end(own, reg['id']), usage_registrations),
    }[kind]
    second = app.test_client(); assert login(second, 'Review_主管').status_code == 200
    body = payload(head, target)
    result, trace, _ = overlap(monkeypatch, [action, lambda: transfer(second, body)], [module, administration], first)
    assert result[0].status_code == (201 if kind in ['new','create'] else 200) and result[1].status_code == 200
    after = snapshot(app); assert after['administration_head'][0]['account_id'] == target and after['administration_head'][0]['version'] == 2
    if kind == 'review': assert next(a for a in after['accounts'] if a['id'] == accounts[2]['id'])['membership_status'] == 'active'
    elif kind == 'revoke': assert next(a for a in after['accounts'] if a['id'] == other)['membership_status'] == 'revoked'
    elif kind == 'profile': assert next(p for p in after['verified_profiles'] if p['account_id'] == other)['platform_account'] == 'TransferCurrent33'
    elif kind == 'new': assert any(s['name'] == '真实交接普通管理' for s in after['servers'])
    elif kind == 'correct': assert after['servers'][0]['name'] == '修正 A  B'
    elif kind == 'disable': assert not after['servers'][0]['enabled'] and all(r['end_kind'] == 'server_disabled' for r in after['registrations'])
    elif kind == 'enable': assert after['servers'][0]['enabled']
    else:
        saved = result[0].json['data']['registration']; row = next(r for r in after['registrations'] if r['id'] == saved['id'])
        assert row['account_id'] == own_id and row['server_id'] == sid
        if kind == 'update': assert row['version'] == 2 and row['estimate_kind'] == 'at'
        if kind == 'end': assert row['end_kind'] == 'self'
    print('HEAD_TRANSFER_ORDINARY_WRITE', json.dumps(dict(kind=kind, actor_new=actor_new, first=first, trace=trace, third_checked=True)))


@pytest.mark.parametrize('first',[0,1])
def test_actor_real_reset_and_transfer_both_lock_orders(transfer_ready, app, monkeypatch, first):
    from test_password_reset import grant, complete
    head, _, accounts, *_ = transfer_ready; target = accounts[0]['id']; body = payload(head, target)
    reset = app.test_client(); _, _, cap = grant(app, reset, 'head14@example.org')
    result, trace, _ = overlap(monkeypatch, [lambda: transfer(head, body), lambda: complete(reset, cap)], [administration,password_reset], first)
    assert result[1].status_code == 200 and result[0].status_code == (200 if first == 0 else 401)
    after = snapshot(app); assert after['administration_head'][0]['account_id'] == (target if first == 0 else 1)
    assert head.get('/api/auth/context').json['code'] == 'SESSION_RESET'
    print('HEAD_TRANSFER_RESET_ORDER', json.dumps(dict(first=first, trace=trace, third_checked=True)))


def test_returned_head_rejects_all_old_head_requests(transfer_ready, app):
    head, clients, accounts, _, original = transfer_ready; b, c = [x['id'] for x in accounts[:2]]
    old_appoint = appointment_payload(head, c); old_demote = demotion_payload(head, b); old_transfer = payload(head, b)
    assert transfer(head, old_transfer).status_code == 200
    assert appoint(head, c, old_appoint).status_code == 403 and demote(head, b, old_demote).status_code == 403
    assert transfer(head, old_transfer).status_code == 403
    assert transfer(clients[0], payload(clients[0], original['id'])).status_code == 200
    before = snapshot(app)
    for result in [appoint(head, c, old_appoint), demote(head, b, old_demote), transfer(head, old_transfer)]:
        assert result.status_code == 409 and result.json['code'] == 'HEAD_VERSION_CONFLICT'
    assert snapshot(app) == before and before['administration_head'][0]['version'] == 3


def test_waiting_request_rejects_real_target_qualification_cycle(transfer_ready, app, monkeypatch):
    from test_membership import post as apply
    head, clients, accounts, *_ = transfer_ready; target = accounts[0]['id']; body = payload(head, target)
    second = app.test_client(); assert login(second, 'Review_主管').status_code == 200
    entered, release = Event(), Event(); original = administration.get_db
    def queued():
        db = original(); entered.set(); assert release.wait(20); return db
    monkeypatch.setattr(administration, 'get_db', queued)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(transfer, head, body); assert entered.wait(5)
        monkeypatch.setattr(administration, 'get_db', original)
        try:
            assert demote(second, target).status_code == 200 and revoke(second, target).status_code == 200
            assert apply(clients[0], dict(platform_account='Platform14_0',research_group='交接重申组',expected_version=2)).status_code == 200
            assert review(second, target, version=3).status_code == 200 and appoint(second, target).status_code == 200
            before = snapshot(app)
        finally: release.set()
        result = future.result(20)
    assert result.status_code == 409 and snapshot(app) == before
    assert transfer(second, payload(second, target)).status_code == 200

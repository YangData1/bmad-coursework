"""2.4：实际创建/共享→原ID终结，逐字段数据库与授权核对。"""
import json
import sqlite3
import pytest
from app.data.database import opened, transaction
from app.data import usage_registrations as data
from app.services import usage_registrations as service
from test_auth import register, login
from test_membership_review import setup, post as review
from test_membership import post as apply
from test_membership_revocation import revoke
from test_password_reset import grant, complete
from test_usage_registrations import usage, post, rows, FUTURE


def end(client, rid, payload=None, *, csrf=True):
    headers = {'X-CSRFToken': client.get('/api/auth/csrf').json['data']['csrf_token']} if csrf else {}
    return client.post(f'/api/registrations/{rid}/end', json={} if payload is None else payload, headers=headers)


@pytest.mark.parametrize('kind', ['future', 'past', 'unknown'])
def test_real_end_shared_removal_repeat_new_id_and_old_request(usage, app, monkeypatch, kind):
    head, clients, accounts, sid, _ = usage
    owner, viewer = clients[:2]
    monkeypatch.setattr(service, 'now_ms', lambda: 1800000000000)
    r = post(owner, sid, FUTURE if kind != 'unknown' else None).json['data']['registration']
    other = post(viewer, sid).json['data']['registration']
    assert len(viewer.get(f'/api/servers/{sid}').json['data']['plans']) == 2
    before = rows(app)
    now = 4000000000000 if kind == 'past' else 1800000000001
    monkeypatch.setattr(service, 'now_ms', lambda: now)
    result = end(owner, r['id'])
    assert result.status_code == 200 and result.json['code'] == 'REGISTRATION_ENDED'
    ended = result.json['data']['registration']
    assert ended['ended_at'] == ended['updated_at'] == service.iso(now)
    assert ended['version'] == 2 and ended['end_kind'] == 'self' and ended['end_reason'] == '本人结束'
    assert ended['ended_by'] == accounts[0]['id']
    for key in ['id', 'account_id', 'server_id', 'estimate_kind', 'expected_end_at', 'change_note', 'created_at']:
        assert ended[key] == r[key]
    for actor in [owner, viewer]:
        plans = actor.get(f'/api/servers/{sid}').json['data']['plans']
        assert [p['id'] for p in plans] == [other['id']]
    frozen = rows(app)
    assert frozen[1] == before[1]
    assert end(owner, r['id']).json['code'] == 'ALREADY_ENDED'
    assert owner.get(f'/api/registrations/{r["id"]}').json['data']['registration'] == ended
    assert rows(app) == frozen
    n = post(owner, sid).json['data']['registration']
    assert n['id'] != r['id']
    after = rows(app)
    assert end(owner, r['id']).json['data']['registration'] == ended and rows(app) == after
    assert owner.get(f'/api/servers/{sid}').json['data']['registration'] == n
    assert end(viewer, other['id']).status_code == 200
    assert end(owner, n['id']).status_code == 200
    assert viewer.get(f'/api/servers/{sid}').json['data']['plans'] == []
    print('AC02/03/05/14真实创建→共享→结束→重复→新建→旧ID请求；', kind)


@pytest.mark.parametrize('identity', ['anonymous', 'none', 'pending', 'rejected', 'revoked', 'reapply_pending', 'reapply_rejected', 'reset'])
def test_nfr1_end_and_result_current_identity_zero_leak(usage, app, identity):
    head, clients, accounts, sid, _ = usage
    actor = clients[0]
    rid = post(actor, sid, FUTURE).json['data']['registration']['id']
    assert actor.get(f'/api/registrations/{rid}').status_code == 200
    expected = 403
    if identity == 'anonymous': actor = app.test_client(); expected = 401
    elif identity == 'none':
        actor = app.test_client(); register(app, actor, login_name='End_None', email='end-none@example.org')
        assert login(actor, 'End_None').status_code == 200
    elif identity in ['pending', 'rejected']:
        actor = clients[2]
        if identity == 'rejected': assert review(head, accounts[2]['id'], 'rejected', reason='虚构待核对').status_code == 200
    elif identity == 'reset':
        reset = app.test_client(); _, _, capability = grant(app, reset, accounts[0]['email'])
        assert complete(reset, capability).status_code == 200
        expected = 401
    else:
        assert revoke(head, accounts[0]['id']).status_code == 200
        if identity.startswith('reapply'):
            assert apply(actor, {'platform_account': 'Platform14_0', 'research_group': '虚构重申', 'expected_version': 2}).status_code == 200
            if identity == 'reapply_rejected': assert review(head, accounts[0]['id'], 'rejected', version=3, reason='虚构待补正').status_code == 200
    before = rows(app)
    checks = []
    for target in [rid, 999999]:
        for response in [actor.get(f'/api/registrations/{target}'), end(actor, target)]:
            assert response.status_code == expected and not response.json.get('data')
            assert response.headers['Cache-Control'] == 'no-store'
            assert all(marker not in response.text for marker in [accounts[0]['email'], '虚构申请组0', '2090-01-01T19:04:05.123Z'])
            checks.append(dict(status=response.status_code, code=response.json['code'], registration=0, group=0, email=0))
    assert rows(app) == before
    print('END_NFR1 ' + json.dumps(dict(identity=identity, positive_id=rid, requests=checks), ensure_ascii=False))


@pytest.mark.parametrize('role', ['member', 'admin', 'head'])
def test_even_managers_cannot_end_or_read_others(usage, app, role):
    head, clients, accounts, sid, _ = usage
    rid = post(clients[0], sid).json['data']['registration']['id']
    actor = head if role == 'head' else clients[1]
    if role == 'admin':
        with opened(app.config['DATABASE_PATH']) as db:
            db.execute("UPDATE accounts SET management_role='admin' WHERE id=?", (accounts[1]['id'],))
    before = rows(app)
    for response in [actor.get(f'/api/registrations/{rid}'), end(actor, rid)]:
        assert response.status_code == 403 and not response.json.get('data')
    assert rows(app) == before


@pytest.mark.parametrize('payload', [{'account_id': 1}, {'role': 'head'}, {'end_kind': 'server_disabled'},
    {'ended_by': 1}, {'ended_at': 1}, {'end_reason': '伪造'}, {'expected_version': 1}, [], {'expected_end_at': '2090'}])
def test_forged_fields_never_written(usage, app, payload):
    client, sid = usage[1][0], usage[3]
    rid = post(client, sid).json['data']['registration']['id']; before = rows(app)
    assert end(client, rid, payload).status_code in [403, 422] and rows(app) == before


def test_ids_csrf_get_no_write_and_old_version_tolerated(usage, app):
    owner, sid = usage[1][0], usage[3]
    rid = post(owner, sid).json['data']['registration']['id']; before = rows(app)
    for value in ['0', '-1', 'x', '1.2', '9223372036854775808']:
        assert end(owner, value).status_code == 422
        assert owner.get(f'/api/registrations/{value}').status_code == 422
    assert end(owner, 999999).status_code == 404
    assert owner.get('/api/registrations/999999').status_code == 404
    assert end(owner, rid, csrf=False).json['code'] == 'CSRF_INVALID'
    assert owner.post(f'/api/registrations/{rid}/end', json={}, headers={'X-CSRFToken': 'bad'}).status_code == 422
    assert owner.get(f'/api/registrations/{rid}?account_id=1').status_code == 422
    token = owner.get('/api/auth/csrf').json['data']['csrf_token']
    assert owner.post(f'/api/registrations/{rid}/end?role=head', json={}, headers={'X-CSRFToken': token}).status_code == 422
    assert rows(app) == before
    # 仅合法旧计划版本前置，不充当尚未交付的2.5真实更新。
    with opened(app.config['DATABASE_PATH']) as db:
        db.execute('UPDATE registrations SET version=7,change_note=? WHERE id=?', ('虚构较新计划', rid))
    newer = rows(app)[0]
    assert end(owner, rid).status_code == 200
    ended = rows(app)[0]
    assert ended['version'] == 8 and ended['change_note'] == newer['change_note']
    assert owner.get(f'/api/registrations/{rid}').headers['Cache-Control'] == 'no-store'
    frozen = rows(app)
    assert end(owner, rid).json['code'] == 'ALREADY_ENDED' and rows(app) == frozen


def test_server_disabled_repeat_keeps_legal_original_terminal_fixture(usage, app):
    owner, sid = usage[1][0], usage[3]
    rid = post(owner, sid).json['data']['registration']['id']
    with opened(app.config['DATABASE_PATH']) as db:
        db.execute("UPDATE registrations SET ended_at=updated_at+1,end_kind='server_disabled',end_reason='服务器停用',ended_by=?,version=version+1 WHERE id=?", (usage[4]['id'], rid))
    before = rows(app)
    assert end(owner, rid).json['code'] == 'ALREADY_ENDED' and rows(app) == before
    assert owner.get(f'/api/registrations/{rid}').json['data']['registration']['end_kind'] == 'server_disabled'


def test_write_fault_busy_and_constraint_roll_back_whole_original(usage, app, monkeypatch):
    owner, sid = usage[1][0], usage[3]
    rid = post(owner, sid, FUTURE).json['data']['registration']['id']; before = rows(app)
    original = data.end_self
    def broken(*args):
        original(*args)
        raise sqlite3.OperationalError('虚构提交前故障')
    monkeypatch.setattr(data, 'end_self', broken)
    assert end(owner, rid).json['code'] == 'DATABASE_UNAVAILABLE' and rows(app) == before
    def invalid(db, *_args):
        db.execute('UPDATE registrations SET ended_at=1 WHERE id=?', (rid,))
    monkeypatch.setattr(data, 'end_self', invalid)
    assert end(owner, rid).json['code'] == 'INTERNAL_ERROR' and rows(app) == before
    monkeypatch.setattr(data, 'end_self', original)
    app.config['DB_BUSY_TIMEOUT_MS'] = 10
    with opened(app.config['DATABASE_PATH']) as blocker, transaction(blocker):
        response = end(owner, rid)
        assert response.status_code == 503 and response.json['code'] == 'DATABASE_BUSY'
    assert rows(app) == before
    assert end(owner, rid).status_code == 200

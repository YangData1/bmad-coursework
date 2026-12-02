"""2.3真实登记/资料正向对照及逐入口拒绝，公共隔离和CSRF保持。"""
import json

import pytest

from app.data.database import opened, transaction
from app.services import usage_registrations as service
from test_auth import register, login
from test_membership_review import setup, post as review
from test_membership import post as apply
from test_membership_revocation import revoke
from test_password_reset import grant, complete
from test_servers import post as server_post
from test_usage_registrations import usage, post, rows, FUTURE


@pytest.fixture
def shared(usage):
    head, clients, accounts, sid, head_account = usage
    assert review(head, accounts[2]['id']).status_code == 200
    assert post(clients[0], sid, FUTURE).status_code == 201
    assert post(clients[1], sid).status_code == 201
    return usage


def detail(client, sid):
    response = client.get(f'/api/servers/{sid}')
    assert response.status_code == 200, response.json
    assert response.headers['Cache-Control'] == 'no-store'
    return response.json['data']


def assert_contact(client, sid, account_id, platform, group, email, disabled=False):
    item = next(p for p in detail(client, sid)['plans'] if p['account_id'] == account_id)
    contact = client.get('/api/platform-accounts/lookup', query_string={'platform_account': platform}).json['data']['contact']
    assert contact == {k: item[k] for k in ('platform_account', 'research_group', 'email', 'member_disabled')}
    assert contact == dict(platform_account=platform, research_group=group, email=email, member_disabled=disabled)
    return item


def test_real_multi_member_target_no_own_and_whitelist_read_only(shared, app, caplog):
    head, clients, accounts, sid, _ = shared
    other = server_post(head, {'name': '虚构另一台共享目标'}).json['data']['server']['id']
    assert post(clients[0], other).status_code == 201
    before = rows(app)
    with opened(app.config['DATABASE_PATH']) as db:
        before_dump = '\n'.join(db.iterdump())
    data = detail(clients[2], sid)
    assert data['registration'] is None and data['server']['id'] == sid
    assert len(data['plans']) == 2 and {p['server_id'] for p in data['plans']} == {sid}
    allowed = {'id', 'account_id', 'server_id', 'estimate_kind', 'expected_end_at', 'change_note', 'updated_at',
               'platform_account', 'research_group', 'email', 'member_disabled'}
    for n, item in enumerate(data['plans']):
        assert set(item) == allowed and item['account_id'] == accounts[n]['id']
        assert item['id'] == before[n]['id'] and item['updated_at'] == service.iso(before[n]['updated_at'])
        assert_contact(clients[2], sid, accounts[n]['id'], f'Platform14_{n}', f'虚构申请组{n}', accounts[n]['email'])
    assert detail(clients[0], sid)['registration']['id'] == data['plans'][0]['id']
    assert 'plans' not in clients[0].get(f'/api/servers/{sid}/registrations/mine').json['data']
    # admin仅合法角色前置；不冒充未来角色操作。
    for actor in [head, clients[0]]:
        if actor is clients[0]:
            with opened(app.config['DATABASE_PATH']) as db, transaction(db):
                db.execute("UPDATE accounts SET management_role='admin' WHERE id=?", (accounts[0]['id'],))
        assert len(detail(actor, sid)['plans']) == 2
        assert post(actor, sid, FUTURE | {'account_id': accounts[1]['id']}).status_code == 403
    assert rows(app) == before
    with opened(app.config['DATABASE_PATH']) as db:
        # 唯一变化仅来自上方明确角色前置，恢复后比全库，GET及冒用请求没有写入。
        db.execute("UPDATE accounts SET management_role='member' WHERE id=?", (accounts[0]['id'],))
        assert '\n'.join(db.iterdump()) == before_dump
    assert accounts[0]['email'] not in caplog.text
    print('AC01/02/11：真实两成员创建→无本人登记第三人读取S；T隔离、P08一致、白名单及全库只读。')


def test_time_boundaries_and_empty_terminal_filter(shared, app, monkeypatch):
    head, clients, _, sid, _ = shared
    before = rows(app)
    expected = before[0]['expected_end_at']
    for now in [expected - 1, expected, expected + 1, expected + 86400000]:
        monkeypatch.setattr(service, 'now_ms', lambda: now)
        result = detail(clients[2], sid)
        assert result['server_now'] == service.iso(now)
        assert result['plans'][0]['expected_end_at'] == service.iso(expected)
        assert result['plans'][1]['estimate_kind'] == 'unknown' and result['plans'][1]['expected_end_at'] is None
        assert rows(app) == before
    # 合法终态只用于只读筛选，真实结束和停用操作留未来故事。
    with opened(app.config['DATABASE_PATH']) as db, transaction(db):
        for index, kind in enumerate(['self', 'server_disabled']):
            db.execute('UPDATE registrations SET ended_at=?,end_kind=?,end_reason=?,ended_by=?,version=version+1 WHERE id=?',
                       (expected, kind, '服务器停用' if index else None, before[index]['account_id'], before[index]['id']))
        db.execute('UPDATE servers SET enabled=0 WHERE id=?', (sid,))
    terminal = rows(app)
    result = detail(clients[2], sid)
    assert result['server']['enabled'] is False and result['plans'] == []
    assert rows(app) == terminal
    empty = server_post(head, {'name': '虚构真实空共享目标'}).json['data']['server']['id']
    assert detail(clients[2], empty)['plans'] == []
    print('AC03/04：前/恰到/超过与unknown读不改库；合法终态/停用仅筛选前置，不计未来业务。')


def test_missing_profile_is_failure_not_partial_empty(shared, app):
    _, clients, accounts, sid, _ = shared
    with opened(app.config['DATABASE_PATH']) as db:
        db.execute('DELETE FROM verified_profiles WHERE account_id=?', (accounts[0]['id'],))
    response = clients[2].get(f'/api/servers/{sid}')
    assert response.status_code == 503 and response.json['code'] == 'SHARED_PROFILE_UNAVAILABLE'
    assert not response.json.get('data') and accounts[0]['email'] not in response.text


def test_existing_note_preserved_and_read_failure_recovery(shared, app, monkeypatch):
    from app.data import usage_registrations as data
    _, clients, _, sid, _ = shared
    # 已有说明仅作只读/渲染前置；不是2.5真实更新业务或版本规则的验收。
    with opened(app.config['DATABASE_PATH']) as db:
        db.execute('UPDATE registrations SET change_note=? WHERE id=?', ('虚构既有说明 <script>不执行</script>\n完整保留', rows(app)[0]['id']))
    before = rows(app)
    assert detail(clients[2], sid)['plans'][0]['change_note'] == before[0]['change_note']
    original = data.shared_open
    def fail(*args):
        raise RuntimeError('虚构读取故障')
    monkeypatch.setattr(data, 'shared_open', fail)
    response = clients[2].get(f'/api/servers/{sid}')
    assert response.status_code == 500 and not response.json.get('data')
    monkeypatch.setattr(data, 'shared_open', original)
    assert detail(clients[2], sid)['plans'][0]['change_note'] == before[0]['change_note']
    assert rows(app) == before


@pytest.mark.parametrize('identity', ['anonymous', 'none', 'pending', 'rejected', 'revoked', 'reapply_pending', 'reapply_rejected', 'reset'])
def test_nfr1_full_current_api_matrix_with_real_shared_positive(shared, app, identity):
    head, clients, accounts, sid, _ = shared
    positive = detail(clients[2], sid)
    assert len(positive['plans']) == 2
    markers = [accounts[0]['email'], accounts[1]['email'], '虚构申请组0', '虚构申请组1', 'Platform14_0', 'Platform14_1',
               positive['plans'][0]['expected_end_at']]
    expected = 403
    if identity == 'anonymous':
        actor = app.test_client(); expected = 401
    elif identity in ['none', 'pending', 'rejected']:
        actor = app.test_client()
        account = register(app, actor, login_name='Shared_受限', email='shared-restricted@example.org')
        assert login(actor, 'Shared_受限').status_code == 200
        if identity != 'none':
            assert apply(actor, dict(platform_account='Restricted23', research_group='虚构本人申请', expected_version=None)).status_code == 200
        if identity == 'rejected':
            assert review(head, account['id'], 'rejected', reason='仅本人可见原因23').status_code == 200
    else:
        actor = clients[0]
        if identity == 'reset':
            _, _, capability = grant(app, app.test_client(), accounts[0]['email'])
            assert complete(app.test_client(), capability).status_code == 200
            expected = 401
        else:
            assert revoke(head, accounts[0]['id']).status_code == 200
            if identity.startswith('reapply'):
                assert apply(actor, dict(platform_account='UnverifiedDraft23', research_group='未核对草稿23', expected_version=2)).status_code == 200
                if identity.endswith('rejected'):
                    assert review(head, accounts[0]['id'], 'rejected', 3, '未核对私有原因23').status_code == 200
    before = rows(app)
    observed = []
    paths = ['/api/servers', f'/api/servers/{sid}', f'/api/servers/{sid}/registrations/mine',
             '/api/platform-accounts/lookup?platform_account=Platform14_1', '/api/servers/999999',
             f'/api/servers/{sid}?role=head&active=true&account_id=1', '/api/platform-accounts/lookup?platform_account=Platform14_1&role=head']
    for path in paths:
        response = actor.get(path)
        assert response.status_code == expected and not response.json.get('data')
        leaks = sum(m in response.text for m in markers)
        assert leaks == 0 and response.headers['Cache-Control'] == 'no-store'
        observed.append(dict(method='GET', path=path, expected=expected, actual=response.status_code,
                             code=response.json['code'], shared_registrations=0, research_groups=0, emails=0))
    for target in [sid, 999999]:
        response = post(actor, target, FUTURE | {'role': 'head', 'active': True, 'account_id': accounts[1]['id']})
        assert response.status_code == expected and not response.json.get('data')
        assert all(m not in response.text for m in markers)
        observed.append(dict(method='POST', path=f'/api/servers/{target}/registrations', expected=expected,
                             actual=response.status_code, code=response.json['code'], shared_registrations=0, research_groups=0, emails=0))
    for page in ['/servers', f'/servers/{sid}', '/platform-accounts']:
        response = actor.get(page)
        assert all(m not in response.text for m in markers)
        observed.append(dict(method='GET', path=page, expected='无共享内容的SPA外壳或未构建404', actual=response.status_code,
                             shared_registrations=0, research_groups=0, emails=0))
    assert rows(app) == before
    # 本人已失权不影响另一合法成员读取；草稿不替代已核对资料。
    assert len(detail(clients[2], sid)['plans']) == 2
    print('NFR1_23 ' + json.dumps(dict(identity=identity, positive_ids=[p['id'] for p in positive['plans']], checks=observed), ensure_ascii=False))

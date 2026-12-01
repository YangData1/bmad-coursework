"""整合新增：两项功能与已接受邮箱/密码故事在同一原账号上的真实联动。"""
import pytest
from app import create_app
from app.data.database import opened
from test_auth import login
from test_membership_review import setup
from test_member_profile import profiles, post as profile_post, snapshot
from test_servers import post as server_post
from test_email_change import start as email_start, post as email_post, binding
from test_password_reset import grant, complete, NEW_PASSWORD

@pytest.mark.parametrize('kind', ['member', 'head'])
def test_profile_email_reset_servers_original_identity_and_all_old_sessions(profiles, app, kind):
    head, head_account, clients, accounts = profiles
    owner = clients[0] if kind == 'member' else head
    identity = accounts[0] if kind == 'member' else head_account
    target = identity['id']
    old_second = app.test_client()
    assert login(old_second, identity['login_name']).status_code == 200
    saved_server = server_post(head, {'name': '整合 原平台 A  B', 'description': '明确虚构联动说明'}).json['data']['server']
    before = snapshot(app)
    key = 'Integrated_Profile_' + kind
    result = profile_post(head, target, key, '明确虚构整合组')
    assert result.status_code == 200
    after_profile = snapshot(app)
    assert {k:v for k,v in before.items() if k != 'verified_profiles'} == {k:v for k,v in after_profile.items() if k != 'verified_profiles'}
    assert owner.get('/api/servers').json['data']['servers'] == [saved_server]
    viewer = clients[1]
    assert viewer.get('/api/platform-accounts/lookup', query_string={'platform_account':key}).json['data']['contact']['email'] == identity['email']
    email = 'integration-' + kind + '@example.org'
    flow, code = email_start(app, owner, email)
    assert email_post(owner, 'complete', binding(flow, code)).status_code == 200
    assert viewer.get('/api/platform-accounts/lookup', query_string={'platform_account':key}).json['data']['contact']['email'] == email
    assert snapshot(app)['verified_profiles'] == after_profile['verified_profiles']
    reset = app.test_client()
    _, _, capability = grant(app, reset, email)
    assert complete(reset, capability).status_code == 200
    for old in [owner, old_second]:
        for path in ['/api/me/account', '/api/servers', '/api/management/members/profiles']:
            response = old.get(path)
            assert response.status_code == 401 and not response.json.get('data')
        assert server_post(old, {'name':'不得写入'}).status_code == 401
    fresh = app.test_client()
    assert login(fresh, email, NEW_PASSWORD).json['data']['account']['account_id'] == target
    assert fresh.get('/api/servers').json['data']['servers'] == [saved_server]
    assert viewer.get('/api/servers').json['data']['servers'] == [saved_server]
    after = snapshot(app)
    assert after['servers'] == before['servers']
    assert after['verified_profiles'] == after_profile['verified_profiles']
    assert after['administration_head'] == before['administration_head']
    original = next(x for x in before['accounts'] if x['id'] == target)
    current = next(x for x in after['accounts'] if x['id'] == target)
    changed = {'email','email_key','email_version','password_hash','auth_version'}
    assert {k:v for k,v in current.items() if k not in changed} == {k:v for k,v in original.items() if k not in changed}
    assert current['auth_version'] == original['auth_version'] + 1
    assert current['email_version'] == original['email_version'] + 1
    assert len(after['accounts']) == len(before['accounts']) and after['registrations'] == before['registrations'] == []
    restarted = create_app({k:app.config[k] for k in ['APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY']})
    new = restarted.test_client()
    assert login(new, identity['login_name'], NEW_PASSWORD).json['data']['account']['account_id'] == target
    assert new.get('/api/servers').json['data']['servers'] == [saved_server]
    with opened(app.config['DATABASE_PATH']) as third:
        assert not third.execute('PRAGMA foreign_key_check').fetchall()
    print('整合交叉：真实资料修改→换邮箱→重置→全部旧登录拒绝→新登录/重启同ID清单/资格/角色/head保持；虚构MockSMTP。')


@pytest.mark.parametrize('same_name', [True, False])
def test_servers_two_overlapping_independent_connections_third_read(profiles, app, monkeypatch, same_name):
    from concurrent.futures import ThreadPoolExecutor
    from contextlib import contextmanager
    from threading import Barrier
    from app.services import servers as service
    head = profiles[0]
    second = app.test_client()
    assert login(second, 'Review_主管').status_code == 200
    barrier = Barrier(2)
    connections = []
    original = service.transaction
    @contextmanager
    def overlapping(db, **kwargs):
        connections.append(id(db))
        barrier.wait(timeout=10)
        with original(db, **kwargs):
            yield db
    monkeypatch.setattr(service, 'transaction', overlapping)
    names = ['整合同名 A  B'] * 2 if same_name else ['整合不同名 A  B', '整合不同名 a  B']
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(server_post, actor, {'name':name, 'description':'明确虚构竞争-'+str(i)}) for i,(actor,name) in enumerate(zip([head,second],names))]
        results = [j.result(timeout=15) for j in jobs]
    assert len(set(connections)) == 2
    assert sorted(r.status_code for r in results) == ([201,409] if same_name else [201,201])
    with opened(app.config['DATABASE_PATH']) as third:
        rows = [dict(r) for r in third.execute('SELECT * FROM servers ORDER BY id')]
        assert len(rows) == (1 if same_name else 2)
        for i,response in enumerate(results):
            if response.status_code != 201: continue
            item = response.json['data']['server']
            stored = next(x for x in rows if x['id'] == item['id'])
            assert stored['name'] == names[i] and stored['description'] == '明确虚构竞争-'+str(i)
            assert stored['enabled'] == stored['version'] == 1
            assert stored['updated_at'] == stored['created_at']
            assert service.iso(stored['updated_at']) == item['updated_at']
        assert not third.execute('PRAGMA foreign_key_check').fetchall()
    print('整合服务器独立连接/屏障重叠/第三连接：',same_name,[r.status_code for r in results],connections)

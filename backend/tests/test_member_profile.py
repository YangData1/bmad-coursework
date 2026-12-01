"""1.7：正常资料来自真实前序API/CLI，角色变更fixture明确标记为未来联动。"""
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from contextlib import contextmanager
import json
import sqlite3
from threading import Barrier, Event

import pytest

from app.data.database import opened, transaction
from app.services import member_profile as service, membership_review as review_service
from test_auth import login
from test_membership import post as apply
from test_membership_review import setup, post as review

PATH = '/api/management/members/profiles'


def post(client, target, platform='Updated17', group='明确虚构修正组', version=1, extra=None, query=''):
    token = client.get('/api/auth/csrf').json['data']['csrf_token']
    return client.post(f'{PATH}/{target}{query}', json=dict(platform_account=platform, research_group=group,
        expected_version=version) | (extra or {}), headers={'X-CSRFToken': token})


def snapshot(app):
    with opened(app.config['DATABASE_PATH']) as db:
        names = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        return {name: [dict(r) for r in db.execute('SELECT * FROM ' + name)] for name in names}


@pytest.fixture
def profiles(setup, app):
    head, actor, clients, accounts = setup
    for account in accounts:
        assert review(head, account['id']).status_code == 200
    return head, actor, clients, accounts


@pytest.mark.parametrize('which', ['platform', 'group', 'both'])
def test_real_original_profile_save_lookup_and_identity(profiles, app, which):
    head, actor, clients, accounts = profiles
    target = accounts[0]['id']
    before = snapshot(app)
    platform = 'Updated17' if which != 'group' else 'Platform14_0'
    group = '明确虚构修正组' if which != 'platform' else '虚构申请组0'
    assert clients[1].get('/api/platform-accounts/lookup', query_string={'platform_account': 'Platform14_0'}).json['data']['contact']
    saved = post(head, target, platform, group)
    assert saved.status_code == 200 and saved.json['code'] == 'PROFILE_UPDATED'
    p = saved.json['data']['verified_profile']
    assert p['platform_account'] == platform and p['research_group'] == group and p['version'] == 2
    assert p['verified_by'] == actor['id']
    after = snapshot(app)
    assert {k: v for k, v in before.items() if k != 'verified_profiles'} == {k: v for k, v in after.items() if k != 'verified_profiles'}
    assert len(after['verified_profiles']) == len(before['verified_profiles'])
    for old, new in zip(before['verified_profiles'], after['verified_profiles']):
        if old['account_id'] != target:
            assert old == new
        else:
            assert new['version'] == old['version'] + 1 and new['platform_key'] == platform
    found = clients[1].get('/api/platform-accounts/lookup', query_string={'platform_account': platform}).json['data']['contact']
    assert found == dict(platform_account=platform, research_group=group, email=accounts[0]['email'], member_disabled=False)
    if which != 'group':
        assert clients[1].get('/api/platform-accounts/lookup', query_string={'platform_account':'Platform14_0'}).json['data']['contact'] is None
    # 2.2已引入空登记表；本前序资料操作仍不得创建/改变服务器或登记。
    assert after['registrations'] == before['registrations'] == [] and after['servers'] == before['servers'] == []
    print('AC01/04/07/10：真实注册/申请/CLI/审核→资料更新→原P08查找，第三连接核对身份及其他全部表不变；无登记实体。')


def test_revoked_real_reapplication_drafts_not_shared_and_profile_change_does_not_approve(profiles, app):
    head, _, clients, accounts = profiles
    a = accounts[0]['id']
    token = head.get('/api/auth/csrf').json['data']['csrf_token']
    assert head.post(f'/api/management/members/{a}/revoke', json={}, headers={'X-CSRFToken':token}).status_code == 200
    assert apply(clients[0], dict(platform_account='UnverifiedDraft17', research_group='待核对草稿17', expected_version=2)).status_code == 200
    assert clients[1].get('/api/platform-accounts/lookup', query_string={'platform_account':'UnverifiedDraft17'}).json['data']['contact'] is None
    assert post(head, a).status_code == 200
    current = snapshot(app)
    account = next(r for r in current['accounts'] if r['id'] == a)
    application = next(r for r in current['membership_applications'] if r['account_id'] == a)
    assert account['membership_status'] == 'revoked' and application['status'] == 'pending' and application['version'] == 3
    assert clients[0].get('/api/platform-accounts/lookup', query_string={'platform_account':'Updated17'}).status_code == 403
    contact = clients[1].get('/api/platform-accounts/lookup', query_string={'platform_account':'Updated17'}).json['data']['contact']
    assert contact['member_disabled'] is True and contact['email'] == accounts[0]['email']
    assert review(head, a, 'rejected', 3, '本轮明确虚构未通过原因').status_code == 200
    before = snapshot(app)
    assert post(head, a, 'UpdatedAgain17', version=2).status_code == 200
    after = snapshot(app)
    assert after['membership_applications'] == before['membership_applications'] and after['accounts'] == before['accounts']
    assert clients[1].get('/api/platform-accounts/lookup', query_string={'platform_account':'UnverifiedDraft17'}).json['data']['contact'] is None
    print('AC02/07：真实1.6撤销→原账号申请→1.7维护不恢复资格/不批准pending；拒绝草稿也不共享。')


@pytest.mark.parametrize('field,value', [('platform_account',' \u3000\t'),('research_group',''),('research_group',None),
    ('platform_account',17),('expected_version',True),('expected_version',None),('expected_version',0)])
def test_invalid_fields_no_write(profiles, app, field, value):
    head, _, _, accounts = profiles
    before = snapshot(app)
    result = post(head, accounts[0]['id'], extra={field:value})
    assert result.status_code == 422 and field in result.json['field_errors']
    assert snapshot(app) == before


@pytest.mark.parametrize('extra', [{'role':'head'}, {'account_id':1}, {'email':'wrong@example.org'}, {'password':'not-a-real-secret'},
    {'auth_version':99}, {'membership_status':'active'}, {'management_role':'admin'}, {'verified_by':1}, {'version':3}])
def test_non_operation_fields_rejected(profiles, app, extra):
    head, _, _, accounts = profiles
    before = snapshot(app)
    assert post(head, accounts[0]['id'], extra=extra).status_code == 422
    assert snapshot(app) == before


def test_input_exact_key_self_preserve_unique_and_long_special_text(profiles, app):
    head, _, clients, accounts = profiles
    a = accounts[0]['id']
    before = snapshot(app)
    assert post(head, a, 'Platform14_1').json['code'] == 'PLATFORM_ACCOUNT_LINKED'
    assert snapshot(app) == before
    assert post(head, a, '  Platform14_0\u3000', '  原账号只改课题组  ').status_code == 200
    special = "Long17 ' OR 1=1; <script>window.injection17=1</script> " + '长平台' * 150
    group = '<img src=x onerror=alert(1)> ' + '长课题组' * 150
    assert post(head, a, ' ' + special + ' ', group, 2).status_code == 200
    assert clients[1].get('/api/platform-accounts/lookup', query_string={'platform_account':special}).json['data']['contact']['research_group'] == group
    assert clients[1].get('/api/platform-accounts/lookup', query_string={'platform_account':special.lower()}).json['data']['contact'] is None
    assert len(snapshot(app)['accounts']) == len(before['accounts'])


def test_authorization_privacy_csrf_and_read_only(profiles, app):
    head, _, clients, accounts = profiles
    target = accounts[0]['id']
    before = snapshot(app)
    for url in [PATH, f'{PATH}/{target}']:
        r = head.get(url)
        assert r.status_code == 200 and r.headers['Cache-Control'] == 'no-store'
        assert 'password_hash' not in r.text and 'reason' not in r.text and 'proposed_' not in r.text
    assert snapshot(app) == before
    anonymous = app.test_client()
    # pending/rejected保持真实申请，另建未审核身份。
    from test_auth import register
    pending = app.test_client()
    register(app, pending, login_name='Pending17', email='pending17@example.org')
    login(pending, 'Pending17')
    assert apply(pending, dict(platform_account='PendingPlatform17',research_group='PendingGroup17',expected_version=None)).status_code == 200
    for client, expected in [(anonymous,401), (pending,403), *[(c,403) for c in clients]]:
        for url in [PATH, f'{PATH}/{target}', f'{PATH}/99999']:
            r = client.get(url)
            assert r.status_code == expected and not r.json.get('data') and r.headers['Cache-Control'] == 'no-store'
            assert not any(marker in r.text for marker in ['Platform14_', 'apply14-', '虚构申请组'])
        r = post(client, target, extra={'role':'head','account_id':1})
        assert r.status_code == expected and not r.json.get('data')
    current = snapshot(app)
    for headers in [{}, {'X-CSRFToken':'wrong'}]:
        assert head.post(f'{PATH}/{target}',json={},headers=headers).json['code'] == 'CSRF_INVALID'
    assert post(head, target, query='?role=head').status_code == 422
    assert head.get(f'{PATH}/{target}?role=head').status_code == 422
    assert head.get(PATH+'?role=head').status_code == 422
    assert head.get(f'{PATH}/99999').status_code == post(head,99999).status_code == 404
    assert post(head, target, version=999).json['code'] == 'PROFILE_VERSION_CONFLICT'
    assert snapshot(app) == current
    with head.session_transaction() as cookie: cookie['auth_version'] += 1
    assert head.get(PATH).json['code'] == post(head,target).json['code'] == 'SESSION_RESET'
    assert snapshot(app) == current


@pytest.mark.parametrize('same', [True, False])
def test_independent_overlapping_updates_third_connection_complete_winner(profiles, app, monkeypatch, same):
    head, actor, _, accounts = profiles
    second = app.test_client(); assert login(second, 'Review_主管').status_code == 200
    before = snapshot(app)
    barrier = Barrier(2); connections = []; original = service.transaction
    @contextmanager
    def overlap(db, **kwargs):
        connections.append(id(db)); barrier.wait(timeout=10)
        with original(db, **kwargs): yield db
    monkeypatch.setattr(service, 'transaction', overlap)
    targets = [accounts[0]['id'], accounts[0 if same else 1]['id']]
    platforms = ['WinnerA17','WinnerB17'] if same else ['Contested17','Contested17']
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(post,c,target,p,f'ConcurrentGroup17-{i}') for i,(c,target,p) in enumerate(zip([head,second],targets,platforms))]
        results = [job.result(timeout=15) for job in jobs]
    assert sorted(r.status_code for r in results) == [200,409] and len(set(connections)) == 2
    winner = next(r.json['data'] for r in results if r.status_code == 200)
    index = next(i for i,r in enumerate(results) if r.status_code == 200)
    with opened(app.config['DATABASE_PATH']) as third:
        row = dict(third.execute('SELECT * FROM verified_profiles WHERE account_id=?',(winner['account_id'],)).fetchone())
        assert row['platform_key'] == row['platform_account'] == platforms[index]
        assert row['research_group'] == f'ConcurrentGroup17-{index}' and row['version'] == 2 and row['verified_by'] == actor['id']
        assert winner['verified_profile']['verified_at'] == service.iso(row['verified_at'])
        assert third.execute('SELECT count(*) FROM verified_profiles WHERE platform_key=?',(platforms[index],)).fetchone()[0] == 1
        if not same:
            loser = targets[1-index]
            assert dict(third.execute('SELECT * FROM verified_profiles WHERE account_id=?',(loser,)).fetchone()) == next(p for p in before['verified_profiles'] if p['account_id']==loser)
        assert not third.execute('PRAGMA foreign_key_check').fetchall()
    print(json.dumps(dict(case='同目标同版本' if same else '不同目标同平台键',statuses=[r.status_code for r in results],connections=connections,third_checked=True)))


@pytest.mark.parametrize('fault', ['exception', 'constraint'])
def test_mid_write_fault_rolls_back_all_metadata_and_retest(profiles, app, monkeypatch, fault):
    head, _, _, accounts = profiles
    before = snapshot(app); original = service.data.update
    def fail(*args):
        original(*args)
        raise (sqlite3.IntegrityError('fictional constraint') if fault == 'constraint' else RuntimeError('fictional fault'))
    monkeypatch.setattr(service.data, 'update', fail)
    assert post(head,accounts[0]['id']).status_code == (409 if fault=='constraint' else 500)
    assert snapshot(app) == before
    monkeypatch.setattr(service.data, 'update', original)
    assert post(head,accounts[0]['id']).status_code == 200


def test_database_busy_definite_no_write(profiles, app):
    head, _, _, accounts = profiles
    before = snapshot(app)
    app.config['DB_BUSY_TIMEOUT_MS'] = 20
    with opened(app.config['DATABASE_PATH']) as blocker, transaction(blocker):
        result = post(head, accounts[0]['id'])
        assert result.status_code == 503 and result.json['code'] == 'DATABASE_BUSY'
    assert snapshot(app) == before


@pytest.mark.parametrize('target_kind', ['head','admin'])
def test_ordinary_admin_can_update_management_profiles_without_role_changes(profiles,app,target_kind):
    head,actor,clients,accounts=profiles
    admin_id=accounts[2]['id']
    with opened(app.config['DATABASE_PATH']) as db,transaction(db):
        db.execute("UPDATE accounts SET management_role='admin' WHERE id=?",(admin_id,))  # 非3.1真实任命
    target=actor['id'] if target_kind=='head' else admin_id
    before=snapshot(app)
    result=post(clients[2],target,'ManagementTarget17_'+target_kind)
    assert result.status_code==200
    after=snapshot(app)
    assert after['accounts']==before['accounts'] and after['administration_head']==before['administration_head']
    assert result.json['data']['role']==target_kind


@pytest.mark.parametrize('change,expected', [('demotion','FORBIDDEN'),('revocation','FORBIDDEN'),('auth_version','SESSION_RESET'),
    ('profile_version','PROFILE_VERSION_CONFLICT'),('platform_occupied','PLATFORM_ACCOUNT_LINKED')])
def test_waiting_write_rechecks_current_identity_profile_and_unique(profiles, app, monkeypatch, change, expected):
    head, _, clients, accounts = profiles
    admin, target = clients[2], accounts[0]['id']; admin_id=accounts[2]['id']
    with opened(app.config['DATABASE_PATH']) as db, transaction(db):
        db.execute("UPDATE accounts SET management_role='admin' WHERE id=?",(admin_id,))  # 明确未来角色fixture
    entered=Event(); original=service.get_db
    def traced():
        db=original(); db.set_trace_callback(lambda sql: entered.set() if sql=='BEGIN IMMEDIATE' else None); return db
    monkeypatch.setattr(service,'get_db',traced)
    with ThreadPoolExecutor(max_workers=1) as pool:
        with opened(app.config['DATABASE_PATH']) as blocker, transaction(blocker):
            job=pool.submit(post,admin,target)
            assert entered.wait(10)
            with pytest.raises(TimeoutError): job.result(timeout=.05)
            if change=='demotion': blocker.execute("UPDATE accounts SET management_role='member',demotion_seq=demotion_seq+1 WHERE id=?",(admin_id,))
            elif change=='revocation': blocker.execute("UPDATE accounts SET management_role='member',membership_status='revoked',revocation_seq=revocation_seq+1 WHERE id=?",(admin_id,))
            elif change=='auth_version': blocker.execute('UPDATE accounts SET auth_version=auth_version+1 WHERE id=?',(admin_id,))
            elif change=='profile_version': blocker.execute("UPDATE verified_profiles SET research_group='已先保存组17',version=version+1 WHERE account_id=?",(target,))
            else: blocker.execute("UPDATE verified_profiles SET platform_account='Updated17',platform_key='Updated17',version=version+1 WHERE account_id=?",(admin_id,))
        assert job.result(timeout=10).json['code']==expected
    with opened(app.config['DATABASE_PATH']) as third:
        profile=dict(third.execute('SELECT * FROM verified_profiles WHERE account_id=?',(target,)).fetchone())
        assert profile['platform_account']=='Platform14_0' and profile['version']==(2 if change=='profile_version' else 1)


@pytest.mark.parametrize('profile_first', [True,False])
def test_real_reapproval_and_profile_use_same_version_source(profiles,app,monkeypatch,profile_first):
    head, _, clients, accounts=profiles
    target=accounts[0]['id']; token=head.get('/api/auth/csrf').json['data']['csrf_token']
    assert head.post(f'/api/management/members/{target}/revoke',json={},headers={'X-CSRFToken':token}).status_code==200
    assert apply(clients[0],dict(platform_account='Reapproved17',research_group='真实重审组17',expected_version=2)).status_code==200
    second=app.test_client(); login(second,'Review_主管')
    barrier=Barrier(2); release=Event(); connections=[]
    def ordered(first):
        @contextmanager
        def operation(db,**kwargs):
            connections.append(id(db));barrier.wait(timeout=10)
            if not first: assert release.wait(10)
            try:
                with transaction(db,**kwargs): yield db
            finally:
                if first: release.set()
        return operation
    monkeypatch.setattr(service,'transaction',ordered(profile_first))
    monkeypatch.setattr(review_service,'transaction',ordered(not profile_first))
    with ThreadPoolExecutor(max_workers=2) as pool:
        update=pool.submit(post,head,target)
        approve=pool.submit(review,second,target,'approved',3)
        u,r=update.result(timeout=15),approve.result(timeout=15)
    assert r.status_code==200 and u.status_code==(200 if profile_first else 409)
    with opened(app.config['DATABASE_PATH']) as third:
        row=dict(third.execute('SELECT * FROM verified_profiles WHERE account_id=?',(target,)).fetchone())
        assert row['platform_key']=='Reapproved17' and row['research_group']=='真实重审组17'
        assert row['version']==(3 if profile_first else 2)
        assert third.execute('SELECT membership_status FROM accounts WHERE id=?',(target,)).fetchone()[0]=='active'
    assert len(set(connections))==2

"""1.6真实撤销业务、前序闭环、当前授权、竞争与原子性。"""

from concurrent.futures import ThreadPoolExecutor, TimeoutError
from contextlib import contextmanager
from threading import Barrier, Event
import json

import pytest

from app.data.database import opened, transaction
from app.services import membership_revocation as service
from test_auth import auth_post, login
from test_bootstrap_head import TABLES
from test_membership import post as apply
from test_membership_review import setup, post as review

PATH = '/api/management/members'
LOOKUP = '/api/platform-accounts/lookup?platform_account=Platform14_1'


def snapshot(path):
    with opened(path) as db:
        return {table: [dict(row) for row in db.execute('SELECT * FROM '+table)] for table in TABLES}


def revoke(client, target, body=None, query=''):
    token = client.get('/api/auth/csrf').json['data']['csrf_token']
    return client.post(f'{PATH}/{target}/revoke'+query, json={} if body is None else body,
                       headers={'X-CSRFToken': token})


@pytest.fixture
def members(setup):
    head, actor, clients, accounts = setup
    for account in accounts[:2]:
        assert review(head, account['id']).status_code == 200
    return head, actor, clients, accounts


def assert_no_shared(response, accounts):
    assert response.status_code in {401, 403}
    assert not response.json.get('data')
    assert response.headers['Cache-Control'] == 'no-store'
    text = json.dumps(response.json, ensure_ascii=False)
    assert accounts[1]['email'] not in text and '虚构申请组1' not in text


def test_real_revocation_retains_original_identity_profile_application_and_contact(members, app):
    head, actor, clients, accounts = members
    target = accounts[0]['id']
    before = snapshot(app.config['DATABASE_PATH'])
    assert clients[0].get(LOOKUP).status_code == 200
    listed = head.get(PATH)
    assert listed.status_code == 200 and len(listed.json['data']['members']) == 3
    assert head.get(f'{PATH}/{target}').json['data']['role'] == 'member'
    response = revoke(head, target)
    assert response.json['code'] == 'MEMBERSHIP_REVOKED'
    assert response.json['data']['membership_status'] == 'revoked'
    after = snapshot(app.config['DATABASE_PATH'])
    for table in before.keys() - {'accounts'}: assert after[table] == before[table]
    for old, new in zip(before['accounts'], after['accounts']):
        assert {k:v for k,v in old.items() if k not in {'membership_status','revocation_seq'}} == {k:v for k,v in new.items() if k not in {'membership_status','revocation_seq'}}
        if old['id'] == target:
            assert new['membership_status'] == 'revoked' and new['revocation_seq'] == old['revocation_seq']+1
        else: assert old == new
    for params in ['', '&role=head&active=true&account_id=1']:
        assert_no_shared(clients[0].get(LOOKUP+params), accounts)
    assert_no_shared(clients[0].get(LOOKUP, json={'role':'head','membership_status':'active'}), accounts)
    for url in ['/api/me/account', '/api/me/membership-application', '/api/auth/context']:
        own = clients[0].get(url)
        assert own.status_code == 200 and own.json['data']['account']['account_id'] == target
        assert own.json['data']['account']['membership_status'] == 'revoked'
    contact = clients[1].get('/api/platform-accounts/lookup?platform_account=Platform14_0').json['data']['contact']
    assert contact == dict(platform_account='Platform14_0', research_group='虚构申请组0', email=accounts[0]['email'], member_disabled=True)
    assert revoke(head, target).json['code'] == 'ALREADY_REVOKED'
    assert snapshot(app.config['DATABASE_PATH']) == after
    with opened(app.config['DATABASE_PATH']) as third:
        assert not third.execute("SELECT name FROM sqlite_master WHERE name='registrations'").fetchall()
        assert third.execute('SELECT count(*) FROM servers').fetchone()[0] == 0
        assert third.execute('PRAGMA foreign_key_check').fetchall() == []
    print('AC02/04/07：正式撤销→旧Cookie新共享请求403/零共享，原ID/邮箱/hash/登录版本/profile/申请/head不变；有效对照可联系目标，重复无写入。')


def test_real_reapply_reject_correct_approve_original_account_and_notice_ack(members, app):
    head, _, clients, accounts = members
    own, target = clients[0], accounts[0]['id']
    assert revoke(head, target).status_code == 200
    before = snapshot(app.config['DATABASE_PATH'])
    assert own.get('/api/auth/context').json['data']['identity_notice'] == 'membership_revoked'
    assert auth_post(own, 'notices/ack').status_code == 200
    assert 'identity_notice' not in own.get('/api/auth/context').json['data']
    assert_no_shared(own.get(LOOKUP), accounts)
    assert snapshot(app.config['DATABASE_PATH']) == before
    # 登录只改变Cookie提醒基线，不改资格。
    assert login(own, accounts[0]['login_name']).status_code == 200
    assert 'identity_notice' not in own.get('/api/auth/context').json['data']
    for version, group in [(2,'重申草稿'),(4,'真实补正组')]:
        assert apply(own, dict(platform_account='Platform14_0', research_group=group, expected_version=version)).status_code == 200
        assert_no_shared(own.get(LOOKUP), accounts)
        if version == 2:
            assert review(head, target, 'rejected', version=3, reason='本轮真实拒绝').status_code == 200
            assert own.get('/api/me/membership-application').json['data']['application']['reason'] == '本轮真实拒绝'
            assert_no_shared(own.get(LOOKUP), accounts)
            assert snapshot(app.config['DATABASE_PATH'])['verified_profiles'] == before['verified_profiles']
    assert review(head, target, version=5).status_code == 200
    context = own.get('/api/auth/context').json['data']
    assert context['account']['account_id'] == target and context['account']['role'] == 'member'
    assert context['permissions']['shared'] and not context['permissions']['management']
    assert own.get(LOOKUP).status_code == 200
    with opened(app.config['DATABASE_PATH']) as third:
        saved = dict(third.execute('SELECT * FROM accounts WHERE id=?',(target,)).fetchone())
        old = next(row for row in before['accounts'] if row['id']==target)
        assert all(saved[k]==v for k,v in old.items() if k!='membership_status')
        assert third.execute('SELECT count(*) FROM accounts').fetchone()[0] == 4
        assert third.execute('SELECT research_group FROM verified_profiles WHERE account_id=?',(target,)).fetchone()[0] == '真实补正组'
    print('AC09/10/11，接续1.3-05/1.4-04/1.5-04—06：正式撤销→重登→pending→真实拒绝→补正→真实获批；获批前零共享、原ID仅恢复member；ack不授资格。')


@pytest.mark.parametrize('body',[{'role':'head'},{'account_id':1},{'reason':'不应接受'},{'membership_status':'revoked'},[],True,'',1])
def test_payload_rejected_no_write(members, app, body):
    before=snapshot(app.config['DATABASE_PATH'])
    assert revoke(members[0],members[3][0]['id'],body).status_code==422
    assert snapshot(app.config['DATABASE_PATH'])==before


def test_privacy_csrf_target_and_current_management_boundaries(members, app):
    head, actor, clients, accounts=members
    target=accounts[0]['id']; before=snapshot(app.config['DATABASE_PATH'])
    for client,status in [(app.test_client(),401),*[(c,403) for c in clients]]:
        for url in [PATH,f'{PATH}/{target}',f'{PATH}/99999']:
            r=client.get(url); assert r.status_code==status and not r.json.get('data')
            assert all(s not in r.text for s in [accounts[0]['email'],'Platform14_0'])
        assert revoke(client,target).status_code==status
    for headers in [{},{'X-CSRFToken':'invalid'}]:
        assert head.post(f'{PATH}/{target}/revoke',json={},headers=headers).json['code']=='CSRF_INVALID'
    assert revoke(head,actor['id']).json['code']=='MANAGEMENT_TARGET_PROTECTED'
    assert revoke(head,accounts[2]['id']).json['code']=='MEMBERSHIP_STATE_CONFLICT'
    assert revoke(head,99999).json['code']=='MEMBER_NOT_FOUND'
    assert revoke(head,target,query='?role=head').status_code==422
    assert snapshot(app.config['DATABASE_PATH'])==before
    with opened(app.config['DATABASE_PATH']) as db,transaction(db):
        # 合法普通admin前置，不冒充尚未交付3.1的真实任命。
        db.execute("UPDATE accounts SET management_role='admin' WHERE id=?",(accounts[1]['id'],))
    before=snapshot(app.config['DATABASE_PATH'])
    assert revoke(head,accounts[1]['id']).json['code']=='MANAGEMENT_TARGET_PROTECTED'
    assert revoke(clients[1],actor['id']).json['code']=='MANAGEMENT_TARGET_PROTECTED'
    assert snapshot(app.config['DATABASE_PATH'])==before
    assert revoke(clients[1],target).status_code==200
    with clients[1].session_transaction() as cookie: cookie['auth_version']+=1
    assert revoke(clients[1],target).json['code']=='SESSION_RESET'


def test_fault_busy_read_only_and_retest(members, app, monkeypatch):
    head,_,_,accounts=members; target=accounts[0]['id'];before=snapshot(app.config['DATABASE_PATH'])
    original=service.data.revoke
    def fail(db,target):
        original(db,target)
        raise RuntimeError('虚构中段故障，不输出敏感内容')
    monkeypatch.setattr(service.data,'revoke',fail)
    assert revoke(head,target).status_code==500
    assert snapshot(app.config['DATABASE_PATH'])==before
    monkeypatch.setattr(service.data,'revoke',original)
    app.config['DB_BUSY_TIMEOUT_MS']=1
    with opened(app.config['DATABASE_PATH']) as blocker,transaction(blocker):
        response=revoke(head,target)
        assert response.status_code==503 and response.json['code']=='DATABASE_BUSY'
    assert snapshot(app.config['DATABASE_PATH'])==before
    assert head.get(PATH).status_code==head.get(f'{PATH}/{target}').status_code==200
    assert snapshot(app.config['DATABASE_PATH'])==before
    assert revoke(head,target).status_code==200
    print('AC08：原子UPDATE资格+seq之后注入异常，完整回滚；真实锁忙503无写入，GET只读及解除后重测通过。')


def test_independent_overlapping_revocations_only_one_transition(members,app,monkeypatch):
    head,_,_,accounts=members; second=app.test_client();login(second,'Review_主管')
    target=accounts[0]['id'];barrier=Barrier(2);connections=[];original=transaction
    @contextmanager
    def overlap(db,**kwargs):
        connections.append(id(db));barrier.wait(timeout=10)
        with original(db,**kwargs): yield db
    monkeypatch.setattr(service,'transaction',overlap)
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures=[pool.submit(revoke,c,target) for c in [head,second]]
        results=[f.result(timeout=15) for f in futures]
    assert sorted(r.json['code'] for r in results)==['ALREADY_REVOKED','MEMBERSHIP_REVOKED']
    assert len(set(connections))==2
    with opened(app.config['DATABASE_PATH']) as third:
        assert tuple(third.execute('SELECT membership_status,revocation_seq,auth_version FROM accounts WHERE id=?',(target,)).fetchone())==('revoked',1,1)
    print(json.dumps(dict(case='真实独立并发撤销',connections=connections,codes=[r.json['code'] for r in results],third_connection_checked=True),ensure_ascii=False))


@pytest.mark.parametrize('change,expected',[('target_admin','MANAGEMENT_TARGET_PROTECTED'),('actor_demoted','FORBIDDEN'),('actor_revoked','FORBIDDEN'),('actor_reset','SESSION_RESET')])
def test_waiting_revocation_rechecks_latest_actor_and_target(members,app,monkeypatch,change,expected):
    head,_,clients,accounts=members;target=accounts[0]['id'];admin_id=accounts[1]['id']
    with opened(app.config['DATABASE_PATH']) as db,transaction(db):
        db.execute("UPDATE accounts SET management_role='admin' WHERE id=?",(admin_id,))
    entered=Event();original=service.get_db
    def tracked():
        db=original();db.set_trace_callback(lambda sql:entered.set() if sql=='BEGIN IMMEDIATE' else None);return db
    monkeypatch.setattr(service,'get_db',tracked)
    with ThreadPoolExecutor(max_workers=1) as pool:
        with opened(app.config['DATABASE_PATH']) as blocker,transaction(blocker):
            future=pool.submit(revoke,clients[1],target)
            assert entered.wait(10)
            with pytest.raises(TimeoutError): future.result(timeout=.05)
            if change=='target_admin': blocker.execute("UPDATE accounts SET management_role='admin' WHERE id=?",(target,))
            elif change=='actor_demoted': blocker.execute("UPDATE accounts SET management_role='member',demotion_seq=demotion_seq+1 WHERE id=?",(admin_id,))
            elif change=='actor_revoked': blocker.execute("UPDATE accounts SET management_role='member',membership_status='revoked',revocation_seq=revocation_seq+1 WHERE id=?",(admin_id,))
            else: blocker.execute('UPDATE accounts SET auth_version=auth_version+1 WHERE id=?',(admin_id,))
        assert future.result(timeout=10).json['code']==expected
    with opened(app.config['DATABASE_PATH']) as third:
        assert tuple(third.execute('SELECT membership_status,revocation_seq FROM accounts WHERE id=?',(target,)).fetchone())==('active',0)
    print(f'AC06：独立请求已真实等待BEGIN IMMEDIATE，受控{change}提交后按当前数据拒绝{expected}；第三连接核对。角色变化非史诗3验收。')

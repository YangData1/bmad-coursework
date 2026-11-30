"""1.4正常前置走原注册/登录/申请和真实CLI；撤销/普通admin/失权另标受控fixture。"""

from concurrent.futures import ThreadPoolExecutor, TimeoutError
from contextlib import contextmanager
from threading import Barrier, Event
import json

import pytest

from app.data.database import opened, transaction
from app.services import membership_review as service, membership as own_service
from test_auth import register, login, auth_post
from test_bootstrap_head import snapshot, TABLES
from test_membership import post as apply

PATH = '/api/management/members/applications'


def post(client, account_id, decision='approved', version=1, reason='', extra=None):
    token = client.get('/api/auth/csrf').json['data']['csrf_token']
    return client.post(f'{PATH}/{account_id}/review', json=dict(decision=decision, expected_version=version, reason=reason) | (extra or {}), headers={'X-CSRFToken': token})


@pytest.fixture
def setup(app):
    head = app.test_client()
    original = register(app, head, login_name='Review_主管', email='head14@example.org')
    login(head, 'Review_主管')
    assert apply(head, dict(platform_account='Head14', research_group='虚构管理组', expected_version=None)).status_code == 200
    app.config['APP_MODE'] = 'bootstrap'
    result = app.test_cli_runner().invoke(args=['bootstrap-head', '--login', 'Review_主管', '--application-version', '1',
        '--platform-account', 'Head14', '--research-group', '虚构管理组', '--verification-source', '1.4虚构隔离演示，按本人测试申请核对', '--confirm'])
    assert result.exit_code == 0, result.output
    app.config['APP_MODE'] = 'development'
    clients, accounts = [], []
    for i in range(3):
        c = app.test_client(); name = f'Review_申请{i}'
        accounts.append(register(app, c, login_name=name, email=f'apply14-{i}@example.org'))
        assert login(c, name).status_code == 200
        assert apply(c, dict(platform_account=f'Platform14_{i}', research_group=f'虚构申请组{i}', expected_version=None)).status_code == 200
        clients.append(c)
    return head, original, clients, accounts


def test_real_approval_rejection_correction_reapproval_original_sessions(setup, app):
    head, actor, clients, accounts = setup
    a, b = [r['id'] for r in accounts[:2]]
    before = snapshot(app.config['DATABASE_PATH'])
    listing = head.get(PATH)
    assert listing.status_code == 200 and len(listing.json['data']['applications']) == 3
    detail = head.get(f'{PATH}/{a}').json['data']
    assert detail['verified_profile'] is None and detail['application']['version'] == 1
    assert detail['account']['email'] == accounts[0]['email']
    assert 'password_hash' not in listing.text + json.dumps(detail)
    assert post(head, a).json['code'] == 'APPLICATION_REVIEWED'
    result = post(head, b, 'rejected', reason=' 请核对平台账号\n与课题组 <script>虚构</script>。 ')
    assert result.json['data']['application']['reason'].startswith('请核对')
    for c, expected in zip(clients, ['active', 'none', 'none']):
        ctx = c.get('/api/auth/context').json['data']
        assert ctx['account']['membership_status'] == expected and ctx['account']['role'] == 'member'
        assert ctx['permissions']['shared'] is (expected == 'active')
        assert ctx['permissions']['management'] is False
        assert c.get('/api/me/account').json['data']['account'] == ctx['account']
    own = clients[1].get('/api/me/membership-application').json['data']
    assert own['application']['version'] == 2 and own['application']['status'] == 'rejected'
    assert apply(clients[1], dict(platform_account='Corrected14', research_group='补正组', expected_version=2)).status_code == 200
    assert post(head, b, version=1).json['code'] == 'APPLICATION_VERSION_CONFLICT'
    assert post(head, b, version=2).status_code == 409
    assert post(head, b, version=3).status_code == 200
    assert clients[1].get('/api/me/membership-application').json['data']['application']['reason'] is None
    after = snapshot(app.config['DATABASE_PATH'])
    for table in ['email_flows', 'email_challenges', 'administration_head']:
        assert after[table] == before[table]
    with opened(app.config['DATABASE_PATH']) as third:
        for target in [a, b]:
            saved = dict(third.execute('SELECT * FROM accounts WHERE id=?', (target,)).fetchone())
            original = next(r for r in accounts if r['id'] == target)
            assert all(saved[k] == original[k] for k in original.keys() - {'membership_status'})
            m = third.execute('SELECT * FROM membership_applications WHERE account_id=?', (target,)).fetchone()
            p = third.execute('SELECT * FROM verified_profiles WHERE account_id=?', (target,)).fetchone()
            assert m['reviewer_id'] == p['verified_by'] == actor['id']
            assert m['reviewed_at'] == p['verified_at'] and m['status'] == 'approved'
        assert third.execute('PRAGMA foreign_key_check').fetchall() == []
    print('AC01/02/03/07/10，接续1.3 AC03/04/08/11：原API/CLI→真实审核→本人原会话→拒绝补正重审，第三连接三对象核对。')


@pytest.mark.parametrize('extra', [{'role':'head'}, {'account_id':1}, {'platform_account':'注入'}, {'membership_status':'active'}, {'reviewer_id':1}, {'verified_profile':{}}])
def test_forged_fields_no_write(setup, app, extra):
    head, _, _, accounts = setup
    before = snapshot(app.config['DATABASE_PATH'])
    assert post(head, accounts[0]['id'], extra=extra).status_code == 422
    assert snapshot(app.config['DATABASE_PATH']) == before


@pytest.mark.parametrize('decision,reason,version', [('rejected',' \u3000\t',1), ('rejected',None,1), ('approved','',True), ('approved','',0), ('approved','',None), ('active','',1)])
def test_invalid_input_no_write(setup, app, decision, reason, version):
    head, _, _, accounts = setup
    before = snapshot(app.config['DATABASE_PATH'])
    assert post(head, accounts[0]['id'], decision, version, reason).status_code == 422
    assert snapshot(app.config['DATABASE_PATH']) == before


@pytest.mark.parametrize('decision', ['approved', 'rejected'])
def test_revoked_fixture_real_reapply_review_stable_profile_and_only_member(setup, app, decision):
    head, _, clients, accounts = setup
    a = accounts[0]['id']
    assert post(head, a).status_code == 200
    with opened(app.config['DATABASE_PATH']) as db, transaction(db):
        # 尚未交付1.6；明确受控撤销状态，原资料真实审核产生。
        db.execute("UPDATE accounts SET membership_status='revoked',revocation_seq=revocation_seq+1 WHERE id=?", (a,))
    before = snapshot(app.config['DATABASE_PATH'])
    assert apply(clients[0], dict(platform_account='Platform14_0', research_group='重审组', expected_version=2)).status_code == 200
    assert post(head, a, decision, 3, '本轮未通过').status_code == 200
    with opened(app.config['DATABASE_PATH']) as third:
        account = third.execute('SELECT * FROM accounts WHERE id=?', (a,)).fetchone()
        profile = third.execute('SELECT * FROM verified_profiles WHERE account_id=?', (a,)).fetchone()
        assert account['membership_status'] == ('active' if decision == 'approved' else 'revoked')
        assert account['management_role'] == 'member' and account['auth_version'] == 1
        assert profile['research_group'] == ('重审组' if decision == 'approved' else '虚构申请组0')
        assert len(third.execute('SELECT * FROM accounts').fetchall()) == 4
        assert not third.execute("SELECT name FROM sqlite_master WHERE name='registrations'").fetchall()
        assert third.execute('SELECT count(*) FROM servers').fetchone()[0] == 0
    if decision == 'rejected': assert snapshot(app.config['DATABASE_PATH'])['verified_profiles'] == before['verified_profiles']


def test_authorization_privacy_positive_control_and_csrf(setup, app):
    head, _, clients, accounts = setup
    a, b = [r['id'] for r in accounts[:2]]
    assert post(head, a, 'rejected', reason='Private14拒绝原因').status_code == 200
    assert post(head, b).status_code == 200
    assert head.get(f'{PATH}/{a}').json['data']['application']['reason'] == 'Private14拒绝原因'
    assert clients[0].get('/api/me/membership-application').json['data']['application']['reason'] == 'Private14拒绝原因'
    before = snapshot(app.config['DATABASE_PATH'])
    for actor, status in [(app.test_client(),401), *[(c,403) for c in clients]]:
        for url in [PATH, f'{PATH}/{a}', f'{PATH}/9999']:
            r = actor.get(url)
            assert r.status_code == status and r.headers['Cache-Control'] == 'no-store'
            assert not r.json.get('data')
            for private in ['Private14', 'apply14-', '虚构申请组', 'Platform14_']:
                assert private not in json.dumps(r.json, ensure_ascii=False)
        assert post(actor, a).status_code == status
    for headers in [{},{'X-CSRFToken':'wrong'}]:
        assert head.post(f'{PATH}/{a}/review',json={},headers=headers).json['code'] == 'CSRF_INVALID'
    assert snapshot(app.config['DATABASE_PATH']) == before
    with head.session_transaction() as cookie: cookie['auth_version'] += 1
    assert head.get(PATH).json['code'] == post(head,a).json['code'] == 'SESSION_RESET'
    print('AC06：真实数据/管理正向对照、本人原因合法读取、匿名/none/pending/rejected/active越权零详情、CSRF/旧登录拒绝。')


@pytest.mark.parametrize('decision,stage', [('approved','verify_profile'),('approved','activate_member'),('approved','decide'),('rejected','decide')])
def test_mid_transaction_failure_complete_rollback_and_retest(setup, app, monkeypatch, stage, decision):
    head, _, _, accounts = setup
    before = snapshot(app.config['DATABASE_PATH'])
    original = getattr(service.data, stage)
    def fail(*args):
        original(*args)
        raise RuntimeError('fictional fault after write')
    monkeypatch.setattr(service.data, stage, fail)
    assert post(head, accounts[0]['id'], decision, reason='虚构原因').status_code == 500
    assert snapshot(app.config['DATABASE_PATH']) == before
    monkeypatch.setattr(service.data, stage, original)
    assert post(head, accounts[0]['id'], decision, reason='虚构原因').status_code == 200


def test_busy_not_conflict_and_get_read_only(setup, app):
    head, _, _, accounts = setup
    before = snapshot(app.config['DATABASE_PATH'])
    app.config['DB_BUSY_TIMEOUT_MS'] = 1
    with opened(app.config['DATABASE_PATH']) as blocker, transaction(blocker):
        r = post(head, accounts[0]['id'])
        assert r.status_code == 503 and r.json['code'] == 'DATABASE_BUSY'
    assert snapshot(app.config['DATABASE_PATH']) == before
    assert head.get(PATH).status_code == 200
    assert head.get(f'{PATH}/{accounts[0]["id"]}').status_code == 200
    assert head.get(f'{PATH}/9999').status_code == 404
    assert snapshot(app.config['DATABASE_PATH']) == before


@pytest.mark.parametrize('same_target,second_decision', [(True,'approved'),(True,'rejected'),(False,'approved')])
def test_independent_overlapping_reviews_single_winner_and_unique_platform(setup, app, monkeypatch, same_target,second_decision):
    head, _, clients, accounts = setup
    if not same_target:
        # 两pending相同草稿合法，靠真实拒绝→补正建立。
        assert post(head, accounts[1]['id'], 'rejected', reason='改为同账号测试').status_code == 200
        assert apply(clients[1], dict(platform_account='Platform14_0',research_group='并发组',expected_version=2)).status_code == 200
    second = app.test_client(); login(second, 'Review_主管')
    barrier = Barrier(2); connections = []; original = service.transaction
    @contextmanager
    def overlap(db, **kwargs):
        connections.append(id(db)); barrier.wait(timeout=10)
        with original(db, **kwargs): yield db
    monkeypatch.setattr(service, 'transaction', overlap)
    ids = [accounts[0]['id'], accounts[0 if same_target else 1]['id']]
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(post, c, target, 'approved' if i==0 else second_decision, 1 if same_target or i==0 else 3, '并发未通过原因') for i,(c,target) in enumerate(zip([head, second],ids))]
        results = [f.result(timeout=15) for f in futures]
    assert sorted(r.status_code for r in results) == [200,409] and len(set(connections)) == 2
    with opened(app.config['DATABASE_PATH']) as third:
        profiles = third.execute("SELECT * FROM verified_profiles WHERE platform_key='Platform14_0'").fetchall()
        winner = next(r.json['data'] for r in results if r.status_code == 200)
        assert len(profiles) == (1 if winner['application']['status']=='approved' else 0)
        if profiles: assert profiles[0]['account_id'] == winner['account']['account_id']
        assert third.execute('PRAGMA foreign_key_check').fetchall() == []
        if not same_target:
            loser = next(target for target in ids if target != winner['account']['account_id'])
            assert third.execute('SELECT status FROM membership_applications WHERE account_id=?',(loser,)).fetchone()[0] == 'pending'
            assert third.execute('SELECT membership_status FROM accounts WHERE id=?',(loser,)).fetchone()[0] == 'none'
    print(json.dumps(dict(case='同申请双审核' if same_target else '同平台两申请', connections=connections, statuses=[r.status_code for r in results], third_connection_checked=True)))


@pytest.mark.parametrize('change,expected', [('demotion','FORBIDDEN'), ('revocation','FORBIDDEN'), ('auth_version','SESSION_RESET'), ('correction','APPLICATION_VERSION_CONFLICT'), ('occupied','PLATFORM_ACCOUNT_LINKED')])
def test_waiting_review_rechecks_transaction_latest_states(setup, app, monkeypatch, change, expected):
    head, actor, clients, accounts = setup
    admin = clients[2]; a = accounts[0]['id']; admin_id = accounts[2]['id']
    assert post(head, admin_id).status_code == 200
    with opened(app.config['DATABASE_PATH']) as db, transaction(db):
        # 普通admin只是合法隔离角色fixture；非3.1实际任命。
        db.execute("UPDATE accounts SET management_role='admin' WHERE id=?", (admin_id,))
    entered = Event(); original = service.get_db
    def tracked():
        db = original(); db.set_trace_callback(lambda sql: entered.set() if sql == 'BEGIN IMMEDIATE' else None); return db
    monkeypatch.setattr(service, 'get_db', tracked)
    with ThreadPoolExecutor(max_workers=1) as pool:
        with opened(app.config['DATABASE_PATH']) as blocker, transaction(blocker):
            f = pool.submit(post, admin, a)
            assert entered.wait(10)
            with pytest.raises(TimeoutError): f.result(timeout=.05)
            if change == 'demotion': blocker.execute("UPDATE accounts SET management_role='member',demotion_seq=demotion_seq+1 WHERE id=?", (admin_id,))
            elif change == 'revocation': blocker.execute("UPDATE accounts SET management_role='member',membership_status='revoked',revocation_seq=revocation_seq+1 WHERE id=?", (admin_id,))
            elif change == 'auth_version': blocker.execute('UPDATE accounts SET auth_version=auth_version+1 WHERE id=?', (admin_id,))
            elif change == 'correction':
                blocker.execute("UPDATE membership_applications SET proposed_research_group='fixture新版本',version=version+1 WHERE account_id=?",(a,))
            else: blocker.execute("UPDATE verified_profiles SET platform_account='Platform14_0',platform_key='Platform14_0' WHERE account_id=?", (admin_id,))
        assert f.result(timeout=10).json['code'] == expected
    with opened(app.config['DATABASE_PATH']) as third:
        assert third.execute('SELECT membership_status FROM accounts WHERE id=?',(a,)).fetchone()[0] == 'none'
        assert third.execute('SELECT status FROM membership_applications WHERE account_id=?',(a,)).fetchone()[0] == 'pending'
        assert third.execute('SELECT count(*) FROM verified_profiles WHERE account_id=?',(a,)).fetchone()[0] == 0
    print(f'AC05/06/07 等待锁→受控{change}提交→审核拒绝{expected}；独立连接及第三连接。真实降级/撤销后续故事补验。')


@pytest.mark.parametrize('correction_first', [True,False])
def test_real_correction_and_old_review_two_orders(setup, app, monkeypatch, correction_first):
    head, _, clients, accounts = setup
    a=accounts[0]['id']
    assert post(head,a,'rejected',reason='真实拒绝补正前置').status_code == 200
    barrier=Barrier(2); release=Event(); original=transaction; ids=[]
    @contextmanager
    def review_order(db, **kwargs):
        if not kwargs.get('write',True):
            with original(db,**kwargs): yield db
            return
        ids.append(id(db));barrier.wait(timeout=10)
        if correction_first: assert release.wait(10)
        try:
            with original(db,**kwargs): yield db
        finally:
            if not correction_first: release.set()
    @contextmanager
    def correction_order(db, **kwargs):
        ids.append(id(db));barrier.wait(timeout=10)
        if not correction_first: assert release.wait(10)
        try:
            with original(db,**kwargs): yield db
        finally:
            if correction_first: release.set()
    monkeypatch.setattr(service,'transaction',review_order)
    monkeypatch.setattr(own_service,'transaction',correction_order)
    with ThreadPoolExecutor(max_workers=2) as pool:
        r=pool.submit(post,head,a,'approved',1)
        c=pool.submit(apply,clients[0],dict(platform_account='NewActual14',research_group='真实补正组',expected_version=2))
        rr,cr=r.result(timeout=15),c.result(timeout=15)
    assert rr.json['code']=='APPLICATION_VERSION_CONFLICT' and cr.status_code==200
    with opened(app.config['DATABASE_PATH']) as third:
        row=third.execute('SELECT * FROM membership_applications WHERE account_id=?',(a,)).fetchone()
        assert row['version']==3 and row['status']=='pending' and row['proposed_platform_account']=='NewActual14'
        assert row['reviewer_id'] is None and row['reason'] is None
        assert third.execute('SELECT membership_status FROM accounts WHERE id=?',(a,)).fetchone()[0]=='none'
        assert third.execute('SELECT count(*) FROM verified_profiles WHERE account_id=?',(a,)).fetchone()[0]==0
    assert len(set(ids))==2
    print(json.dumps(dict(case='真实补正先→旧审后' if correction_first else '旧审先拒→真实补正后',connections=ids,third_checked=True),ensure_ascii=False))


@pytest.mark.parametrize('decision', ['approved','rejected'])
def test_repeated_processed_and_head_cannot_be_reapproved_or_demoted(setup, app, decision):
    head, actor, _, accounts=setup
    a=accounts[0]['id']
    assert post(head,a,decision,reason='虚构原因').status_code==200
    before=snapshot(app.config['DATABASE_PATH'])
    assert post(head,a,decision,2,'后来原因').json['code']=='APPLICATION_STATE_CONFLICT'
    assert post(head,actor['id'],'approved',2).json['code']=='APPLICATION_STATE_CONFLICT'
    assert snapshot(app.config['DATABASE_PATH'])==before


def test_current_admin_fixture_can_review_and_notice_does_not_restore_permissions(setup,app):
    head,_,clients,accounts=setup
    admin=clients[2]; admin_id=accounts[2]['id']; a=accounts[0]['id']
    assert post(head,admin_id).status_code==200
    with opened(app.config['DATABASE_PATH']) as db,transaction(db):
        db.execute("UPDATE accounts SET management_role='admin' WHERE id=?",(admin_id,))
    assert admin.get(PATH).status_code==200 and post(admin,a).status_code==200
    with opened(app.config['DATABASE_PATH']) as db,transaction(db):
        db.execute("UPDATE accounts SET management_role='member',demotion_seq=demotion_seq+1 WHERE id=?",(admin_id,))
    ctx=admin.get('/api/auth/context').json['data']
    assert ctx['identity_notice']=='management_demoted' and ctx['permissions']['management'] is False and ctx['permissions']['shared'] is True
    assert admin.post('/api/auth/notices/ack',json={}).json['code']=='CSRF_INVALID'
    assert auth_post(admin,'notices/ack',{'role':'admin'}).status_code==422
    assert auth_post(admin,'notices/ack').status_code==200
    assert 'identity_notice' not in admin.get('/api/auth/context').json['data']
    assert admin.get(PATH).status_code==403


def test_real_reapproval_current_active_not_stale_revocation_notice(setup,app):
    head,_,clients,accounts=setup
    a=accounts[0]['id']
    assert post(head,a).status_code==200
    with opened(app.config['DATABASE_PATH']) as db,transaction(db):
        db.execute("UPDATE accounts SET membership_status='revoked',revocation_seq=revocation_seq+1 WHERE id=?",(a,))
    assert clients[0].get('/api/auth/context').json['data']['identity_notice']=='membership_revoked'
    assert apply(clients[0],dict(platform_account='Platform14_0',research_group='原账号重申',expected_version=2)).status_code==200
    assert post(head,a,version=3).status_code==200
    current=clients[0].get('/api/auth/context').json['data']
    assert current['account']['membership_status']=='active' and 'identity_notice' not in current

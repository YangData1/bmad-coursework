"""1.3合法隔离前置；fixture结果不是实际审核、撤销或T-02。"""

from concurrent.futures import ThreadPoolExecutor, TimeoutError
from contextlib import contextmanager
from threading import Barrier, Event
import json

import pytest

from app.data.database import opened, transaction
from app.services import membership
from test_auth import register, login
from test_registration import rows

PATH = '/api/me/membership-application'
BODY = dict(platform_account='  Platform_X x  ', research_group='  虚构课题组  ', expected_version=None)


def post(client, body=None):
    token = client.get('/api/auth/csrf').json['data']['csrf_token']
    return client.post(PATH, json=BODY if body is None else body, headers={'X-CSRFToken': token})


def prepare(app, client, *, status=None, membership_status='none', profile=False):
    account = register(app, client)
    reviewer = register(app, app.test_client(), login_name='Reviewer', email='reviewer@example.org')
    with opened(app.config['DATABASE_PATH']) as db, transaction(db):
        db.execute("UPDATE accounts SET membership_status='active',management_role='admin' WHERE id=?", (reviewer['id'],))
        db.execute("INSERT INTO verified_profiles VALUES(?, 'ReviewerPlatform', 'ReviewerPlatform', '虚构核对组', 1, ?, 1000)", (reviewer['id'], reviewer['id']))
        db.execute("INSERT INTO membership_applications VALUES(?, 'ReviewerPlatform', '虚构核对组', 'approved', NULL, 1, ?, 1000, 1000)", (reviewer['id'], reviewer['id']))
        db.execute('UPDATE accounts SET membership_status=?,revocation_seq=? WHERE id=?', (membership_status, 1 if membership_status == 'revoked' else 0, account['id']))
        if status:
            db.execute('INSERT INTO membership_applications VALUES(?,?,?,?,?,3,?,1000,?)',
                       (account['id'], 'Old_X', '旧课题组', status, '请核对原账号与课题组。' if status == 'rejected' else None,
                        None if status == 'pending' else reviewer['id'], None if status == 'pending' else 2000))
        if profile:
            db.execute("INSERT INTO verified_profiles VALUES(?, 'Old_X', 'Old_X', '原已核对组', 2, ?, 1000)", (account['id'], reviewer['id']))
    assert login(client).status_code == 200
    return account, reviewer


def all_rows(app):
    return {t: rows(app, t) for t in ['accounts', 'membership_applications', 'verified_profiles', 'email_flows', 'email_challenges']}


def test_first_submission_persistent_read_relogin_whitelist_and_no_grant(app, client):
    account = register(app, client)
    assert login(client).status_code == 200
    before = all_rows(app)
    assert client.get(PATH).json['data']['application'] is None
    response = post(client)
    assert response.json['code'] == 'APPLICATION_SUBMITTED'
    saved = response.json['data']
    assert saved['account']['account_id'] == account['id']
    assert saved['account']['membership_status'] == 'none' and saved['account']['role'] == 'member'
    assert saved['permissions']['shared'] is False
    assert saved['application'] == dict(platform_account='Platform_X x', research_group='虚构课题组', status='pending', reason=None, version=1, submitted_at=saved['application']['submitted_at'], reviewed_at=None)
    assert saved['application']['submitted_at'].endswith('Z')
    assert response.headers['Cache-Control'] == 'no-store'
    assert login(client).status_code == 200
    assert client.get(PATH).json['data'] == saved
    after = all_rows(app)
    for table in before:
        if table != 'membership_applications': assert after[table] == before[table]
    assert len(after['membership_applications']) == 1 and rows(app, 'verified_profiles') == []
    assert set(saved['application']) == {'platform_account','research_group','status','reason','version','submitted_at','reviewed_at'}
    print('AC01/03/11：真实Mock注册→登录→POST→GET→重登GET，原ID/邮箱/资格/角色保持，草稿未核对。')


@pytest.mark.parametrize('field,value', [('platform_account',''),('platform_account',' \u2003\t'),('research_group','\n \u3000'),('research_group',None),('platform_account',123),('expected_version',True),('expected_version',0)])
def test_invalid_independent_backend_validation_no_write(app, client, field, value):
    register(app, client); login(client)
    before = all_rows(app)
    response = post(client, BODY | {field:value})
    assert response.status_code == 422 and field in response.json['field_errors']
    assert all_rows(app) == before


def test_long_text_case_internal_characters_and_parameterized_sql(app, client):
    register(app, client); login(client)
    platform = "X'; SELECT * FROM accounts; -- 中  Aa\t" + '长'*4096
    group = '<script>fictional()</script>\n' + '课题组'*2000
    saved = post(client, BODY | dict(platform_account=' '+platform+' ',research_group=group)).json['data']['application']
    assert saved['platform_account'] == platform and saved['research_group'] == group
    assert len(rows(app, 'accounts')) == 1


@pytest.mark.parametrize('membership_status,status,profile', [('none','rejected',False),('revoked','approved',True),('revoked','rejected',True),('revoked',None,True)])
def test_correction_and_reapplication_preserve_stable_identity_profile_and_clear_review(app, client, membership_status, status, profile):
    prepare(app, client, membership_status=membership_status, status=status, profile=profile)
    before = all_rows(app)
    response = post(client, BODY | {'expected_version':3 if status else None})
    assert response.status_code == 200
    after = all_rows(app)
    for table in ['accounts','verified_profiles','email_flows','email_challenges']:
        assert after[table] == before[table]
    saved = response.json['data']['application']
    assert saved['status'] == 'pending' and saved['version'] == (4 if status else 1)
    assert saved['reason'] is None and saved['reviewed_at'] is None
    assert response.json['data']['account']['membership_status'] == membership_status
    row = after['membership_applications'][0]
    assert row['reviewer_id'] is None and row['submitted_at'] > 1000
    assert len(after['membership_applications']) == len(before['membership_applications']) + (0 if status else 1)
    print(f'AC04/05 fixture {membership_status}/{status}：真实补正/重申POST；fixture不算审核/撤销，未建登记表。')


@pytest.mark.parametrize('membership_status,status', [('none',None),('none','pending'),('none','rejected'),('active','approved'),('revoked','approved'),('revoked','pending'),('revoked','rejected')])
def test_legal_current_state_read_only_not_derived_from_approved(app, client, membership_status, status):
    prepare(app, client, membership_status=membership_status, status=status, profile=membership_status != 'none')
    before = all_rows(app)
    result = client.get(PATH).json['data']
    assert result['account']['membership_status'] == membership_status
    assert (result['application']['status'] if status else result['application']) == status
    assert client.get('/api/me/account').json['data']['account'] == result['account']
    assert all_rows(app) == before


def test_uniqueness_against_verified_profile_self_allowed_pending_not_reserved(app, client):
    account, reviewer = prepare(app, client, membership_status='revoked',status='approved',profile=True)
    before = all_rows(app)
    response = post(client, BODY | dict(platform_account='ReviewerPlatform',expected_version=3))
    assert response.json['code'] == 'PLATFORM_ACCOUNT_LINKED'
    assert all_rows(app) == before
    for private in ['reviewer@example.org','虚构核对组','ReviewerPlatform']:
        assert private not in response.text
    assert post(client, BODY | dict(platform_account=' Old_X ',expected_version=3)).status_code == 200
    other = app.test_client()
    register(app, other, login_name='Other', email='other@example.org'); login(other,'Other')
    # pending仅为草稿；精确大小写独立，不猜测平台别名。
    assert post(other, BODY | dict(platform_account='old_x')).status_code == 200
    third = app.test_client()
    register(app, third, login_name='Third', email='third@example.org'); login(third,'Third')
    assert post(third, BODY | dict(platform_account='old_x')).status_code == 200
    assert len(rows(app,'verified_profiles')) == 2
    print('AC06：他人已核对占用拒绝且无泄露；本人原关联允许；两相同pending草稿不预占；大小写精确。')


@pytest.mark.parametrize('extra', [{'account_id':999},{'role':'admin'},{'membership_status':'active'},{'status':'approved'},{'reviewer_id':1},{'reason':'自批'},{'email':'new@example.org'}])
def test_forged_fields_rejected_without_write(app, client, extra):
    register(app, client); login(client)
    before = all_rows(app)
    assert post(client, BODY | extra).status_code == 422
    assert all_rows(app) == before


def test_privacy_other_applicant_active_member_and_csrf_old_cookie(app, client):
    account, reviewer = prepare(app, client,status='rejected')
    other = app.test_client(); login(other,'Reviewer')
    before = all_rows(app)
    own = client.get(PATH).json['data']['application']
    assert own['reason']
    for actor in [app.test_client(), other]:
        for url in [PATH, PATH+'?account_id='+str(account['id']), PATH+'/'+str(account['id'])]:
            response = actor.get(url)
            if actor is other and url == PATH:
                assert response.status_code == 200 and response.json['data']['application']['platform_account'] == 'ReviewerPlatform'
            else: assert response.status_code in {401,404,422}
            assert own['reason'] not in response.text and '旧课题组' not in response.text
    for headers in [{},{'X-CSRFToken':'wrong'}]:
        assert client.post(PATH,json=BODY,headers=headers).json['code'] == 'CSRF_INVALID'
    assert post(other).json['code'] == 'MEMBERSHIP_ACTIVE'
    for actor in [app.test_client()]: assert post(actor).status_code == 401
    with client.session_transaction() as cookie: cookie['auth_version'] += 1
    assert client.get(PATH).json['code'] == 'SESSION_RESET'
    assert post(client).json['code'] == 'SESSION_RESET'
    assert all_rows(app) == before


@pytest.mark.parametrize('status,membership_status,version,code', [('pending','none',3,'APPLICATION_PENDING'),('rejected','none',2,'APPLICATION_VERSION_CONFLICT'),('approved','active',3,'MEMBERSHIP_ACTIVE')])
def test_state_and_version_do_not_overwrite(app,client,status,membership_status,version,code):
    prepare(app,client,status=status,membership_status=membership_status,profile=membership_status=='active')
    before = all_rows(app)
    assert post(client,BODY | {'expected_version':version}).json['code'] == code
    assert all_rows(app) == before


@pytest.mark.parametrize('status,membership_status', [(None,'none'),('rejected','none'),('approved','revoked')])
def test_mid_write_fault_rolls_back_and_retest(app,client,monkeypatch,status,membership_status):
    prepare(app,client,status=status,membership_status=membership_status,profile=membership_status=='revoked')
    before = all_rows(app)
    original = membership.data.save
    def fail(*args):
        original(*args)
        raise RuntimeError('fictional after application write')
    monkeypatch.setattr(membership.data,'save',fail)
    body = BODY | {'expected_version':3 if status else None}
    assert post(client,body).status_code == 500
    assert all_rows(app) == before
    monkeypatch.setattr(membership.data,'save',original)
    assert post(client,body).status_code == 200


def test_busy_and_read_failure_distinct_not_empty(app,client,monkeypatch):
    register(app,client);login(client)
    before=all_rows(app)
    app.config['DB_BUSY_TIMEOUT_MS']=1
    with opened(app.config['DATABASE_PATH']) as db, transaction(db):
        assert post(client).json['code'] == 'DATABASE_BUSY'
    assert all_rows(app)==before
    monkeypatch.setattr(membership.data,'application',lambda *args: (_ for _ in ()).throw(RuntimeError('fixture read failure')))
    response=client.get(PATH)
    assert response.status_code==500 and not response.json.get('data')


@pytest.mark.parametrize('correction',[False,True])
def test_real_overlapping_independent_requests_only_one_current_winner(app,client,monkeypatch,correction):
    account,_=prepare(app,client,status='rejected' if correction else None)
    second=app.test_client(); login(second)
    barrier=Barrier(2); connections=[]
    original=membership.transaction
    @contextmanager
    def overlapping(db,**kwargs):
        connections.append(id(db)); barrier.wait(timeout=10)
        with original(db,**kwargs): yield db
    monkeypatch.setattr(membership,'transaction',overlapping)
    bodies=[BODY | dict(platform_account='Winner_'+str(i),expected_version=3 if correction else None) for i in range(2)]
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures=[pool.submit(post,actor,body) for actor,body in zip([client,second],bodies)]
        results=[f.result(timeout=15) for f in futures]
    assert sorted(r.status_code for r in results)==[200,409]
    assert len(set(connections))==2
    winner=next(r.json['data']['application'] for r in results if r.status_code==200)
    with opened(app.config['DATABASE_PATH']) as third:
        saved=third.execute('SELECT * FROM membership_applications WHERE account_id=?',(account['id'],)).fetchall()
        assert len(saved)==1 and saved[0]['proposed_platform_account']==winner['platform_account']
        assert saved[0]['version']==(4 if correction else 1)
    print(json.dumps(dict(case='双补正' if correction else '双首次',connections=connections,statuses=[r.status_code for r in results],winner=winner['platform_account'],third_connection_checked=True),ensure_ascii=False))


@pytest.mark.parametrize('change,expected', [('active','MEMBERSHIP_ACTIVE'),('version','SESSION_RESET'),('profile','PLATFORM_ACCOUNT_LINKED')])
def test_waiting_writer_rechecks_latest_account_and_profile(app,client,monkeypatch,change,expected):
    account,reviewer=prepare(app,client)
    entered=Event(); original=membership.get_db
    def signalled():
        db=original()
        db.set_trace_callback(lambda sql: entered.set() if sql == 'BEGIN IMMEDIATE' else None)
        return db
    monkeypatch.setattr(membership,'get_db',signalled)
    with ThreadPoolExecutor(max_workers=1) as pool:
        with opened(app.config['DATABASE_PATH']) as writer, transaction(writer):
            future=pool.submit(post,client)
            assert entered.wait(10)
            with pytest.raises(TimeoutError): future.result(timeout=.05)
            if change=='active': writer.execute("UPDATE accounts SET membership_status='active',management_role='admin' WHERE id=?",(account['id'],))
            elif change=='version': writer.execute('UPDATE accounts SET auth_version=auth_version+1 WHERE id=?',(account['id'],))
            else: writer.execute("UPDATE verified_profiles SET platform_account='Platform_X x',platform_key='Platform_X x' WHERE account_id=?",(reviewer['id'],))
        assert future.result(timeout=10).json['code']==expected
    with opened(app.config['DATABASE_PATH']) as third:
        assert third.execute('SELECT count(*) FROM membership_applications WHERE account_id=?',(account['id'],)).fetchone()[0]==0
        if change=='active': assert third.execute('SELECT management_role FROM accounts WHERE id=?',(account['id'],)).fetchone()[0]=='admin'
    print(f'AC08 fixture {change}：独立连接持写锁→请求进入等待→前置变化提交→旧写拒绝，第三连接核对。')

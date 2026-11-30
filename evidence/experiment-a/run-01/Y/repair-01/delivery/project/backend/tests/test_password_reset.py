"""1.9原请求/CSRF/文件库；虚构配置与MockSMTP，不使用个人材料。"""

import json
import re
import shutil
import sqlite3

import pytest
from werkzeug.security import check_password_hash

from app import create_app
from app.data.database import opened
from app.data.migrations import MIGRATIONS, scripts, upgrade, validate
from app.infrastructure.mail import MailDependency
from app.services import password_reset as service
from test_auth import register, login
from test_registration import rows, DETAILS, start as register_start, binding as register_binding
from test_email_change import start as change_start, post as change_post, binding as change_binding
from test_membership_review import setup, post as review
from test_membership_revocation import revoke
from test_membership import post as apply

PATH = '/api/auth/password-reset/'
NEW_PASSWORD = '  虚构新密码Reset_19  '
TABLES = ['accounts', 'email_flows', 'email_challenges', 'reset_grants']


def post(client, action, body):
    csrf = client.get('/api/auth/csrf').json['data']['csrf_token']
    return client.post(PATH + action, json=body, headers={'X-CSRFToken': csrf})


def binding(flow, code):
    return {k: flow[k] for k in ('flow_id', 'flow_token', 'generation', 'submission_version', 'email')} | {'code': code}


def start(app, client, email=DETAILS['email']):
    response = post(client, 'start', {'email': email})
    assert response.status_code == 200, response.json['code']
    code = re.search(r'验证码：([0-9]{6})', app.extensions['mail'].deliveries[-1]['body']).group(1)
    return response.json['data'], code


def grant(app, client, email=DETAILS['email']):
    flow, code = start(app, client, email)
    response = post(client, 'verify', binding(flow, code))
    assert response.status_code == 200, response.json['code']
    return flow, code, response.json['data']


def complete(client, capability, password=NEW_PASSWORD):
    return post(client, 'complete', {'reset_grant': capability['reset_grant'], 'password': password})


def snapshot(app):
    return {table: rows(app, table) for table in TABLES}


@pytest.fixture
def owner(app, client):
    account = register(app, client)
    assert login(client).status_code == 200
    return client, account


def test_public_reset_all_old_sessions_dual_login_and_other_account(owner, app, caplog):
    first, account = owner
    second = app.test_client(); assert login(second).status_code == 200
    other = app.test_client(); register(app, other, login_name='Other19', email='other19@example.org')
    assert login(other, 'Other19').status_code == 200
    anonymous = app.test_client()
    before = rows(app, 'accounts')
    flow, code, capability = grant(app, anonymous)
    assert anonymous.get('/api/me/account').status_code == 401
    assert rows(app, 'accounts') == before
    stored = rows(app, 'reset_grants')[0]
    assert stored['token_hash'] != capability['reset_grant'] and stored['consumed_at'] is None
    assert capability['expires_at'] == flow['expires_at']
    assert post(anonymous, 'verify', binding(flow, code)).json['code'] == 'CODE_UNAVAILABLE'
    response = complete(anonymous, capability)
    assert response.json['code'] == 'PASSWORD_RESET' and response.json['data'] is None
    assert anonymous.get('/api/me/account').status_code == 401  # 成功不自动登录
    saved = rows(app, 'accounts')[0]
    assert saved['auth_version'] == 2 and check_password_hash(saved['password_hash'], NEW_PASSWORD)
    assert {k:v for k,v in saved.items() if k not in {'password_hash','auth_version'}} == {
        k:v for k,v in account.items() if k not in {'password_hash','auth_version'}}
    for c in [first, second]:
        for path in ['/api/auth/context','/api/me/account','/api/me/membership-application',
                     '/api/platform-accounts/lookup?platform_account=any', '/api/management/members']:
            denied = c.get(path)
            assert denied.status_code == 401 and denied.json['code'] == 'SESSION_RESET'
            assert not denied.json.get('data') and denied.headers['Cache-Control'] == 'no-store'
    assert other.get('/api/me/account').status_code == 200
    for identifier in [account['email'], account['login_name']]:
        assert login(app.test_client(), identifier).status_code == 401
        assert login(app.test_client(), identifier, NEW_PASSWORD).json['data']['account']['account_id'] == account['id']
    assert complete(anonymous, capability).json['code'] == 'RESET_UNAVAILABLE'
    assert rows(app, 'reset_grants')[0]['consumed_at'] is not None
    for secret in [NEW_PASSWORD, code, capability['reset_grant'], flow['flow_token']]:
        assert secret not in caplog.text and secret not in response.text
    print('AC07：两个独立旧Cookie全部已交付受保护入口401；双入口旧密码拒绝/新密码同ID；其他账号保持；无自动登录。')


@pytest.mark.parametrize('value', ['', 'bad', None, 1, 'x@example.org\r\nBcc:y@example.org'])
def test_invalid_email_no_mutation(owner, app, value):
    before = snapshot(app)
    response = post(app.test_client(), 'start', {'email': value})
    assert response.status_code == 422 and 'email' in response.json['field_errors']
    assert snapshot(app) == before


def test_email_key_and_unknown_do_not_reset_original(app, client):
    account = register(app, client, email='Local.Name+Tag@例子。公司.cn')
    flow, code = start(app, app.test_client(), ' Local.Name+Tag@XN--FSQU00A.XN--55QX5D.CN ')
    assert flow['email'] == account['email']
    assert post(client, 'verify', binding(flow, code)).status_code == 200
    before = snapshot(app)
    for email in ['local.name+Tag@例子.公司.cn','LocalName@例子.公司.cn','unregistered@example.org']:
        r = post(client, 'start', {'email': email})
        assert r.json['code'] == 'RESET_EMAIL_UNKNOWN' and not r.json.get('data')
    assert snapshot(app) == before


@pytest.mark.parametrize('candidate,valid', [
    ('a'*7,False),('a'*8,True),('a'*128,True),('a'*129,False),(' '*8,False),
    ('\u3000'*8,False),('１２３４５６７８',False),('١٢٣٤٥٦٧٨',False),('12345678',False),
    ('中文密码测试十九',True),('😀'*8,True),('😀'*128,True),('  abcdef  ',True),
    ('abcdefgh',True),('ABCDEFGH',True),('²'*8,True),('e\u0301'*4,True)])
def test_password_policy_raw_codepoints_and_reusable_grant(owner, app, candidate, valid):
    c = app.test_client(); _, _, capability = grant(app, c)
    before = rows(app, 'accounts')
    r = complete(c, capability, candidate)
    assert r.status_code == (200 if valid else 422)
    if valid:
        saved = rows(app, 'accounts')[0]
        assert check_password_hash(saved['password_hash'], candidate)
        if candidate != candidate.strip(): assert not check_password_hash(saved['password_hash'], candidate.strip())
    else:
        assert rows(app, 'accounts') == before and rows(app, 'reset_grants')[0]['consumed_at'] is None
        assert complete(c, capability).status_code == 200


def test_same_current_refused_and_historical_password_allowed(owner, app, monkeypatch):
    clock=[1_800_000_000_000]; monkeypatch.setattr(service,'now_ms',lambda:clock[0])
    c=app.test_client(); _,_,capability=grant(app,c)
    before=rows(app,'accounts')
    assert complete(c,capability,DETAILS['password']).json['code']=='PASSWORD_UNCHANGED'
    assert rows(app,'accounts')==before and rows(app,'reset_grants')[0]['consumed_at'] is None
    assert complete(c,capability).status_code==200
    clock[0]+=60000
    _,_,new=grant(app,c)
    assert complete(c,new,DETAILS['password']).status_code==200
    assert rows(app,'accounts')[0]['auth_version']==3
    print('AC05：相同当前密码不消费；第二次重置允许回到已成为历史的原密码，无历史密码禁用库。')


@pytest.mark.parametrize('value', [123456,'１２３４５６','12345','1234567',' 123456','12345a',None])
def test_code_ascii_format(owner, app, value):
    c=app.test_client(); flow,_=start(app,c)
    assert post(c,'verify',binding(flow,value)).status_code==422
    assert rows(app,'email_challenges')[-1]['failed_attempts']==0


def test_five_errors_commit_and_leading_zero(owner, app, monkeypatch):
    monkeypatch.setattr(service.secrets,'randbelow',lambda _:1234)
    c=app.test_client(); flow,code=start(app,c); assert code=='001234'
    for i in range(1,6):
        assert post(c,'verify',binding(flow,'009999')).status_code==422
        assert rows(app,'email_challenges')[-1]['failed_attempts']==i
    assert post(c,'verify',binding(flow,code)).json['code']=='CODE_UNAVAILABLE'
    assert rows(app,'reset_grants')==[]


@pytest.mark.parametrize('elapsed', [599999,600000,600001])
@pytest.mark.parametrize('stage', ['code','grant'])
def test_expiry_no_extension(owner, app, monkeypatch, elapsed, stage):
    clock=[1_800_000_000_000]; monkeypatch.setattr(service,'now_ms',lambda:clock[0])
    c=app.test_client(); flow,code=start(app,c)
    if stage=='grant':
        clock[0]+=599000
        capability=post(c,'verify',binding(flow,code)).json['data']
        assert capability['expires_at']==flow['expires_at']
    clock[0]=1_800_000_000_000+elapsed
    r=post(c,'verify',binding(flow,code)) if stage=='code' else complete(c,capability)
    assert r.status_code==(200 if elapsed<600000 else 409)


@pytest.mark.parametrize('state', ['accepted','unknown','failed'])
def test_resend_scope_rotation_and_failure_no_restore(owner, app, monkeypatch, state):
    clock=[1_800_000_000_000]; monkeypatch.setattr(service,'now_ms',lambda:clock[0])
    candidates=iter([1234,1234,9876]); monkeypatch.setattr(service.secrets,'randbelow',lambda _:next(candidates))
    c=app.test_client(); flow,code,capability=grant(app,c)
    before=snapshot(app); clock[0]+=59999
    early=post(app.test_client(),'start',{'email':DETAILS['email']})
    assert early.json['code']=='RESEND_TOO_EARLY' and 'flow_token' not in early.text
    assert snapshot(app)==before
    mail=app.extensions['mail']; original=mail.send
    def send(**kwargs): original(**kwargs); return state
    monkeypatch.setattr(mail,'send',send); clock[0]+=1
    newer,new_code=start(app,c)
    assert new_code=='009876' and newer['flow_token']!=flow['flow_token']
    assert complete(c,capability).json['code']=='RESET_UNAVAILABLE'
    assert post(c,'verify',binding(flow,code)).json['code']=='FLOW_INVALID'
    r=post(c,'verify',binding(newer,new_code))
    assert r.status_code==(409 if state=='failed' else 200)
    assert rows(app,'accounts')[0]['auth_version']==1


def test_unconfigured_and_prepared_callback_failure(owner, app, monkeypatch):
    c=app.test_client(); mail=app.extensions['mail']; app.extensions['mail']=MailDependency()
    before=snapshot(app)
    assert post(c,'start',{'email':DETAILS['email']}).json['code']=='MAIL_NOT_CONFIGURED'
    assert snapshot(app)==before
    app.extensions['mail']=mail
    def fail(*_): raise sqlite3.OperationalError('明确虚构回写失败')
    monkeypatch.setattr(service,'send_callback',fail)
    flow,code=start(app,c)
    assert flow['send_state']=='unknown' and rows(app,'email_challenges')[-1]['send_state']=='prepared'
    assert post(c,'verify',binding(flow,code)).status_code==200


def test_csrf_binding_strict_fields_cross_purpose_and_no_secret_storage(owner, app):
    c=app.test_client(); flow,code=start(app,c)
    registration,regcode=register_start(app,app.test_client(),login_name='Unfinished19',email='unregistered19@example.org')
    changed,changecode=change_start(app,owner[0])
    for f,otp in [(registration,regcode),(changed,changecode)]:
        assert post(c,'verify',binding(f,otp)).json['code']=='FLOW_INVALID'
    for key,value in [('flow_token','x'*43),('email','other19@example.org'),('generation',2),('submission_version',2)]:
        assert post(c,'verify',binding(flow,code)|{key:value}).json['code']=='FLOW_INVALID'
    capability=post(c,'verify',binding(flow,code)).json['data']
    bodies={'start':{'email':DETAILS['email']},'verify':binding(flow,code),
            'complete':{'reset_grant':capability['reset_grant'],'password':NEW_PASSWORD}}
    before=snapshot(app)
    for action,body in bodies.items():
        for headers in [{},{'X-CSRFToken':'bad'}]:
            assert c.post(PATH+action,json=body,headers=headers).json['code']=='CSRF_INVALID'
        for extra in [{'account_id':owner[1]['id']},{'role':'head'}]:
            assert post(c,action,body|extra).status_code in {409,422}
        assert post(c,action+'?token=fictional',body).status_code==422
    for value in ['x'*43,'short',None,1]:
        assert post(c,'complete',{'reset_grant':value,'password':NEW_PASSWORD}).json['code']=='RESET_UNAVAILABLE'
    assert snapshot(app)==before
    serialized=json.dumps(snapshot(app),ensure_ascii=False)
    assert capability['reset_grant'] not in serialized and flow['flow_token'] not in serialized
    with c.session_transaction() as session:
        assert not any(k in session for k in ['reset_grant','password','code','flow_token'])


@pytest.mark.parametrize('phase', ['consume_challenge','issue_grant'])
def test_verification_failure_rolls_back_code_and_grant(owner, app, monkeypatch, phase):
    c=app.test_client(); flow,code=start(app,c); before=snapshot(app)
    original=getattr(service.data,phase)
    def fail(*args): original(*args); raise RuntimeError('明确虚构验证中段故障')
    monkeypatch.setattr(service.data,phase,fail)
    assert post(c,'verify',binding(flow,code)).status_code==500 and snapshot(app)==before
    monkeypatch.setattr(service.data,phase,original)
    assert post(c,'verify',binding(flow,code)).status_code==200


@pytest.mark.parametrize('phase', ['consume_grant','replace_password','close_capabilities'])
def test_completion_failure_rolls_back_everything_then_retry(owner, app, monkeypatch, phase):
    c=app.test_client(); _,_,capability=grant(app,c); before=snapshot(app)
    original=getattr(service.data,phase)
    def fail(*args): original(*args); raise RuntimeError('明确虚构改密中段故障')
    monkeypatch.setattr(service.data,phase,fail)
    assert complete(c,capability).status_code==500 and snapshot(app)==before
    assert login(app.test_client()).status_code==200
    monkeypatch.setattr(service.data,phase,original)
    assert complete(c,capability).status_code==200


@pytest.mark.parametrize('stage', ['flow','grant'])
def test_real_email_change_invalidates_old_reset(owner, app, stage):
    own,account=owner; c=app.test_client(); flow,code=start(app,c)
    capability=post(c,'verify',binding(flow,code)).json['data'] if stage=='grant' else None
    change,otp=change_start(app,own,'current19@example.org')
    assert change_post(own,'complete',change_binding(change,otp)).status_code==200
    before=rows(app,'accounts')
    r=complete(c,capability) if capability else post(c,'verify',binding(flow,code))
    assert r.status_code==409 and rows(app,'accounts')==before
    if capability: assert rows(app,'reset_grants')[0]['invalidated_at'] is not None
    assert post(c,'start',{'email':account['email']}).json['code']=='RESET_EMAIL_UNKNOWN'
    _,_,new=grant(app,c,'current19@example.org'); assert complete(c,new).status_code==200
    assert rows(app,'accounts')[0]['id']==account['id']


def test_real_reset_before_old_email_change_rejects_and_email_change_fault_rolls_back_grant(owner, app, monkeypatch):
    own,_=owner; c=app.test_client(); _,_,capability=grant(app,c)
    change,otp=change_start(app,own)
    from app.services import email_change
    original=email_change.data.close_old_capabilities
    def fail(*args): original(*args); raise RuntimeError('明确虚构换绑废grant失败')
    monkeypatch.setattr(email_change.data,'close_old_capabilities',fail); before=snapshot(app)
    assert change_post(own,'complete',change_binding(change,otp)).status_code==500
    assert snapshot(app)==before
    monkeypatch.setattr(email_change.data,'close_old_capabilities',original)
    assert complete(c,capability).status_code==200
    assert change_post(own,'complete',change_binding(change,otp)).json['code']=='SESSION_RESET'
    assert rows(app,'accounts')[0]['email']==DETAILS['email']


@pytest.mark.parametrize('status', ['pending','rejected','active','revoked','reapplied','head'])
def test_real_status_paths_do_not_restore_qualification_or_change_identity(setup, app, status):
    head,head_account,clients,accounts=setup
    own,account=clients[0],accounts[0]
    if status=='rejected': assert review(head,account['id'],'rejected',reason='虚构未通过').status_code==200
    if status in {'active','revoked','reapplied'}:
        assert review(head,account['id']).status_code==200
    if status in {'revoked','reapplied'}:
        assert revoke(head,account['id']).status_code==200
    if status=='reapplied':
        assert apply(own,dict(platform_account='Platform14_0',research_group='重申虚构组',expected_version=2)).status_code==200
    if status=='head': own,account=head,head_account
    assert review(head,accounts[1]['id']).status_code==200
    lookup='/api/platform-accounts/lookup?platform_account=Platform14_1'
    assert clients[1].get(lookup).json['data']['contact']['email']==accounts[1]['email']
    before={t:rows(app,t) for t in ['accounts','verified_profiles','membership_applications','administration_head']}
    resetter=app.test_client(); _,_,capability=grant(app,resetter,account['email'])
    assert complete(resetter,capability).status_code==200
    fresh=app.test_client(); result=login(fresh,account['login_name'],NEW_PASSWORD)
    assert result.status_code==200 and result.json['data']['account']['account_id']==account['id']
    for t in before.keys()-{'accounts'}: assert rows(app,t)==before[t]
    for saved,old in zip(rows(app,'accounts'),before['accounts']):
        assert all(saved[k]==v for k,v in old.items() if k not in {'password_hash','auth_version'})
    r=fresh.get(lookup)
    if status in {'active','head'}: assert r.status_code==200
    else: assert r.status_code==403 and not r.json.get('data') and accounts[1]['email'] not in r.text
    print('AC11真实前置状态 '+status+'：原ID/申请/profile/资格/角色/head保持，有效共享对照存在，未授权内容0。')


def test_restart_and_new_schema_upgrade_preserve_records(owner, app, tmp_path):
    c=app.test_client(); _,_,capability=grant(app,c); assert complete(c,capability).status_code==200
    before=snapshot(app)
    restarted=create_app({'APP_MODE':'bootstrap','DATABASE_PATH':app.config['DATABASE_PATH'],
        'SECRET_KEY':'fictional19-signing-'*4,'OTP_HMAC_KEY':'fictional19-hmac-'*4})
    assert login(restarted.test_client(),password=NEW_PASSWORD).status_code==200
    assert snapshot(app)==before
    old_chain=tmp_path/'old-chain'; old_chain.mkdir()
    for p in sorted(MIGRATIONS.glob('*.sql'))[:4]: shutil.copy2(p,old_chain/p.name)
    old=tmp_path/'old.sqlite3'; upgrade(old,directory=old_chain)
    with opened(old) as db:
        db.execute("INSERT INTO accounts(login_name,login_key,email,email_key,password_hash,created_at) VALUES('Old19','old19','old19@example.org','old19@example.org','fictional-hash',1)")
        original=[tuple(r) for r in db.execute('SELECT * FROM accounts')]
    result=upgrade(old); assert result['version']==len(scripts()) and result['applied']==len(scripts())-4 and result['backup']
    with opened(old) as db:
        assert validate(db)==len(scripts()) and [tuple(r) for r in db.execute('SELECT * FROM accounts')]==original
        assert db.execute('SELECT count(*) FROM reset_grants').fetchone()[0]==0
        with pytest.raises(sqlite3.IntegrityError):
            db.execute("INSERT INTO reset_grants(token_hash,account_id,email_version,auth_version,challenge_id,expires_at) VALUES('fictional',999,1,1,999,1)")
    with opened(result['backup']) as db:
        assert db.execute('PRAGMA user_version').fetchone()[0]==4
        assert not db.execute("SELECT 1 FROM sqlite_master WHERE name='reset_grants'").fetchone()

"""故事1.1：虚构地址、真实迁移/CSRF/文件库；只用内存模拟SMTP。"""

import json
import re
import sqlite3

import pytest
from werkzeug.security import check_password_hash

from app.data.database import opened
from app.infrastructure.mail import MailDependency
from app.services import registration as service
from app.services.registration_inputs import RegistrationError, email_address, registration_details


DETAILS = {'login_name': 'User_甲', 'email': 'fictional@example.org', 'password': '  密码Abcdef  '}


def post(client, path, body):
    csrf = client.get('/api/auth/csrf').json['data']['csrf_token']
    return client.post('/api/auth/register/' + path, json=body, headers={'X-CSRFToken': csrf})


def start(app, client, **changes):
    response = post(client, 'start', {**DETAILS, **changes})
    assert response.status_code == 200, response.json
    flow = response.json['data']
    code = re.search(r'验证码：([0-9]{6})', app.extensions['mail'].deliveries[-1]['body']).group(1)
    return flow, code


def binding(flow, code=None):
    result = {key: flow[key] for key in ('flow_id', 'flow_token', 'generation', 'submission_version', 'email')}
    if code is not None:
        result['code'] = code
    return result


def rows(app, table):
    with opened(app.config['DATABASE_PATH']) as db:
        return [dict(row) for row in db.execute(f'SELECT * FROM {table}')]


def test_happy_path_scrypt_no_session_secrets_and_result(app, client, caplog, monkeypatch):
    monkeypatch.setattr(service.secrets, 'randbelow', lambda n: 1234)
    flow, code = start(app, client)
    assert code == '001234'
    assert rows(app, 'accounts') == []
    response = post(client, 'complete', binding(flow, code))
    assert response.json['code'] == 'REGISTERED'
    account, = rows(app, 'accounts')
    assert account['id'] > 0 and account['membership_status'] == 'none' and account['management_role'] == 'member'
    assert account['email'] == DETAILS['email'] and account['login_key'] == 'user_甲'
    assert account['password_hash'].startswith('scrypt:')
    assert check_password_hash(account['password_hash'], DETAILS['password'])
    assert not check_password_hash(account['password_hash'], DETAILS['password'].strip())
    assert not check_password_hash(account['password_hash'], DETAILS['password'].lower())
    assert rows(app, 'email_challenges')[0]['consumed_at'] is not None
    assert rows(app, 'email_flows')[0]['closed_at'] is not None
    with client.session_transaction() as session:
        assert set(session) == {'csrf_token'}
    assert post(client, 'status', binding(flow)).json['data']['registered'] is True
    assert post(client, 'complete', binding(flow, code)).json['code'] == 'CODE_UNAVAILABLE'
    serialized = json.dumps(rows(app, 'accounts')+rows(app, 'email_flows')+rows(app, 'email_challenges'), ensure_ascii=False)
    assert DETAILS['password'] not in serialized + caplog.text + response.text
    assert code not in flow.values() and 'code_mac' not in flow
    assert flow['flow_token'] not in serialized + caplog.text
    assert response.headers['Cache-Control'] == 'no-store'
    assert 'password' not in app.extensions['mail'].deliveries[0]['body']


@pytest.mark.parametrize('value,valid', [('甲乙',True),('AB_1-',True),('a'*32,True),('  Ab  ',True),('a',False),('a'*33,False),('a b',False),('a@b',False),('😀甲',False),('éa',False),('𠀀甲',False),('ＡＢ',False)])
def test_login_boundaries(value, valid):
    if valid:
        assert registration_details({**DETAILS,'login_name':value})[0] == value.strip()
    else:
        with pytest.raises(RegistrationError) as error:
            registration_details({**DETAILS,'login_name':value})
        assert 'login_name' in error.value.field_errors


@pytest.mark.parametrize('value,valid', [('abcdefg',False),('a'*129,False),('a'*128,True),('abcdefgh',True),('😀'*8,True),('😀'*128,True),('１２３４５６７８',False),('12345678',False),('١٢٣٤٥٦٧٨',False),(' '*8,False),('\u2003'*8,False),('中 文密 码 甲乙',True),('²'*8,True),('  abcd  ',True)])
def test_password_unicode_codepoints(value, valid):
    if valid:
        assert registration_details({**DETAILS,'password':value})[-1] == value
    else:
        with pytest.raises(RegistrationError) as error:
            registration_details({**DETAILS,'password':value})
        assert 'password' in error.value.field_errors


@pytest.mark.parametrize('value', ['', 'abc', 'a@@example.org', 'a b@example.org', '\nfoo@example.org', 'foo@example.org\r\nBcc:x@example.org', None, 123])
def test_email_invalid(value):
    with pytest.raises(ValueError):
        email_address(value)


def test_email_keys_and_no_alias_guess():
    assert email_address('  A.B+X@EXAMPLE.ORG  ') == ('A.B+X@EXAMPLE.ORG','A.B+X@example.org')
    assert email_address('Test@例子.中国')[1] == 'Test@xn--fsqu00a.xn--fiqs8s'
    assert email_address('Test@example.org')[1] != email_address('test@example.org')[1]
    assert email_address('a.b@example.org')[1] != email_address('ab@example.org')[1]


@pytest.mark.parametrize('changes,field', [({'login_name':'x'},'login_name'),({'password':'12345678'},'password'),({'email':'a\n@example.org'},'email')])
def test_server_rejects_invalid_without_any_write(app, client, changes, field):
    response = post(client, 'start', {**DETAILS,**changes})
    assert response.status_code == 422 and field in response.json['field_errors']
    assert not rows(app,'email_flows') and not rows(app,'accounts')
    assert not app.extensions['mail'].deliveries


def test_duplicate_name_email_and_final_email_recheck(app, client):
    first, code = start(app,client)
    second, second_code = start(app,client, login_name='Other', email='other@example.org')
    assert post(client,'complete',binding(first,code)).status_code == 200
    for changes, expected in [({'login_name':'USER_甲','email':'next@example.org'},'LOGIN_NAME_EXISTS'),({'login_name':'Next'},'EMAIL_REGISTERED')]:
        assert post(client,'start',{**DETAILS,**changes}).json['code'] == expected
    # 另一个合法已验证账号在最终提交之前占用目标邮箱；不提前消费。
    with opened(app.config['DATABASE_PATH']) as db:
        db.execute("UPDATE accounts SET email='other@example.org',email_key='other@example.org' WHERE id=1")
    assert post(client,'complete',binding(second,second_code)).json['code'] == 'EMAIL_REGISTERED'
    assert len(rows(app,'accounts')) == 1
    assert rows(app,'email_challenges')[1]['consumed_at'] is None
    assert rows(app,'email_flows')[1]['closed_at'] is None


@pytest.mark.parametrize('field,value', [('email','else@example.org'),('flow_token','x'*43),('flow_id',999),('generation',2),('submission_version',2),('generation',True)])
def test_capability_target_generation_binding(app, client, field, value):
    flow, code = start(app,client)
    payload = {**binding(flow,code),field:value}
    assert post(client,'complete',payload).json['code'] == 'FLOW_INVALID'
    assert not rows(app,'accounts')
    assert rows(app,'email_challenges')[0]['failed_attempts'] == 0


def test_cross_flow_and_purpose_are_rejected(app, client):
    first, code = start(app,client)
    other, other_code = start(app,client,login_name='Other',email='other@example.org')
    assert post(client,'complete',binding(other,code if code != other_code else 'not-code')).status_code != 200
    assert post(client,'complete',{**binding(first,code),'purpose':'reset_password'}).json['code'] == 'FLOW_INVALID'
    with opened(app.config['DATABASE_PATH']) as db:
        db.execute("UPDATE email_flows SET purpose='reset_password' WHERE id=?",(first['flow_id'],))
    assert post(client,'complete',binding(first,code)).json['code'] == 'FLOW_INVALID'
    assert not rows(app,'accounts')


@pytest.mark.parametrize('value', [123456,'12345','１２３４５６','1234567',' 123456'])
def test_code_is_six_ascii_string(app,client,value):
    flow,_=start(app,client)
    assert post(client,'complete',binding(flow,value)).status_code == 422
    assert rows(app,'email_challenges')[0]['failed_attempts'] == 0


@pytest.mark.parametrize('offset,expected',[(599999,200),(600000,409),(600001,409)])
def test_expiry_exact_boundary(app,client,monkeypatch,offset,expected):
    clock=[1_800_000_000_000]
    monkeypatch.setattr(service,'now_ms',lambda:clock[0])
    flow,code=start(app,client)
    clock[0]+=offset
    assert post(client,'complete',binding(flow,code)).status_code == expected


def test_fifth_wrong_committed_and_correct_after_rejected(app,client):
    flow,code=start(app,client)
    wrong='000000' if code != '000000' else '000001'
    for attempt in range(1,6):
        assert post(client,'complete',binding(flow,wrong)).json['code'] == 'CODE_INCORRECT'
        challenge=rows(app,'email_challenges')[0]
        assert challenge['failed_attempts'] == attempt
        assert (challenge['invalidated_at'] is not None) == (attempt == 5)
    assert post(client,'complete',binding(flow,code)).json['code'] == 'CODE_UNAVAILABLE'
    assert not rows(app,'accounts')


def test_resend_boundary_cross_browser_no_token_leak_and_old_value_different(app,client,monkeypatch):
    clock=[1_800_000_000_000]
    monkeypatch.setattr(service,'now_ms',lambda:clock[0])
    candidates=iter([1234,1234,5678])
    monkeypatch.setattr(service.secrets,'randbelow',lambda n:next(candidates))
    first,code=start(app,client)
    original=rows(app,'email_flows')+rows(app,'email_challenges')
    other=app.test_client()
    clock[0]+=59999
    early=post(other,'start',DETAILS)
    assert early.status_code == 409 and early.json['code'] == 'RESEND_TOO_EARLY'
    assert first['flow_token'] not in early.text
    assert rows(app,'email_flows')+rows(app,'email_challenges') == original
    clock[0]+=1
    second,new_code=start(app,other)
    assert code == '001234' and new_code == '005678'
    assert second['flow_token'] != first['flow_token']
    assert post(client,'complete',binding(first,code)).json['code'] == 'FLOW_INVALID'
    assert post(other,'complete',binding(second,code)).json['code'] == 'CODE_INCORRECT'
    assert post(other,'complete',binding(second,new_code)).status_code == 200


@pytest.mark.parametrize('state,expected',[('accepted',200),('unknown',200),('failed',409)])
def test_send_states_and_failed_resend_never_restores_old(app,client,monkeypatch,state,expected):
    clock=[1_800_000_000_000]
    monkeypatch.setattr(service,'now_ms',lambda:clock[0])
    first,code=start(app,client)
    clock[0]+=60000
    mail=app.extensions['mail']
    original_send=mail.send
    def send(**kw):
        original_send(**kw)
        return state
    monkeypatch.setattr(mail,'send',send)
    current,new_code=start(app,client)
    assert current['send_state'] == state
    assert post(client,'complete',binding(first,code)).json['code'] == 'FLOW_INVALID'
    assert post(client,'complete',binding(current,new_code)).status_code == expected


def test_accepted_state_write_failure_prepared_still_verifies(app,client,monkeypatch):
    def fail(*args):
        raise sqlite3.OperationalError('fictional callback failure')
    monkeypatch.setattr(service,'send_callback',fail)
    flow,code=start(app,client)
    assert flow['send_state'] == 'unknown'
    assert rows(app,'email_challenges')[0]['send_state'] == 'prepared'
    assert post(client,'complete',binding(flow,code)).status_code == 200


def test_no_configuration_no_challenge_or_fake_success(app,client):
    app.extensions['mail']=MailDependency()
    response=post(client,'start',DETAILS)
    assert response.status_code == 503 and response.json['code'] == 'MAIL_NOT_CONFIGURED'
    assert rows(app,'email_flows') == []


def test_duplicate_email_still_identified_when_mail_not_configured(app,client):
    flow,code=start(app,client)
    assert post(client,'complete',binding(flow,code)).status_code==200
    app.extensions['mail']=MailDependency()
    assert post(client,'start',DETAILS).json['code']=='EMAIL_REGISTERED'


@pytest.mark.parametrize('phase',['after_account','after_consumption'])
def test_final_transaction_fault_rolls_everything_back(app,client,monkeypatch,phase):
    flow,code=start(app,client)
    if phase == 'after_account':
        original=service.data.create_account
        def fail(*args):
            original(*args)
            raise RuntimeError('fictional injected failure')
        monkeypatch.setattr(service.data,'create_account',fail)
    else:
        with opened(app.config['DATABASE_PATH']) as db:
            db.execute("CREATE TRIGGER abort_close BEFORE UPDATE OF closed_at ON email_flows BEGIN SELECT RAISE(ABORT,'fictional fault'); END;")
    assert post(client,'complete',binding(flow,code)).status_code == 500
    assert not rows(app,'accounts')
    assert rows(app,'email_challenges')[0]['consumed_at'] is None
    assert rows(app,'email_flows')[0]['closed_at'] is None
    if phase == 'after_account':
        monkeypatch.setattr(service.data,'create_account',original)
    else:
        with opened(app.config['DATABASE_PATH']) as db:
            db.execute('DROP TRIGGER abort_close')
    assert post(client,'complete',binding(flow,code)).status_code == 200


def test_csrf_forged_authority_and_undelivered_routes(app,client):
    for headers in ({},{'X-CSRFToken':'invalid'}):
        response=client.post('/api/auth/register/start',json=DETAILS,headers=headers)
        assert response.json['code'] == 'CSRF_INVALID'
    for extra in ({'membership_status':'active'},{'management_role':'admin'},{'account_id':1}):
        assert post(client,'start',{**DETAILS,**extra}).status_code == 422
    assert not rows(app,'email_flows')
    assert client.get('/api/management/members').status_code == 401
    assert client.get('/api/servers').status_code == 401
    assert client.get('/api/auth/login').status_code == 404
    # 1.3引入本人申请；未登录明确401，不能回退成网页。
    assert client.get('/api/me/membership-application').status_code == 401


def test_status_requires_current_capability_and_is_read_only(app,client):
    flow,code=start(app,client)
    before=rows(app,'email_flows')+rows(app,'email_challenges')
    assert post(client,'status',binding(flow)).json['data']['registered'] is False
    assert post(client,'status',{**binding(flow),'flow_token':'x'*43}).status_code == 409
    assert rows(app,'email_flows')+rows(app,'email_challenges') == before


def test_restart_preserves_identity_and_consumption(app,client):
    from app import create_app
    flow,code=start(app,client)
    post(client,'complete',binding(flow,code))
    before=rows(app,'accounts')
    fresh=create_app({key:app.config[key] for key in ('DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY')} | {'APP_MODE':'bootstrap'})
    assert rows(fresh,'accounts') == before
    assert post(fresh.test_client(),'complete',binding(flow,code)).json['code'] == 'CODE_UNAVAILABLE'

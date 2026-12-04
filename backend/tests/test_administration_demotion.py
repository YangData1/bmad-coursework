"""3.2：真实任命再降级，快照/权限/字段及提醒周期，不借角色fixture。"""
import pytest
from app.services import administration as service
from app.data.database import opened, transaction
from test_auth import login, auth_post, register
from test_usage_registrations import usage, post as create
from test_administration import appoint, payload as appointment, PATH
from test_server_disabling import snapshot
from test_membership_revocation import revoke
from test_membership import post as apply
from test_membership_review import setup, post as review


def payload(head, target):
    value = head.get(f'{PATH}/{target}').json['data']
    t = value['target']
    return dict(expected_head_version=value['head']['version'], expected_revocation_seq=t['revocation_seq'],
                expected_demotion_seq=t['demotion_seq'], expected_membership_status='active', expected_management_role='admin')


def demote(head, target, body=None, *, csrf=True, query=''):
    if body is None: body = payload(head, target)
    headers = {'X-CSRFToken': head.get('/api/auth/csrf').json['data']['csrf_token']} if csrf else {}
    return head.post(f'{PATH}/{target}/demote{query}', json=body, headers=headers)


def test_only_role_and_demotion_seq_saved_original_cookie_member_capabilities(usage, app):
    head, clients, accounts, sid, _ = usage; own = clients[0]; target = accounts[0]['id']
    assert create(own, sid).status_code == 201
    assert appoint(head, target).status_code == 200
    before = snapshot(app); result = demote(head, target)
    assert result.status_code == 200 and result.json['code'] == 'ADMINISTRATOR_DEMOTED'
    after = snapshot(app)
    for name in before:
        expected = [a | dict(management_role='member', demotion_seq=a['demotion_seq']+1) if a['id']==target else a for a in before[name]] if name=='accounts' else before[name]
        assert after[name] == expected, name
    ctx = own.get('/api/auth/context').json['data']
    assert ctx['identity_notice']=='management_demoted' and ctx['permissions']['shared'] and not ctx['permissions']['management']
    assert own.get(f'/api/servers/{sid}').status_code==200
    assert own.get('/api/me/membership-application').status_code==200
    assert own.get('/api/management/servers').status_code==403
    assert demote(head,target).status_code==409 and snapshot(app)==after
    assert result.headers['Cache-Control']=='no-store'
    assert not any(s in result.text for s in ['password_hash','auth_version','email_key'])


@pytest.mark.parametrize('kind',['head','member','none','revoked','missing','head_version','revocation_seq','demotion_seq'])
def test_head_invalid_and_old_snapshots_zero_writes(usage,app,kind):
    head,_,accounts,_,actor=usage; target=accounts[0]['id']
    assert appoint(head,target).status_code==200
    body=payload(head,target)
    if kind=='head': target=actor['id']
    elif kind=='member':target=accounts[1]['id']
    elif kind=='none':target=accounts[2]['id']
    elif kind=='revoked':
        assert demote(head,target).status_code==200
        assert revoke(head,target).status_code==200
    elif kind=='missing':target=999999
    else:body['expected_'+kind]+=1
    before=snapshot(app);response=demote(head,target,body)
    assert response.status_code==(404 if kind=='missing' else 409) and snapshot(app)==before


@pytest.mark.parametrize('kind',['anonymous','none','pending','rejected','revoked','reapply_pending','reapply_rejected','member','admin','demoted','reset'])
def test_nfr_current_roles_real_shared_positive_no_management_leak(usage,app,kind):
    from test_password_reset import grant,complete
    head,clients,accounts,sid,_=usage;target=accounts[0]['id'];actor=clients[1]
    assert create(clients[0],sid).status_code==201
    assert actor.get(f'/api/servers/{sid}').json['data']['plans']
    assert appoint(head,target).status_code==200
    body=payload(head,target)
    if kind=='anonymous':actor=app.test_client()
    elif kind=='none':
        actor=app.test_client();register(app,actor,login_name='DemotionNone',email='demotion-none@example.org');login(actor,'DemotionNone')
    elif kind in ['pending','rejected']:
        actor=clients[2]
        if kind=='rejected':assert review(head,accounts[2]['id'],'rejected',reason='私有原因32').status_code==200
    elif kind=='revoked' or kind.startswith('reapply'):
        assert revoke(head,accounts[1]['id']).status_code==200
        if kind.startswith('reapply'):
            assert apply(actor,dict(platform_account='Platform14_1',research_group='虚构重申',expected_version=2)).status_code==200
            if kind.endswith('rejected'):assert review(head,accounts[1]['id'],'rejected',version=3,reason='不符').status_code==200
    elif kind in ['admin','demoted']:
        assert appoint(head,accounts[1]['id']).status_code==200
        if kind=='demoted':assert demote(head,accounts[1]['id']).status_code==200
    elif kind=='reset':
        actor=head;reset=app.test_client();_,_,cap=grant(app,reset,'head14@example.org');assert complete(reset,cap).status_code==200
    before=snapshot(app);status=401 if kind in ['anonymous','reset'] else 403
    for url in [PATH,f'{PATH}/{target}',f'{PATH}/999999']:
        r=actor.get(url);assert r.status_code==status and not r.json.get('data')
        assert all(s not in r.text for s in ['Platform14_','apply14-','私有原因32'])
    assert demote(actor,target,body).status_code==status and snapshot(app)==before
    r=actor.get(f'/api/servers/{sid}')
    assert r.status_code==(200 if kind in ['member','admin','demoted'] else status)
    if r.status_code!=200:assert not r.json.get('data')
    print('DEMOTION_NFR1',kind,'management_leaks=0; shared_positive=True')


@pytest.mark.parametrize('extra',[dict(role='head'),dict(account_id=1),dict(password='forged'),dict(membership_status='revoked'),dict(end_kind='self'),dict(head={}),dict(expected_head_version=True),dict(expected_revocation_seq=-1),dict(expected_demotion_seq='0')])
def test_strict_fields_and_csrf(usage,app,extra):
    head,_,accounts,*_=usage;target=accounts[0]['id'];assert appoint(head,target).status_code==200
    body=payload(head,target);before=snapshot(app)
    assert demote(head,target,body|extra).status_code==422
    assert demote(head,target,body,csrf=False).json['code']=='CSRF_INVALID'
    assert head.post(f'{PATH}/{target}/demote',json=body,headers={'X-CSRFToken':'bad'}).json['code']=='CSRF_INVALID'
    assert demote(head,target,body,query='?role=head').status_code==422
    assert snapshot(app)==before


@pytest.mark.parametrize('stage',['role','seq'])
def test_atomic_failure_after_each_write_and_busy_then_retest(usage,app,monkeypatch,stage):
    head,_,accounts,*_=usage;target=accounts[0]['id'];assert appoint(head,target).status_code==200
    body=payload(head,target);before=snapshot(app)
    original=service.data.record_demotion
    def fail(db,account_id):
        if stage=='seq':original(db,account_id)
        raise RuntimeError('fictional fault at '+stage)
    monkeypatch.setattr(service.data,'record_demotion',fail)
    assert demote(head,target,body).status_code==500 and snapshot(app)==before
    monkeypatch.setattr(service.data,'record_demotion',original)
    app.config['DB_BUSY_TIMEOUT_MS']=5
    with opened(app.config['DATABASE_PATH']) as blocker,transaction(blocker):
        r=demote(head,target,body);assert r.status_code==503 and r.json['code']=='DATABASE_BUSY'
    assert snapshot(app)==before
    assert demote(head,target,body).status_code==200


def test_real_cycles_old_role_requests_ack_only_seen_snapshot(usage,app):
    head,clients,accounts,*_=usage;own=clients[0];target=accounts[0]['id'];old_appoint=appointment(head,target)
    assert appoint(head,target,old_appoint).status_code==200
    old_demote=payload(head,target);assert demote(head,target,old_demote).status_code==200
    notice=own.get('/api/auth/context').json['data'];old_ack=dict(notice_snapshot=notice['identity_notice_snapshot'])
    frozen=snapshot(app);assert appoint(head,target,old_appoint).status_code==409 and snapshot(app)==frozen
    assert appoint(head,target).status_code==200
    assert 'identity_notice' not in own.get('/api/auth/context').json['data']

    frozen=snapshot(app);assert demote(head,target,old_demote).status_code==409 and snapshot(app)==frozen
    assert demote(head,target).status_code==200
    assert auth_post(own,'notices/ack',old_ack).status_code==200
    ctx=own.get('/api/auth/context').json['data'];assert ctx['identity_notice']=='management_demoted'
    assert auth_post(own,'notices/ack',dict(notice_snapshot=ctx['identity_notice_snapshot'])).status_code==200
    assert 'identity_notice' not in own.get('/api/auth/context').json['data']
    assert auth_post(own,'notices/ack',{'notice_snapshot':'forged'}).status_code==422
    assert auth_post(clients[1],'notices/ack',old_ack).status_code==422
    before=snapshot(app);assert auth_post(own,'notices/ack',{}).status_code==422 and snapshot(app)==before
    old_appoint=appointment(head,target)
    assert revoke(head,target).status_code==200
    assert apply(own,dict(platform_account='Platform14_0',research_group='真实重申',expected_version=2)).status_code==200
    assert review(head,target,version=3).status_code==200
    before=snapshot(app);assert appoint(head,target,old_appoint).status_code==409 and snapshot(app)==before
    assert appoint(head,target).status_code==200
    assert demote(head,target).status_code==200
    assert login(own,accounts[0]['login_name']).status_code==200
    assert 'identity_notice' not in own.get('/api/auth/context').json['data']


@pytest.mark.parametrize('kind',['future','wrong_account','wrong_auth'])
def test_even_signed_snapshot_bound_to_displayed_account_version_and_sequence(usage,app,kind):
    from app.services.auth import notice_signer
    head,clients,accounts,*_=usage;own=clients[0];target=accounts[0]['id']
    assert appoint(head,target).status_code==200 and demote(head,target).status_code==200
    # 仅隔离安全边界构造：正式context绝不签发未来/跨账号/其他登录版本快照。
    fields=dict(account_id=target,auth_version=1,kind='management_demoted',seq=1)
    fields[dict(future='seq',wrong_account='account_id',wrong_auth='auth_version')[kind]]+=1
    with app.app_context():token=notice_signer().dumps(fields)
    before=snapshot(app)
    assert auth_post(own,'notices/ack',dict(notice_snapshot=token)).status_code==422
    assert snapshot(app)==before and own.get('/api/auth/context').json['data']['identity_notice']=='management_demoted'

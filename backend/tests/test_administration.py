"""3.1：真实注册/CLI/审核→任命；新入口白名单及原会话权限，不借fixture冒充任命。"""
import json
import pytest
from app.data.database import opened, transaction
from app.services import administration as service
from test_auth import login, register
from test_membership_review import setup, post as review
from test_membership import post as apply
from test_membership_revocation import revoke
from test_usage_registrations import usage, post as create
from test_servers import post as new_server
from test_server_disabling import snapshot

PATH = '/api/management/administrators'


def payload(head, target):
    result = head.get(f'{PATH}/{target}').json['data']; t = result['target']
    return dict(expected_head_version=result['head']['version'], expected_revocation_seq=t['revocation_seq'],
                expected_demotion_seq=t['demotion_seq'], expected_membership_status='active', expected_management_role='member')


def appoint(head, target, body=None, *, query='', csrf=True):
    if body is None: body = payload(head, target)
    headers = {'X-CSRFToken': head.get('/api/auth/csrf').json['data']['csrf_token']} if csrf else {}
    return head.post(f'{PATH}/{target}/appoint{query}', json=body, headers=headers)


def test_only_role_changes_original_session_management_and_readonly(usage, app):
    head, clients, accounts, sid, actor = usage; target = accounts[0]['id']
    assert create(clients[0], sid).status_code == 201
    before = snapshot(app)
    result = appoint(head, target)
    assert result.status_code == 200 and result.json['code'] == 'ADMINISTRATOR_APPOINTED'
    after = snapshot(app)
    for name in before:
        expected = [a | {'management_role': 'admin'} if a['id'] == target else a for a in before[name]] if name == 'accounts' else before[name]
        assert after[name] == expected, name
    ctx = clients[0].get('/api/auth/context').json['data']
    assert ctx['account']['account_id'] == target and ctx['account']['role'] == 'admin'
    assert ctx['permissions']['management'] and ctx['permissions']['shared'] and not ctx['permissions']['head']
    assert review(clients[0], accounts[2]['id']).status_code == 200
    assert new_server(clients[0], {'name':'真实新任admin新增'}).status_code == 201
    assert head.get(PATH).status_code == 200 and head.get(f'{PATH}/{target}').status_code == 200
    assert head.get('/management/administrators').status_code == 200
    assert head.get('/management/administrators/unknown').status_code == 404
    frozen = snapshot(app)
    assert appoint(head, target).json['code'] == 'TARGET_STATE_CONFLICT'
    assert snapshot(app) == frozen
    assert result.headers['Cache-Control'] == 'no-store'
    assert not any(key in result.text for key in ['password_hash','email_key','proposed_','auth_version'])


@pytest.mark.parametrize('kind', ['none','pending','rejected','revoked','reapply_pending','reapply_rejected','member','admin','reset','anonymous'])
def test_nfr1_roles_current_permissions_and_no_details(usage, app, kind):
    from test_password_reset import grant, complete
    head, clients, accounts, sid, _ = usage; target = accounts[0]['id']; actor=clients[1]
    assert create(clients[0], sid).status_code == 201
    assert clients[1].get(f'/api/servers/{sid}').json['data']['plans']
    body=payload(head,target)
    if kind == 'anonymous': actor=app.test_client()
    elif kind == 'none':
        actor=app.test_client();register(app,actor,login_name='AppointNone',email='appoint-none@example.org');login(actor,'AppointNone')
    elif kind in ['pending','rejected']:
        actor=clients[2]
        if kind=='rejected':assert review(head,accounts[2]['id'],'rejected',reason='虚构私有原因').status_code==200
    elif kind.startswith('reapply') or kind=='revoked':
        assert revoke(head,accounts[1]['id']).status_code==200
        if kind.startswith('reapply'):
            assert apply(actor,dict(platform_account='Platform14_1',research_group='虚构重申',expected_version=2)).status_code==200
            if kind.endswith('rejected'):assert review(head,accounts[1]['id'],'rejected',version=3,reason='仍不符').status_code==200
    elif kind=='admin':assert appoint(head,accounts[1]['id']).status_code==200
    elif kind=='reset':
        actor=head;reset=app.test_client();_,_,cap=grant(app,reset,'head14@example.org');assert complete(reset,cap).status_code==200
    before=snapshot(app);status=401 if kind in ['anonymous','reset'] else 403
    for url in [PATH,f'{PATH}/{target}',f'{PATH}/999999']:
        r=actor.get(url);assert r.status_code==status and not r.json.get('data')
        assert all(marker not in r.text for marker in ['Platform14_','虚构申请组','apply14-','虚构私有原因'])
    assert appoint(actor,target,body).status_code==status and snapshot(app)==before
    if kind in ['member','admin']:assert actor.get(f'/api/servers/{sid}').status_code==200
    print('APPOINT NFR1 '+json.dumps(dict(identity=kind,expected=status,shared_positive=True,role_details_leaked=0),ensure_ascii=False))


@pytest.mark.parametrize('change', [dict(role='head'),dict(account_id=1),dict(password='forged'),dict(membership_status='active'),dict(head={}),dict(expected_head_version=True),dict(expected_revocation_seq=-1),dict(expected_demotion_seq='0')])
def test_strict_fields_no_write(usage,app,change):
    head,_,accounts,*_=usage;target=accounts[0]['id'];body=payload(head,target)|change;before=snapshot(app)
    assert appoint(head,target,body).status_code==422 and snapshot(app)==before


@pytest.mark.parametrize('target_kind',['none','revoked','admin','head','missing','head_version','revocation_seq','demotion_seq'])
def test_invalid_target_old_snapshot_and_missing(usage,app,target_kind):
    head,_,accounts,_,actor=usage;target=accounts[0]['id'];body=payload(head,target)
    if target_kind=='none':target=accounts[2]['id']
    elif target_kind=='revoked':assert revoke(head,target).status_code==200
    elif target_kind=='admin':assert appoint(head,target,body).status_code==200
    elif target_kind=='head':target=actor['id']
    elif target_kind=='missing':target=999999
    elif target_kind=='head_version':body['expected_head_version']+=1
    else:body['expected_'+target_kind]+=1
    before=snapshot(app);r=appoint(head,target,body)
    assert r.status_code==(404 if target_kind=='missing' else 409) and snapshot(app)==before


def test_csrf_query_busy_fault_rollback_and_retest(usage,app,monkeypatch):
    head,_,accounts,*_=usage;target=accounts[0]['id'];body=payload(head,target);before=snapshot(app)
    assert appoint(head,target,body,csrf=False).json['code']=='CSRF_INVALID'
    assert head.post(f'{PATH}/{target}/appoint',json=body,headers={'X-CSRFToken':'bad'}).json['code']=='CSRF_INVALID'
    assert appoint(head,target,body,query='?role=head').status_code==422
    assert head.get(PATH+'?role=head').status_code==422
    app.config['DB_BUSY_TIMEOUT_MS']=5
    with opened(app.config['DATABASE_PATH']) as blocker,transaction(blocker):
        assert appoint(head,target,body).json['code']=='DATABASE_BUSY'
    original=service.data.appoint
    def fail(*args):original(*args);raise RuntimeError('fictional fault after role update')
    monkeypatch.setattr(service.data,'appoint',fail)
    assert appoint(head,target,body).status_code==500 and snapshot(app)==before
    monkeypatch.setattr(service.data,'appoint',original)
    assert appoint(head,target,body).status_code==200


def test_real_revoke_reapply_reapprove_rejects_old_appointment(usage,app):
    head,clients,accounts,*_=usage;target=accounts[0]['id'];old=payload(head,target)
    assert revoke(head,target).status_code==200
    assert apply(clients[0],dict(platform_account='Platform14_0',research_group='新周期',expected_version=2)).status_code==200
    assert review(head,target,version=3).status_code==200
    before=snapshot(app);assert appoint(head,target,old).status_code==409 and snapshot(app)==before
    assert appoint(head,target).status_code==200

"""2.5真实创建/更新/共享/结束，原行/版本/时间及当前授权检查。"""
import json
import sqlite3
import pytest
from app.data.database import opened, transaction
from app.data import usage_registrations as data
from app.services import usage_registrations as service
from test_auth import register, login
from test_membership_review import setup, post as review
from test_membership import post as apply
from test_membership_revocation import revoke
from test_password_reset import grant, complete
from test_usage_registrations import usage, post, rows
from test_end_registrations import end

AT = {'estimate_kind': 'at', 'expected_end_at': '2090-01-02T20:00:00.123+08:00'}
EARLY = dict(AT, expected_end_at='2090-01-02T18:00:00.123+08:00')
LATER = dict(AT, expected_end_at='2090-01-02T21:00:00.123+08:00')
UNKNOWN = {'estimate_kind': 'unknown', 'expected_end_at': None}


def update(client, rid, payload=None, *, csrf=True):
    headers = {'X-CSRFToken': client.get('/api/auth/csrf').json['data']['csrf_token']} if csrf else {}
    return client.patch(f'/api/registrations/{rid}', json=dict(UNKNOWN, expected_version=1, change_note='虚构计划更新') if payload is None else payload, headers=headers)


@pytest.mark.parametrize('old,new,required', [(AT,LATER,True),(AT,UNKNOWN,True),(AT,EARLY,False),
    (UNKNOWN,AT,False),(AT,AT,False),(UNKNOWN,UNKNOWN,False)])
@pytest.mark.parametrize('note', ['', ' \n\t\u3000', '虚构说明 <script>不执行</script> ' * 100])
def test_note_rules_and_saved_fields_shared_and_read_only(usage, app, monkeypatch, old, new, required, note):
    head, clients, accounts, sid, _ = usage
    owner, viewer = clients[:2]
    monkeypatch.setattr(service, 'now_ms', lambda: 1800000000000)
    r = post(owner, sid, old).json['data']['registration']; post(viewer, sid)
    before = rows(app)
    monkeypatch.setattr(service, 'now_ms', lambda: 1800000000123)
    response = update(owner, r['id'], dict(new, expected_version=1, change_note=note))
    if required and not note.strip():
        assert response.status_code == 422 and 'change_note' in response.json['field_errors']
        assert rows(app) == before
        return
    assert response.status_code == 200 and response.json['code'] == 'REGISTRATION_UPDATED'
    saved = response.json['data']['registration']
    assert saved['version'] == 2 and saved['updated_at'] == service.iso(1800000000123)
    assert saved['change_note'] == note and saved['estimate_kind'] == new['estimate_kind']
    for key in ['id','account_id','server_id','created_at','ended_at','end_kind','end_reason','ended_by']:
        assert saved[key] == r[key]
    assert rows(app)[1] == before[1]
    frozen = rows(app)
    for path in [f'/api/registrations/{r["id"]}', f'/api/servers/{sid}', f'/api/servers/{sid}/registrations/mine']:
        result = owner.get(path); assert result.json['data']['registration'] == saved
        assert result.headers['Cache-Control'] == 'no-store'
    shared = viewer.get(f'/api/servers/{sid}').json['data']['plans'][0]
    assert all(shared[k] == saved[k] for k in ['id','change_note','expected_end_at','updated_at','estimate_kind'])
    assert rows(app) == frozen


@pytest.mark.parametrize('new', [dict(AT,expected_end_at=v) for v in [None,'2027-01-15T08:00:00+08:00',
    '2020-01-01T00:00+08:00','2090-01-02T20:00','2090-02-30T12:00+08:00','bad','2090-01-02',0]]+
    [dict(UNKNOWN,expected_end_at='2090-01-02T12:00Z'), {'estimate_kind':'bad'}, {'estimate_kind':'at'}])
def test_invalid_new_estimates_zero_write(usage, app, monkeypatch, new):
    monkeypatch.setattr(service,'now_ms',lambda:1800000000000)
    owner,sid=usage[1][0],usage[3]; rid=post(owner,sid,AT).json['data']['registration']['id']; before=rows(app)
    response=update(owner,rid,dict(new,expected_version=1,change_note='虚构说明'))
    assert response.status_code == 422 and rows(app)==before


def test_exact_now_old_overdue_and_expiry_reads(usage, app, monkeypatch):
    owner,sid=usage[1][0],usage[3]; clock=[1800000000000]; monkeypatch.setattr(service,'now_ms',lambda:clock[0])
    r=post(owner,sid,AT).json['data']['registration']; before=rows(app)
    equal=dict(AT,expected_end_at=service.iso(clock[0]),expected_version=1,change_note='说明')
    assert update(owner,r['id'],equal).status_code==422 and rows(app)==before
    clock[0]=rows(app)[0]['expected_end_at']+1
    future=service.iso(clock[0]+1000)
    assert update(owner,r['id'],dict(AT,expected_end_at=future,expected_version=1,change_note='原预计已过')).status_code==200
    frozen=rows(app)
    for delta in [999,1000,1001]:
        clock[0]=before[0]['expected_end_at']+1+delta
        assert owner.get(f'/api/servers/{sid}').status_code==200
        assert rows(app)==frozen


@pytest.mark.parametrize('version', [None,True,False,0,-1,1.0,'1',[],{}])
def test_invalid_version_no_fallback(usage,app,version):
    owner,sid=usage[1][0],usage[3];rid=post(owner,sid).json['data']['registration']['id'];before=rows(app)
    assert update(owner,rid,dict(UNKNOWN,expected_version=version)).status_code==422 and rows(app)==before


def test_version_before_note_and_newest_old_estimate(usage,app):
    owner,sid=usage[1][0],usage[3];rid=post(owner,sid,AT).json['data']['registration']['id']
    assert update(owner,rid,dict(EARLY,expected_version=1)).status_code==200
    before=rows(app);nineteen=dict(AT,expected_end_at='2090-01-02T19:00+08:00')
    response=update(owner,rid,dict(nineteen,expected_version=1))
    assert response.status_code==409 and response.json['code']=='VERSION_CONFLICT' and not response.json['field_errors']
    assert rows(app)==before
    assert update(owner,rid,dict(nineteen,expected_version=2)).json['field_errors']['change_note']
    assert rows(app)==before
    assert update(owner,rid,dict(nineteen,expected_version=2,change_note='新原预计18点延至19点')).status_code==200


@pytest.mark.parametrize('identity',['anonymous','none','pending','rejected','revoked','reapply_pending','reapply_rejected','reset'])
def test_current_identity_matrix_no_leak(usage,app,identity):
    head,clients,accounts,sid,_=usage;actor=clients[0];rid=post(actor,sid,AT).json['data']['registration']['id']
    assert clients[1].get(f'/api/servers/{sid}').json['data']['plans'][0]['email']==accounts[0]['email']
    expected=403
    if identity=='anonymous': actor=app.test_client();expected=401
    elif identity=='none':
        actor=app.test_client();register(app,actor,login_name='Update_None',email='update-none@example.org');assert login(actor,'Update_None').status_code==200
    elif identity in ['pending','rejected']:
        actor=clients[2]
        if identity=='rejected': assert review(head,accounts[2]['id'],'rejected',reason='虚构').status_code==200
    elif identity=='reset':
        reset=app.test_client();_,_,capability=grant(app,reset,accounts[0]['email']);assert complete(reset,capability).status_code==200;expected=401
    else:
        assert revoke(head,accounts[0]['id']).status_code==200
        if identity.startswith('reapply'):
            assert apply(actor,dict(platform_account='Platform14_0',research_group='虚构重申',expected_version=2)).status_code==200
            if identity=='reapply_rejected': assert review(head,accounts[0]['id'],'rejected',version=3,reason='虚构').status_code==200
    before=rows(app);checks=[]
    for target in [rid,999999]:
        for r in [update(actor,target,dict(UNKNOWN,expected_version=0,change_note='')),actor.get(f'/api/registrations/{target}')]:
            assert r.status_code==expected and not r.json.get('data') and r.headers['Cache-Control']=='no-store'
            assert all(v not in r.text for v in [accounts[0]['email'],'虚构申请组0','2090-01-02T12:00:00.123Z'])
            checks.append(dict(status=r.status_code,code=r.json['code'],registration=0,group=0,email=0))
    assert rows(app)==before
    print('UPDATE_NFR1 '+json.dumps(dict(identity=identity,positive_id=rid,requests=checks),ensure_ascii=False))


@pytest.mark.parametrize('role',['member','admin','head'])
def test_other_owner_even_managers_cannot_update(usage,app,role):
    head,clients,accounts,sid,_=usage;rid=post(clients[0],sid,AT).json['data']['registration']['id']
    actor=head if role=='head' else clients[1]
    if role=='admin':
        with opened(app.config['DATABASE_PATH']) as db: db.execute("UPDATE accounts SET management_role='admin' WHERE id=?",(accounts[1]['id'],))
    before=rows(app);r=update(actor,rid,dict(UNKNOWN,expected_version=0))
    assert r.status_code==403 and not r.json.get('data') and rows(app)==before


@pytest.mark.parametrize('role',['admin','head'])
def test_managers_can_update_only_their_own_plan(usage,app,role):
    head,clients,accounts,sid,_=usage
    actor=head if role=='head' else clients[1]
    if role=='admin':
        # 仅合法管理身份前置；不冒称未来真实任命操作。
        with opened(app.config['DATABASE_PATH']) as db:
            db.execute("UPDATE accounts SET management_role='admin' WHERE id=?",(accounts[1]['id'],))
    r=post(actor,sid).json['data']['registration']
    response=update(actor,r['id'],dict(AT,expected_version=1,change_note='管理者本人计划'))
    assert response.status_code==200 and response.json['data']['registration']['account_id']==r['account_id']
    assert response.json['data']['registration']['version']==2
    assert rows(app)[0]['change_note']=='管理者本人计划'


@pytest.mark.parametrize('field',['account_id','server_id','role','active','membership_status','ended_at','end_kind','end_reason','ended_by','extra'])
def test_forged_fields_csrf_and_missing_version(usage,app,field):
    owner,sid=usage[1][0],usage[3];rid=post(owner,sid).json['data']['registration']['id'];before=rows(app)
    assert update(owner,rid,dict(UNKNOWN,expected_version=1,**{field:'伪造'})).status_code in [403,422]
    assert update(owner,rid,dict(UNKNOWN)).status_code==422
    assert update(owner,rid,csrf=False).json['code']=='CSRF_INVALID'
    assert owner.patch(f'/api/registrations/{rid}',json={},headers={'X-CSRFToken':'bad'}).json['code']=='CSRF_INVALID'
    assert rows(app)==before


def test_terminal_new_id_disabled_and_fault_rollback(usage,app,monkeypatch):
    owner,sid=usage[1][0],usage[3];r=post(owner,sid,AT).json['data']['registration'];rid=r['id']
    original=data.update_plan
    def broken(*args): original(*args);raise sqlite3.OperationalError('虚构写后提交前故障')
    monkeypatch.setattr(data,'update_plan',broken);before=rows(app)
    assert update(owner,rid).json['code']=='DATABASE_UNAVAILABLE' and rows(app)==before
    monkeypatch.setattr(data,'update_plan',original);app.config['DB_BUSY_TIMEOUT_MS']=10
    with opened(app.config['DATABASE_PATH']) as blocker,transaction(blocker):
        response=update(owner,rid);assert response.status_code==503 and response.json['code']=='DATABASE_BUSY'
    assert rows(app)==before
    with opened(app.config['DATABASE_PATH']) as db: db.execute('UPDATE servers SET enabled=0 WHERE id=?',(sid,))
    assert update(owner,rid).json['code']=='SERVER_DISABLED' and rows(app)==before
    with opened(app.config['DATABASE_PATH']) as db: db.execute('UPDATE servers SET enabled=1 WHERE id=?',(sid,))
    assert end(owner,rid).status_code==200
    n=post(owner,sid).json['data']['registration'];before=rows(app)
    assert update(owner,rid).json['code']=='REGISTRATION_ENDED' and rows(app)==before
    assert end(owner,rid).json['code']=='ALREADY_ENDED' and rows(app)==before and n['id']!=rid
    with opened(app.config['DATABASE_PATH']) as db:
        db.execute("UPDATE registrations SET ended_at=updated_at,end_kind='server_disabled',end_reason='服务器停用',ended_by=?,version=version+1 WHERE id=?",(usage[4]['id'],n['id']))
    before=rows(app);assert update(owner,n['id']).json['code']=='REGISTRATION_ENDED' and rows(app)==before

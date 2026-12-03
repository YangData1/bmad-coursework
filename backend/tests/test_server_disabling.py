"""2.7真实多人/更新/self/撤销遗留/管理者本人，限定原子关闭及授权矩阵。"""
from contextlib import contextmanager
import json
import pytest
from app.data.database import opened, transaction
from app.data import usage_registrations as data
from app.services import servers as service
from test_auth import login, register
from test_membership_review import setup, post as review
from test_usage_registrations import usage, post as create, rows
from test_update_registrations import update, AT
from test_end_registrations import end
from test_server_correction import correction, patch
from test_membership_revocation import revoke


def disable(client, sid, body=None, *, csrf=True, query=''):
    headers = {'X-CSRFToken': client.get('/api/auth/csrf').json['data']['csrf_token']} if csrf else {}
    return client.post(f'/api/management/servers/{sid}/disable{query}', json={'expected_version': 1} if body is None else body, headers=headers)


def read(client, sid, query=''):
    return client.get(f'/api/management/servers/{sid}/disable-result{query}')


def snapshot(app):
    with opened(app.config['DATABASE_PATH']) as db:
        assert not db.execute('PRAGMA foreign_key_check').fetchall()
        return {name: [dict(r) for r in db.execute(f'SELECT * FROM {name} ORDER BY 1')]
                for name in ['accounts','servers','registrations','verified_profiles','administration_head','membership_applications']}


@pytest.fixture
def disabling(correction, app):
    head, clients, accounts, sid, other, old, own, actor = correction
    assert create(head, sid).status_code == 201
    assert create(clients[0], other['id']).status_code == 201
    assert revoke(head, accounts[1]['id']).status_code == 200
    return head, clients, accounts, sid, other, old, own, actor


def assert_closed(before, after, sid, actor):
    for name in ['accounts','verified_profiles','administration_head','membership_applications']:
        assert after[name] == before[name], name
    for old, new in zip(before['servers'], after['servers']):
        if old['id'] != sid: assert new == old
        else:
            assert new['enabled'] == 0 and new['version'] == old['version'] + 1
            assert all(new[k] == old[k] for k in old if k not in ['enabled','version','updated_at'])
            now = new['updated_at']
    for old, new in zip(before['registrations'], after['registrations']):
        if old['server_id'] != sid or old['ended_at'] is not None: assert new == old
        else:
            assert new == old | dict(ended_at=now, updated_at=now, version=old['version']+1,
                                    end_kind='server_disabled', end_reason='服务器停用', ended_by=actor)


def test_complete_limited_close_repeated_original_results_and_other_server(disabling, app):
    head, clients, _, sid, other, old, own, actor = disabling
    before = snapshot(app)
    assert read(head,sid).json['data']['open_count']==3
    response=disable(head,sid)
    assert response.status_code==200 and response.json['code']=='SERVER_DISABLED'
    assert response.json['data']['open_count']==0 and response.headers['Cache-Control']=='no-store'
    after=snapshot(app);assert_closed(before,after,sid,actor['id'])
    assert read(head,sid).json['data']==response.json['data'] and snapshot(app)==after
    for _ in range(2):
        assert disable(head,sid).json['code']=='ALREADY_DISABLED'
        assert snapshot(app)==after
    detail=clients[0].get(f'/api/servers/{sid}').json['data']
    assert detail['plans']==[] and detail['registration'] is None and detail['server']['enabled'] is False
    result=clients[0].get(f'/api/registrations/{own["id"]}').json['data']['registration']
    assert result['end_kind']=='server_disabled' and result['end_reason']=='服务器停用'
    assert end(clients[0],own['id']).json['code']=='ALREADY_ENDED'
    assert end(clients[0],old['id']).json['data']['registration']['end_kind']=='self'
    assert create(clients[0],sid).json['code']=='SERVER_DISABLED'
    assert update(clients[0],own['id'],dict(AT,expected_version=2)).json['code']=='REGISTRATION_ENDED'
    assert snapshot(app)==after
    assert clients[0].get('/api/auth/context').json['data']['account']['membership_status']=='active'
    assert create(head,other['id']).status_code==201
    print('DISABLE AC02/03/04/05',json.dumps(dict(servers=after['servers'],registrations=after['registrations'],read_only=True),ensure_ascii=False))


@pytest.mark.parametrize('body',[{},[],True,{'expected_version':True},{'expected_version':0},{'expected_version':-1},
    {'expected_version':'1'},{'expected_version':1.0},{'expected_version':None},{'expected_version':1,'extra':3}])
def test_invalid_payload_no_write(disabling,app,body):
    before=snapshot(app);response=disable(disabling[0],disabling[3],body)
    assert response.status_code==422 and snapshot(app)==before


@pytest.mark.parametrize('field',['id','server_id','enabled','account_id','role','registrations','ended_at','end_kind','end_reason','ended_by'])
def test_cannot_supply_arbitrary_close_or_actor(disabling,app,field):
    before=snapshot(app);r=disable(disabling[0],disabling[3],{'expected_version':1,field:2})
    assert r.status_code==403 and not r.json.get('data') and snapshot(app)==before


def test_version_target_query_csrf_and_disabled_name_uniqueness(disabling,app):
    head,_,_,sid,other,*_=disabling;before=snapshot(app)
    assert disable(head,sid,{'expected_version':2}).json['code']=='VERSION_CONFLICT'
    assert disable(head,sid,csrf=False).json['code']=='CSRF_INVALID'
    assert disable(head,sid,query='?other=1').status_code==422
    assert read(head,sid,'?other=1').status_code==422
    for target,code in [('999','SERVER_NOT_FOUND'),('0','VALIDATION_ERROR'),('x','VALIDATION_ERROR')]:
        assert disable(head,target).json['code']==code
        assert read(head,target).json['code']==code
    assert snapshot(app)==before
    assert disable(head,sid).status_code==200
    assert patch(head,other['id'],dict(name=before['servers'][0]['name'],expected_version=1)).json['code']=='SERVER_NAME_EXISTS'


@pytest.mark.parametrize('identity',['anonymous','none','pending','rejected','revoked','member','reset'])
def test_current_auth_zero_shared_data_with_positive_controls(disabling,app,identity):
    head,clients,accounts,sid,*_=disabling
    if identity=='anonymous':client=app.test_client()
    elif identity=='none':
        client=app.test_client();register(app,client,login_name='DisableNone',email='disable-none@example.org')
        assert login(client,'DisableNone').status_code==200
    elif identity in ['pending','rejected']:
        client=clients[2]
        if identity=='rejected':assert review(head,accounts[2]['id'],'rejected',reason='虚构拒绝').status_code==200
    elif identity=='revoked':client=clients[1]
    else:client=clients[0]
    if identity=='reset':
        from test_password_reset import grant,complete
        reset=app.test_client();_,_,cap=grant(app,reset,accounts[0]['email']);assert complete(reset,cap).status_code==200
    assert read(head,sid).json['data']['open_count']==3
    assert clients[0 if identity!='reset' else 2].get('/api/auth/context').status_code==200
    before=snapshot(app)
    for r in [read(client,sid),disable(client,sid),read(client,999),disable(client,999)]:
        assert r.status_code==(401 if identity in ['anonymous','reset'] else 403)
        assert not r.json.get('data') and r.headers['Cache-Control']=='no-store'
        text=json.dumps(r.json,ensure_ascii=False)
        assert all(a['email'] not in text for a in accounts)
        assert before['servers'][0]['name'] not in text
    assert snapshot(app)==before


@pytest.mark.parametrize('stage',['after-server','after-first','before-commit'])
def test_fault_rolls_back_all_rows_and_closes_connection(disabling,app,monkeypatch,stage):
    before=snapshot(app);connections=[]
    original=service.get_db
    def tracked():
        db=original();connections.append(db);return db
    monkeypatch.setattr(service,'get_db',tracked)
    if stage=='after-server':
        def fail(*args):raise RuntimeError('虚构清单更新后故障')
        monkeypatch.setattr(data,'close_for_disabled_server',fail)
    elif stage=='after-first':
        # 第二条真正UPDATE触发失败，第一条已在事务内关闭。
        def tracked_trigger():
            db=tracked()
            db.execute("CREATE TEMP TRIGGER fail_middle BEFORE UPDATE OF ended_at ON registrations WHEN OLD.ended_at IS NULL AND (SELECT count(*) FROM registrations WHERE end_kind='server_disabled')=1 BEGIN SELECT RAISE(ABORT,'fictional middle fault'); END")
            return db
        monkeypatch.setattr(service,'get_db',tracked_trigger)
    else:
        @contextmanager
        def fail_commit(db,**kwargs):
            with transaction(db,**kwargs):
                yield db
                raise RuntimeError('虚构提交前故障')
        monkeypatch.setattr(service,'transaction',fail_commit)
    response=disable(disabling[0],disabling[3])
    assert response.status_code==500 and response.json['code']=='INTERNAL_ERROR'
    assert snapshot(app)==before
    for db in connections:
        with pytest.raises(Exception):db.execute('SELECT 1')
    print('DISABLE_ROLLBACK',stage,'完整逐字段恢复/第三连接/请求连接close')


def test_busy_is_503_and_no_write(disabling,app):
    before=snapshot(app);app.config['DB_BUSY_TIMEOUT_MS']=20
    with opened(app.config['DATABASE_PATH']) as lock,transaction(lock):
        r=disable(disabling[0],disabling[3])
        assert r.status_code==503 and r.json['code']=='DATABASE_BUSY'
    assert snapshot(app)==before


def test_current_ordinary_admin_positive_and_wrong_csrf(disabling,app):
    _,clients,accounts,sid,*_=disabling
    with opened(app.config['DATABASE_PATH']) as db:
        db.execute("UPDATE accounts SET management_role='admin' WHERE id=?",(accounts[0]['id'],))
    admin=clients[0];before=snapshot(app)
    bad=admin.post(f'/api/management/servers/{sid}/disable',json={'expected_version':1},headers={'X-CSRFToken':'incorrect'})
    assert bad.json['code']=='CSRF_INVALID' and snapshot(app)==before
    assert disable(admin,sid).status_code==200
    after=snapshot(app);assert_closed(before,after,sid,accounts[0]['id'])
    print('DISABLE 管理员合法状态fixture正向通过，head归属保持；不宣称真实任命能力。')

"""2.6原ID修正，真实多人/更新/self前置与拒绝零写入。"""
import json
import sqlite3
import pytest
from app.data.database import opened, transaction
from app.data import servers as data
from app.services import servers as service
from test_auth import register, login
from test_membership_review import setup, post as review
from test_usage_registrations import usage, post as create, rows
from test_update_registrations import update, AT
from test_end_registrations import end
from test_servers import post as new_server
from test_membership_revocation import revoke


def patch(client, sid, payload=None, *, csrf=True, query=''):
    headers = {'X-CSRFToken': client.get('/api/auth/csrf').json['data']['csrf_token']} if csrf else {}
    return client.patch(f'/api/management/servers/{sid}{query}', json=payload if payload is not None else
                        dict(name='修正 A  B', description='修正识别说明', expected_version=1), headers=headers)


def read(client, sid):
    return client.get(f'/api/management/servers/{sid}')


def business(app):
    with opened(app.config['DATABASE_PATH']) as db:
        assert not db.execute('PRAGMA foreign_key_check').fetchall()
        return {table: [dict(r) for r in db.execute(f'SELECT * FROM {table} ORDER BY 1')]
                for table in ['servers', 'registrations', 'verified_profiles', 'administration_head']}


@pytest.fixture
def correction(usage, app):
    head, clients, accounts, sid, head_account = usage
    old = create(clients[0], sid, AT).json['data']['registration']
    assert end(clients[0], old['id']).status_code == 200
    own = create(clients[0], sid).json['data']['registration']
    assert update(clients[0], own['id'], dict(AT, expected_version=1, change_note='真实更新的计划')).status_code == 200
    assert create(clients[1], sid).status_code == 201
    other = new_server(head, dict(name='其他完整名称', description='其他服务器保持')).json['data']['server']
    return head, clients, accounts, sid, other, old, own, head_account


def test_correct_original_same_name_description_member_reads_all_rows_kept(correction, app, monkeypatch):
    head, clients, _, sid, _, _, _, _ = correction
    before = business(app)
    monkeypatch.setattr(service, 'now_ms', lambda: 1900000000123)
    saved = patch(head, sid, dict(name=' \u0085修正 A  B\u3000', description='<script>识别</script>\n完整说明', expected_version=1))
    assert saved.status_code == 200 and saved.json['code'] == 'SERVER_CORRECTED'
    row = saved.json['data']['server']
    assert row['id'] == sid and row['name'] == '修正 A  B' and row['version'] == 2
    assert row['updated_at'] == service.iso(1900000000123) and row['enabled'] is True
    after = business(app)
    for table in ['registrations', 'verified_profiles', 'administration_head']: assert before[table] == after[table]
    assert len(after['servers']) == len(before['servers']) == 2 and after['servers'][1] == before['servers'][1]
    for key in ['id', 'enabled', 'created_by', 'created_at']: assert after['servers'][0][key] == before['servers'][0][key]
    for actor in [head, clients[0], clients[1]]:
        detail = actor.get(f'/api/servers/{sid}')
        assert detail.status_code == 200 and detail.json['data']['server'] == row
        assert actor.get('/api/servers').json['data']['servers'][0] == row
        assert detail.headers['Cache-Control'] == 'no-store'
    assert read(head, sid).json['data']['server'] == row and business(app) == after
    # 本项原名仅改/清空说明正常，不误报为另一项占用。
    assert patch(head, sid, dict(name=row['name'], description='', expected_version=2)).status_code == 200
    assert rows(app) == before['registrations']
    print('CORRECTION AC01/04/05 原S资料/version/time正确，仅本项许可字段变动，所有登记整行保持；GET无业务写入。')


@pytest.mark.parametrize('name', ['', ' \u3000\u0085\t', None, 1, [], {}])
def test_blank_and_non_text_name_no_write(correction, app, name):
    before = business(app)
    result = patch(correction[0], correction[3], dict(name=name, expected_version=1))
    assert result.status_code == 422 and result.json['field_errors']['name']
    assert business(app) == before


@pytest.mark.parametrize('payload', [{}, [], 'wrong', {'name':'X'}, {'name':'X','expected_version':True},
    {'name':'X','expected_version':0}, {'name':'X','expected_version':-1}, {'name':'X','expected_version':'1'},
    {'name':'X','expected_version':None}, {'name':'X','expected_version':1.0},
    {'name':'X','description':None,'expected_version':1}, {'name':'X','unexpected':'x','expected_version':1}])
def test_invalid_payload_or_version_no_write(correction, app, payload):
    before = business(app)
    assert patch(correction[0], correction[3], payload).status_code == 422
    assert business(app) == before


@pytest.mark.parametrize('field', ['id','server_id','enabled','account_id','role','registrations','ended_at','end_kind','end_reason','ended_by'])
def test_disallowed_fields_never_change_id_state_or_records(correction, app, field):
    before = business(app)
    result = patch(correction[0], correction[3], dict(name='X', expected_version=1) | {field: 2})
    assert result.status_code == 403 and not result.json.get('data') and business(app) == before


def test_exact_names_disabled_name_uniqueness_and_long_strings(correction, app):
    head, _, _, sid, other, *_ = correction
    for disabled in [False, True]:
        if disabled:
            with opened(app.config['DATABASE_PATH']) as db: db.execute('UPDATE servers SET enabled=0 WHERE id=?',(other['id'],))
        before = business(app)
        result = patch(head, sid, dict(name=' \u0085'+other['name']+'\u001c', expected_version=1))
        assert result.status_code == 409 and result.json['code'] == 'SERVER_NAME_EXISTS' and business(app) == before
    version=1
    for name in ['Case  Name', 'case  Name', 'Case Name', '\ufeffCase Name\ufeff', '<script>x</script>'+'完整名称'*200]:
        result=patch(head,sid,dict(name=name,description='说明\n'*300,expected_version=version))
        assert result.status_code==200 and result.json['data']['server']['name']==name
        assert result.json['data']['server']['description']=='说明\n'*300
        version+=1
    print('CORRECTION AC02/03 精确大小写/内部空白/BOM/长文本保持；停用占名仅隔离前置。')


def test_current_admin_and_head_positive_member_cannot_manage(correction,app):
    head,clients,accounts,sid,*_=correction
    assert clients[1].get('/api/servers').status_code==200
    for path in ['/api/management/servers',f'/api/management/servers/{sid}']:
        assert clients[1].get(path).status_code==403
    assert patch(clients[1],sid).status_code==403
    with opened(app.config['DATABASE_PATH']) as db:
        db.execute("UPDATE accounts SET management_role='admin' WHERE id=?",(accounts[0]['id'],))
    assert read(clients[0],sid).status_code==200
    assert clients[0].get('/api/management/servers').status_code==200
    assert patch(clients[0],sid).status_code==200
    assert read(head,sid).json['data']['server']['version']==2


@pytest.mark.parametrize('identity', ['anonymous','none','pending','rejected','revoked','reset','member'])
def test_new_management_nfr1_and_shared_real_content_positive_control(correction,app,identity):
    head,clients,accounts,sid,*_=correction
    assert clients[1].get(f'/api/servers/{sid}').json['data']['plans']
    actor,status=clients[1],403
    if identity=='anonymous': actor,status=app.test_client(),401
    elif identity=='none':
        actor=app.test_client();register(app,actor,login_name='Correction_None',email='correction-none@example.org');login(actor,'Correction_None')
    elif identity in ['pending','rejected']:
        actor=clients[2]
        if identity=='rejected': assert review(head,accounts[2]['id'],'rejected',reason='虚构未过').status_code==200
    elif identity=='revoked': assert revoke(head,accounts[1]['id']).status_code==200
    elif identity=='reset':
        from test_password_reset import grant,complete
        reset=app.test_client();_,_,cap=grant(app,reset,accounts[1]['email']);assert complete(reset,cap).status_code==200
        status=401
    with actor.session_transaction() as cookie: cookie['role']='head'
    before=business(app)
    for response in [actor.get('/api/management/servers'),read(actor,sid),read(actor,99999),
                     patch(actor,sid),patch(actor,sid,dict(name='X',expected_version=1,role='head',account_id=1))]:
        assert response.status_code==status and not response.json.get('data')
        assert response.headers['Cache-Control']=='no-store'
        assert all(marker not in response.text for marker in ['虚构登记服务器','真实更新的计划','Platform14','apply14-','虚构申请组'])
    if identity!='member':
        for path in ['/api/servers',f'/api/servers/{sid}','/api/platform-accounts/lookup?platform_account=Platform14_0']:
            r=actor.get(path);assert r.status_code==status and not r.json.get('data')
    assert business(app)==before
    print('CORRECTION NFR1',identity,'新管理GET/PATCH及适用共享入口零泄露；active真实内容正向对照。')


def test_csrf_missing_wrong_query_and_bad_target(correction,app):
    head,_,_,sid,*_=correction;before=business(app)
    assert patch(head,sid,csrf=False).json['code']=='CSRF_INVALID'
    assert head.patch(f'/api/management/servers/{sid}',json={},headers={'X-CSRFToken':'wrong'}).json['code']=='CSRF_INVALID'
    assert patch(head,sid,query='?enabled=0').status_code==422
    assert head.get(f'/api/management/servers/{sid}?role=head').status_code==422
    for target in ['0','-1','1.5','bad','9223372036854775808','9'*100]:
        assert patch(head,target).status_code==read(head,target).status_code==422
    assert patch(head,99999).status_code==404
    assert business(app)==before


def test_old_page_version_first_and_refresh_manual_save(correction,app):
    head,_,_,sid,*_=correction
    second=app.test_client();assert login(second,'Review_主管').status_code==200
    original=read(head,sid).json['data']['server']
    assert read(second,sid).json['data']['server']==original
    assert patch(head,sid).status_code==200
    before=business(app)
    r=patch(second,sid,dict(name='',expected_version=1))
    assert r.status_code==409 and r.json['code']=='VERSION_CONFLICT' and business(app)==before
    fresh=read(second,sid).json['data']['server']
    assert patch(second,sid,dict(name='手动刷新后修正',expected_version=fresh['version'])).status_code==200


def test_fault_after_write_full_rollback_busy_and_constraint_classification(correction,app,monkeypatch):
    head,_,_,sid,*_=correction;before=business(app);original=data.correct
    def fault(*args): original(*args);raise RuntimeError('fictional fault before commit')
    monkeypatch.setattr(data,'correct',fault)
    assert patch(head,sid).status_code==500 and business(app)==before
    monkeypatch.setattr(data,'correct',original)
    app.config['DB_BUSY_TIMEOUT_MS']=10
    with opened(app.config['DATABASE_PATH']) as db,transaction(db):
        r=patch(head,sid);assert r.status_code==503 and r.json['code']=='DATABASE_BUSY'
    assert business(app)==before
    assert patch(head,sid).status_code==200
    # 唯一兜底被触发时与CHECK异常不能混为一谈。
    fresh=business(app)
    def other_unique(*args):
        error=sqlite3.IntegrityError('UNIQUE constraint failed: other.field');error.sqlite_errorname='SQLITE_CONSTRAINT_UNIQUE';raise error
    monkeypatch.setattr(data,'correct',other_unique)
    r=patch(head,sid,dict(name='其他修正',expected_version=2));assert r.status_code==500 and business(app)==fresh
    print('CORRECTION AC10 写后异常共同回滚；BUSY独立503且无写入；其他约束不误报重名。')

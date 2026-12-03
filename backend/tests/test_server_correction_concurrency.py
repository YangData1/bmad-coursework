"""2.6同文件库独立请求/连接、实际取锁次序及第三连接核对。"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from threading import Barrier, Event, get_ident
import json
import time
import pytest
from app.data.database import opened, transaction
from app.services import servers as service, usage_registrations as usage_service
from test_auth import login
from test_membership_review import setup
from test_usage_registrations import usage, post as create
from test_update_registrations import update, AT
from test_end_registrations import end
from test_servers import post as new_server
from test_server_correction import correction, patch, read, business


def overlap(monkeypatch, actions, modules, first=0):
    barrier=Barrier(2);held=Event();waiting=Event();trace=[];connections=[]
    def wrapper(index):
        @contextmanager
        def ordered(db,**kwargs):
            connections.append(db)
            def traced(sql):
                if sql in ['BEGIN IMMEDIATE','COMMIT','ROLLBACK']:
                    trace.append(dict(index=index,connection=id(db),thread=get_ident(),sql=sql,ns=time.monotonic_ns()))
                    if index!=first and sql=='BEGIN IMMEDIATE':waiting.set()
            db.set_trace_callback(traced)
            barrier.wait(10)
            if index!=first:assert held.wait(10)
            with transaction(db,**kwargs):
                yield db
                if index==first:held.set();assert waiting.wait(10)
        return ordered
    # 同模块的两次请求按线程局部动作标签分配事务。
    from threading import local
    marker=local()
    @contextmanager
    def routed(db,**kwargs):
        with wrapper(marker.index)(db,**kwargs):yield db
    for module in set(modules):monkeypatch.setattr(module,'transaction',routed)
    def run(index):marker.index=index;return actions[index]()
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures=[pool.submit(run,index) for index in [0,1]]
        results=[future.result(20) for future in futures]
    assert len(connections)==2 and len({id(c) for c in connections})==2
    assert len({row['thread'] for row in trace})==2
    begins=[r for r in trace if r['sql']=='BEGIN IMMEDIATE']
    commits=[r for r in trace if r['sql']=='COMMIT']
    assert len(begins)==2 and commits and begins[1]['ns']<commits[0]['ns']
    for connection in connections:
        with pytest.raises(Exception):connection.execute('SELECT 1')
    return results,trace,[id(c) for c in connections]


@pytest.mark.parametrize('kind',['old-pages','rename-rename','rename-create'])
@pytest.mark.parametrize('first',[0,1])
def test_unique_and_old_pages_actual_requests_two_orders(correction,app,monkeypatch,kind,first):
    head,_,_,sid,other,*_=correction
    second=app.test_client();assert login(second,'Review_主管').status_code==200
    before=business(app)
    body=dict(name='同一新完整名称',description='胜者说明',expected_version=1)
    actions=[lambda:patch(head,sid,body), lambda:patch(second, sid if kind=='old-pages' else other['id'],body)]
    if kind=='rename-create':actions[1]=lambda:new_server(second,dict(name=body['name'],description='新增说明'))
    responses,trace,connections=overlap(monkeypatch,actions,[service,service],first)
    assert sorted(r.status_code for r in responses)==([201,409] if kind=='rename-create' and first==1 else [200,409])
    loser=responses[1-first]
    assert loser.json['code']==('VERSION_CONFLICT' if kind=='old-pages' else 'SERVER_NAME_EXISTS')
    after=business(app)
    assert after['registrations']==before['registrations'] and after['administration_head']==before['administration_head']
    with opened(app.config['DATABASE_PATH']) as third:
        assert id(third) not in connections
        winners=[dict(r) for r in third.execute('SELECT * FROM servers WHERE name=?',(body['name'],))]
        assert len(winners)==1
    if kind=='rename-create' and first==1:
        assert len(after['servers'])==len(before['servers'])+1 and after['servers'][:2]==before['servers']
    else:
        assert len(after['servers'])==len(before['servers'])
        unchanged=other['id'] if kind=='old-pages' or first==0 else sid
        assert next(r for r in after['servers'] if r['id']==unchanged)==next(r for r in before['servers'] if r['id']==unchanged)
    print('CORRECTION_CONCURRENCY '+json.dumps(dict(kind=kind,first=first,codes=[r.json['code'] for r in responses],trace=trace,servers=after['servers'],third_checked=True),ensure_ascii=False))


@pytest.mark.parametrize('member_action',['create','update','end'])
@pytest.mark.parametrize('first',[0,1])
def test_correction_registration_interleaving_both_orders(correction,app,monkeypatch,member_action,first):
    head,clients,_,sid,_,old,own,_=correction
    if member_action=='create':assert end(clients[0],own['id']).status_code==200
    before=business(app)
    def member():
        if member_action=='create':return create(clients[0],sid,AT)
        if member_action=='update':return update(clients[0],own['id'],dict(AT,expected_version=2,change_note='并发本人计划'))
        return end(clients[0],own['id'])
    responses,trace,connections=overlap(monkeypatch,[lambda:patch(head,sid),member],[service,usage_service],first)
    assert responses[0].status_code==200 and responses[1].status_code==(201 if member_action=='create' else 200)
    after=business(app);saved=responses[1].json['data']['registration']
    assert saved['server_id']==sid
    assert after['servers'][0]['name']=='修正 A  B' and after['servers'][0]['version']==2
    assert after['servers'][1]==before['servers'][1] and after['registrations'][0]==before['registrations'][0]
    original_others=[r for r in before['registrations'] if r['id']!=own['id']]
    for original in original_others:assert next(r for r in after['registrations'] if r['id']==original['id'])==original
    if member_action=='create':assert saved['id']!=own['id'] and saved['version']==1
    elif member_action=='update':assert saved['id']==own['id'] and saved['version']==3
    else:assert saved['id']==own['id'] and saved['end_kind']=='self'
    monkeypatch.setattr(usage_service,'transaction',transaction)
    result=clients[1].get(f'/api/servers/{sid}').json['data']
    assert result['server']['name']=='修正 A  B'
    assert old['id'] not in [r['id'] for r in result['plans']]
    print('CORRECTION_USAGE '+json.dumps(dict(action=member_action,first=first,trace=trace,third_checked=True,registration=saved),ensure_ascii=False))


@pytest.mark.parametrize('change',['demote','reset','version'])
def test_waiting_lock_rechecks_management_auth_and_version(correction,app,monkeypatch,change):
    head,clients,accounts,sid,*_=correction
    admin=clients[0]
    with opened(app.config['DATABASE_PATH']) as db:db.execute("UPDATE accounts SET management_role='admin' WHERE id=?",(accounts[0]['id'],))
    entered=Event();original=service.get_db
    def traced():
        db=original();db.set_trace_callback(lambda sql:entered.set() if sql=='BEGIN IMMEDIATE' else None);return db
    monkeypatch.setattr(service,'get_db',traced)
    before=business(app)
    with ThreadPoolExecutor(max_workers=1) as pool:
        if change=='reset':
            # 请求已到服务但尚未取锁；真实1.9流程先提交，不能用夹具冒充密码找回。
            release=Event()
            def queued():
                db=original();entered.set();assert release.wait(10);return db
            monkeypatch.setattr(service,'get_db',queued)
            pending=pool.submit(patch,admin,sid)
            try:
                assert entered.wait(5)
                from test_password_reset import grant,complete
                reset=app.test_client();_,_,cap=grant(app,reset,accounts[0]['email']);assert complete(reset,cap).status_code==200
            finally:release.set()
            response=pending.result(15)
        else:
            with opened(app.config['DATABASE_PATH']) as blocker,transaction(blocker):
                pending=pool.submit(patch,admin,sid);assert entered.wait(5)
                if change=='demote':blocker.execute("UPDATE accounts SET management_role='member',demotion_seq=demotion_seq+1 WHERE id=?",(accounts[0]['id'],))
                else:blocker.execute('UPDATE servers SET version=version+1 WHERE id=?',(sid,))
            response=pending.result(15)
    assert response.json['code']==dict(demote='FORBIDDEN',reset='SESSION_RESET',version='VERSION_CONFLICT')[change]
    after=business(app)
    assert after['registrations']==before['registrations']
    if change!='version':assert after==before
    else:
        before['servers'][0]['version']+=1;assert after==before
    print('CORRECTION_WAIT',change,response.json['code'],'拒绝后无本次写入；角色/版本变化仅隔离前置，reset真实API。')

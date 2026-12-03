"""真实更新/结束两序、同版本竞争和等待授权；同文件库独立请求/连接及第三连接。"""
from concurrent.futures import ThreadPoolExecutor
from threading import Event, get_ident
import json
import time
import pytest
from app.data.database import opened, transaction
from app.data import usage_registrations as data
from app.services import usage_registrations as service
from test_auth import login
from test_membership_review import setup
from test_membership_revocation import revoke
from test_password_reset import grant, complete
from test_usage_registrations import usage, post, rows
from test_end_registrations import end
from test_update_registrations import update, AT, EARLY, UNKNOWN


@pytest.mark.parametrize('first',['update','end','update-update'])
def test_actual_controlled_update_end_and_two_old_pages(usage,app,monkeypatch,first):
    owner,sid=usage[1][0],usage[3]
    r=post(owner,sid,AT).json['data']['registration'];other=post(usage[1][1],sid).json['data']['registration']
    second=app.test_client();assert login(second,usage[2][0]['login_name']).status_code==200
    held,release,waiting=Event(),Event(),Event();trace=[];connections=[]
    original_get,original_update,original_end=service.get_db,data.update_plan,data.end_self
    def get_db():
        db=original_get();connections.append(db)
        def traced(sql):
            if sql in ['BEGIN IMMEDIATE','COMMIT','ROLLBACK']:
                trace.append(dict(connection=id(db),thread=get_ident(),sql=sql,ns=time.monotonic_ns()))
                if held.is_set() and sql=='BEGIN IMMEDIATE':waiting.set()
        db.set_trace_callback(traced);return db
    def pause():held.set();assert release.wait(10)
    def saving(*args):
        value=original_update(*args)
        if first!='end':pause()
        return value
    def ending(*args):
        value=original_end(*args)
        if first=='end':pause()
        return value
    monkeypatch.setattr(service,'get_db',get_db);monkeypatch.setattr(data,'update_plan',saving);monkeypatch.setattr(data,'end_self',ending)
    before=rows(app)
    with ThreadPoolExecutor(max_workers=2) as pool:
        a=pool.submit(end,owner,r['id']) if first=='end' else pool.submit(update,owner,r['id'],dict(EARLY,expected_version=1,change_note='先成功计划'))
        try:
            assert held.wait(5)
            if first=='update':b=pool.submit(end,second,r['id'])
            else:b=pool.submit(update,second,r['id'],dict(AT,expected_end_at='2090-01-02T19:00+08:00',expected_version=1,change_note=''))
            assert waiting.wait(5)
        finally:release.set()
        responses=[a.result(15),b.result(15)]
    codes=[v.json['code'] for v in responses]
    assert codes==({'update':['REGISTRATION_UPDATED','REGISTRATION_ENDED'],'end':['REGISTRATION_ENDED','REGISTRATION_ENDED'],
                    'update-update':['REGISTRATION_UPDATED','VERSION_CONFLICT']}[first])
    assert len({id(c) for c in connections})==2 and len({t['thread'] for t in trace})==2
    with opened(app.config['DATABASE_PATH']) as third:
        assert id(third) not in {id(c) for c in connections}
        stored=[dict(row) for row in third.execute('SELECT * FROM registrations ORDER BY id')]
        assert not third.execute('PRAGMA foreign_key_check').fetchall()
    assert stored[1]==before[1] and stored[1]['id']==other['id']
    row=stored[0]
    for k in ['id','account_id','server_id','created_at']:assert row[k]==before[0][k]
    if first=='update-update':
        assert row['version']==2 and row['ended_at'] is None and row['change_note']=='先成功计划'
        assert row['updated_at']==int(service.datetime.fromisoformat(responses[0].json['data']['registration']['updated_at']).timestamp()*1000)
    else:
        assert row['end_kind']=='self' and row['end_reason']=='本人结束' and row['ended_by']==usage[2][0]['id']
        assert row['version']==(3 if first=='update' else 2)
        assert row['change_note']==('先成功计划' if first=='update' else '')
        assert [p['id'] for p in usage[1][1].get(f'/api/servers/{sid}').json['data']['plans']]==[other['id']]
    print('UPDATE_ORDER '+json.dumps(dict(first=first,codes=codes,trace=trace,third_connection_rows=stored),ensure_ascii=False))


@pytest.mark.parametrize('change',['revoke','reset','disabled'])
def test_waiting_rechecks_actual_identity_and_enabled(usage,app,monkeypatch,change):
    head,clients,accounts,sid,_=usage;owner=clients[0];rid=post(owner,sid,AT).json['data']['registration']['id']
    entered,release=Event(),Event();original=service.get_db
    def waiting():
        db=original();entered.set();assert release.wait(10);return db
    monkeypatch.setattr(service,'get_db',waiting);before=rows(app)
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending=pool.submit(update,owner,rid)
        try:
            assert entered.wait(5)
            if change=='revoke':assert revoke(head,accounts[0]['id']).status_code==200
            elif change=='reset':
                reset=app.test_client();_,_,capability=grant(app,reset,accounts[0]['email']);assert complete(reset,capability).status_code==200
            else:
                with opened(app.config['DATABASE_PATH']) as db:db.execute('UPDATE servers SET enabled=0 WHERE id=?',(sid,))
        finally:release.set()
        response=pending.result(15)
    assert response.status_code==({'revoke':403,'reset':401,'disabled':409}[change]) and rows(app)==before
    print('UPDATE_WAIT',change,response.json['code'],'第三连接原行不变；disabled仅隔离前置')


def test_legal_update_before_real_revoke_kept_and_time_after_lock(usage,app,monkeypatch):
    head,clients,accounts,sid,_=usage;owner=clients[0];rid=post(owner,sid).json['data']['registration']['id']
    assert update(owner,rid,dict(AT,expected_version=1,change_note='合法先提交')).status_code==200
    frozen=rows(app);assert revoke(head,accounts[0]['id']).status_code==200 and rows(app)==frozen
    # 另一有效成员的新具体时间在等待写锁期间到期。
    owner=clients[1];rid=post(owner,sid).json['data']['registration']['id'];before=rows(app)
    clock=[1800000000000];monkeypatch.setattr(service,'now_ms',lambda:clock[0])
    waiting=Event();original=service.get_db
    def traced():
        db=original();db.set_trace_callback(lambda sql:waiting.set() if sql=='BEGIN IMMEDIATE' else None);return db
    monkeypatch.setattr(service,'get_db',traced)
    with ThreadPoolExecutor(max_workers=1) as pool:
        with opened(app.config['DATABASE_PATH']) as blocker,transaction(blocker):
            pending=pool.submit(update,owner,rid,dict(AT,expected_end_at=service.iso(clock[0]+1000),expected_version=1))
            assert waiting.wait(5);clock[0]+=1000
        response=pending.result(15)
    assert response.status_code==422 and rows(app)==before
    print('UPDATE_TIME_WAIT 取锁后恰到新预计拒绝且原行保持；合法更新先于撤销的内容保留')

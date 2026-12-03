"""2.7同文件真实重叠请求、独立取锁/提交、第三连接与只读快照。"""
from concurrent.futures import ThreadPoolExecutor
from threading import Event
import json
import pytest
from app.data.database import opened, transaction
from app.services import servers as service, usage_registrations as usage_service, membership_revocation
from app.data import usage_registrations as usage_data
from test_auth import login
from test_membership_review import setup
from test_usage_registrations import usage, post as create
from test_update_registrations import update, AT
from test_end_registrations import end
from test_membership_revocation import revoke
from test_server_correction import correction, patch
from test_server_correction_concurrency import overlap
from test_server_disabling import disabling, disable, read, snapshot


@pytest.mark.parametrize('kind',['create','update','end','correct','revoke','disable'])
@pytest.mark.parametrize('first',[0,1])
def test_actual_two_connections_both_commit_orders(disabling,app,monkeypatch,kind,first):
    head,clients,accounts,sid,other,old,own,actor=disabling
    second=app.test_client();assert login(second,'Review_主管').status_code==200
    if kind=='create':assert end(clients[0],own['id']).status_code==200
    before=snapshot(app)
    other_module=usage_service
    if kind=='create':action=lambda:create(clients[0],sid,AT)
    elif kind=='update':action=lambda:update(clients[0],own['id'],dict(AT,expected_version=2,change_note='真实并发最新说明'))
    elif kind=='end':action=lambda:end(clients[0],own['id'])
    elif kind=='correct':action=lambda:patch(second,sid);other_module=service
    elif kind=='revoke':action=lambda:revoke(second,accounts[0]['id']);other_module=membership_revocation
    else:action=lambda:disable(second,sid);other_module=service
    responses,trace,connections=overlap(monkeypatch,[lambda:disable(head,sid),action],[service,other_module],first)
    monkeypatch.setattr(service,'transaction',transaction)
    monkeypatch.setattr(usage_service,'transaction',transaction)
    if kind=='correct' and first==1:
        assert responses[0].json['code']=='VERSION_CONFLICT' and responses[1].status_code==200
        current=read(head,sid).json['data']['server'];assert current['version']==2 and current['enabled']
        assert disable(head,sid,{'expected_version':2}).status_code==200
    else:assert responses[0].status_code==200
    after=snapshot(app)
    assert after['servers'][0]['enabled']==0 and after['servers'][1]==before['servers'][1]
    assert not [r for r in after['registrations'] if r['server_id']==sid and r['ended_at'] is None]
    assert after['registrations'][0]==before['registrations'][0]
    unchanged_other=[r for r in before['registrations'] if r['server_id']==other['id']]
    assert [r for r in after['registrations'] if r['server_id']==other['id']]==unchanged_other
    if kind=='create':
        assert responses[1].status_code==(201 if first==1 else 409)
        if first==1:
            row=after['registrations'][-1];assert row['id']==responses[1].json['data']['registration']['id'] and row['end_kind']=='server_disabled'
        else:assert responses[1].json['code']=='SERVER_DISABLED' and len(after['registrations'])==len(before['registrations'])
    elif kind=='update':
        row=next(r for r in after['registrations'] if r['id']==own['id'])
        assert responses[1].status_code==(200 if first==1 else 409)
        assert row['version']==(4 if first==1 else 3)
        assert row['change_note']==('真实并发最新说明' if first==1 else next(r for r in before['registrations'] if r['id']==own['id'])['change_note'])
    elif kind=='end':
        row=next(r for r in after['registrations'] if r['id']==own['id'])
        assert row['end_kind']==('self' if first==1 else 'server_disabled')
        assert responses[1].json['code']==('REGISTRATION_ENDED' if first==1 else 'ALREADY_ENDED')
        assert row['ended_by']==(accounts[0]['id'] if first==1 else actor['id'])
    elif kind=='correct':
        assert responses[1].status_code==(200 if first==1 else 409)
        if first==0:
            frozen=after['registrations'];assert patch(head,sid,dict(name='停用后修正',expected_version=2)).status_code==200
            assert snapshot(app)['registrations']==frozen and not read(head,sid).json['data']['server']['enabled']
    elif kind=='revoke':
        assert responses[1].status_code==200
        assert next(a for a in after['accounts'] if a['id']==accounts[0]['id'])['membership_status']=='revoked'
        assert clients[2].get(f'/api/servers/{sid}').status_code==403
        lookup=head.get('/api/platform-accounts/lookup?platform_account=Platform14_0')
        assert lookup.status_code==200 and accounts[0]['email'] in json.dumps(lookup.json)
    else:
        assert sorted(r.json['code'] for r in responses)==['ALREADY_DISABLED','SERVER_DISABLED']
        assert after['servers'][0]['version']==2
        for a,b in zip(before['registrations'],after['registrations']):assert b['version']==a['version']+(a['ended_at'] is None and a['server_id']==sid)
    with opened(app.config['DATABASE_PATH']) as third:
        assert id(third) not in connections
        assert third.execute('SELECT count(*) FROM registrations WHERE server_id=? AND ended_at IS NULL',(sid,)).fetchone()[0]==0
    print('DISABLE_CONCURRENCY '+json.dumps(dict(kind=kind,first=first,trace=trace,codes=[r.json['code'] for r in responses],third_checked=True,servers=after['servers'],registrations=after['registrations']),ensure_ascii=False))


@pytest.mark.parametrize('change',['demote','reset','version'])
def test_waiting_operation_rechecks_current_management_and_version(disabling,app,monkeypatch,change):
    head,clients,accounts,sid,*_=disabling;admin=clients[0]
    # 史诗3尚未交付：仅权限前置，不冒称真实任命/降级链。
    with opened(app.config['DATABASE_PATH']) as db:db.execute("UPDATE accounts SET management_role='admin' WHERE id=?",(accounts[0]['id'],))
    original=service.get_db;entered=Event();release=Event()
    def queued():
        db=original();entered.set();assert release.wait(10);return db
    monkeypatch.setattr(service,'get_db',queued)
    before=snapshot(app)
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending=pool.submit(disable,admin,sid);assert entered.wait(5)
        try:
            if change=='reset':
                from test_password_reset import grant,complete
                reset=app.test_client();_,_,cap=grant(app,reset,accounts[0]['email']);assert complete(reset,cap).status_code==200
            else:
                with opened(app.config['DATABASE_PATH']) as db,transaction(db):
                    if change=='demote':db.execute("UPDATE accounts SET management_role='member',demotion_seq=demotion_seq+1 WHERE id=?",(accounts[0]['id'],))
                    else:db.execute('UPDATE servers SET version=version+1 WHERE id=?',(sid,))
        finally:release.set()
        response=pending.result(15)
    assert response.json['code']==dict(demote='FORBIDDEN',reset='SESSION_RESET',version='VERSION_CONFLICT')[change]
    assert snapshot(app)['registrations']==before['registrations']


def test_successful_read_snapshot_never_half_closed(disabling,app,monkeypatch):
    head,_,_,sid,*_=disabling;paused=Event();release=Event();original=usage_data.close_for_disabled_server
    observer=app.test_client();assert login(observer,'Review_主管').status_code==200
    def held(db,*args):
        paused.set();assert release.wait(10);return original(db,*args)
    monkeypatch.setattr(usage_data,'close_for_disabled_server',held)
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending=pool.submit(disable,head,sid);assert paused.wait(5)
        try:
            current=read(observer,sid).json['data']
            assert current['server']['enabled'] is True and current['open_count']==3
        finally:release.set()
        assert pending.result(15).status_code==200
    current=read(head,sid).json['data'];assert not current['server']['enabled'] and current['open_count']==0
    print('DISABLE_SNAPSHOT 独立读请求只见共同提交前或后，不见半关闭。')

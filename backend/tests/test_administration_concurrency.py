"""真实重叠任命/撤销请求，锁等待及隔离角色/head周期防护；不实现3.2/3.3。"""
from concurrent.futures import ThreadPoolExecutor
from threading import Event
import json
import pytest
from app.data.database import opened, transaction
from app.services import administration as service, membership_revocation
from test_auth import login
from test_membership_review import setup, post as review
from test_usage_registrations import usage
from test_membership_revocation import revoke
from test_server_disabling import snapshot
from test_server_correction_concurrency import overlap
from test_administration import PATH, appoint, payload


@pytest.mark.parametrize('kind',['same','different','revoke'])
@pytest.mark.parametrize('first',[0,1])
def test_real_overlapping_requests_both_orders(usage,app,monkeypatch,kind,first):
    head,clients,accounts,*_=usage;a,b=[x['id'] for x in accounts[:2]]
    second=app.test_client();assert login(second,'Review_主管').status_code==200
    body=payload(head,a);other=payload(head,b);before=snapshot(app)
    action=lambda:revoke(second,a) if kind=='revoke' else appoint(second,a if kind=='same' else b,body if kind=='same' else other)
    results,trace,connections=overlap(monkeypatch,[lambda:appoint(head,a,body),action],
        [service,membership_revocation if kind=='revoke' else service],first)
    monkeypatch.setattr(service,'transaction',transaction)
    after=snapshot(app);assert after['administration_head']==before['administration_head']
    if kind=='same':assert sorted(r.status_code for r in results)==[200,409]
    elif kind=='different':assert [r.status_code for r in results]==[200,200]
    else:
        assert [r.status_code for r in results]==([200,403] if first==0 else [409,200])
    with opened(app.config['DATABASE_PATH']) as third:
        assert id(third) not in connections
        t=third.execute('SELECT * FROM accounts WHERE id=?',(a,)).fetchone()
        assert (t['membership_status'],t['management_role'])==(('revoked','member') if kind=='revoke' and first==1 else ('active','admin'))
        assert not third.execute('PRAGMA foreign_key_check').fetchall()
    print('APPOINT_CONCURRENCY '+json.dumps(dict(kind=kind,first=first,codes=[r.json['code'] for r in results],trace=trace,third_checked=True),ensure_ascii=False))


@pytest.mark.parametrize('change',['reset','head','head_cycle','demotion_cycle','revocation_cycle'])
def test_waiting_rechecks_snapshot_and_real_password_reset(usage,app,monkeypatch,change):
    from test_password_reset import grant, complete
    head,_,accounts,_,actor=usage;target=accounts[0]['id'];body=payload(head,target)
    # 归属与降级周期仅隔离合法状态前置，不算正式交接/降级业务。
    entered,release=Event(),Event();original=service.get_db
    def queued():
        db=original();entered.set();assert release.wait(10);return db
    monkeypatch.setattr(service,'get_db',queued)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future=pool.submit(appoint,head,target,body);assert entered.wait(5)
        try:
            if change=='reset':
                reset=app.test_client();_,_,cap=grant(app,reset,'head14@example.org');assert complete(reset,cap).status_code==200
            else:
                with opened(app.config['DATABASE_PATH']) as db,transaction(db):
                    if change.startswith('head'):
                        db.execute("UPDATE accounts SET management_role='admin' WHERE id=?",(accounts[1]['id'],))
                        db.execute('UPDATE administration_head SET account_id=?,version=version+1',(accounts[1]['id'],))
                        if change=='head_cycle':db.execute('UPDATE administration_head SET account_id=?,version=version+1',(actor['id'],))
                    elif change=='demotion_cycle':
                        db.execute("UPDATE accounts SET management_role='admin' WHERE id=?",(target,))
                        db.execute("UPDATE accounts SET management_role='member',demotion_seq=demotion_seq+1 WHERE id=?",(target,))
                    else:db.execute('UPDATE accounts SET revocation_seq=revocation_seq+1 WHERE id=?',(target,))
            before=snapshot(app)
        finally:release.set()
        result=future.result(15)
    assert result.json['code']==dict(reset='SESSION_RESET',head='FORBIDDEN',head_cycle='HEAD_VERSION_CONFLICT',demotion_cycle='TARGET_STATE_CONFLICT',revocation_cycle='TARGET_STATE_CONFLICT')[change]
    assert snapshot(app)==before


def test_committed_appointment_not_undone_by_later_real_password_reset(usage,app):
    from test_password_reset import grant,complete
    head,_,accounts,*_=usage
    assert appoint(head,accounts[0]['id']).status_code==200
    reset=app.test_client();_,_,cap=grant(app,reset,'head14@example.org');assert complete(reset,cap).status_code==200
    assert head.get(PATH).status_code==401
    assert snapshot(app)['accounts'][1]['management_role']=='admin'


@pytest.mark.parametrize('first',[0,1])
def test_real_reset_and_appointment_overlap_at_write_lock(usage,app,monkeypatch,first):
    from app.services import password_reset
    from test_password_reset import grant,complete
    head,_,accounts,*_=usage;target=accounts[0]['id'];body=payload(head,target)
    reset=app.test_client();_,_,cap=grant(app,reset,'head14@example.org')
    results,trace,connections=overlap(monkeypatch,[lambda:appoint(head,target,body),lambda:complete(reset,cap)],
                                      [service,password_reset],first)
    assert [r.status_code for r in results]==([200,200] if first==0 else [401,200])
    after=snapshot(app)
    assert after['accounts'][1]['management_role']==('admin' if first==0 else 'member')
    assert after['accounts'][0]['auth_version']==2
    print('APPOINT_REAL_RESET '+json.dumps(dict(first=first,trace=trace,codes=[r.json['code'] for r in results],third_checked=True)))

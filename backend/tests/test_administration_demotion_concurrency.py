"""真实任命/降级，与七类管理/三类本人写入的独立连接等待两序。"""
import json
from concurrent.futures import ThreadPoolExecutor
from threading import Event
import pytest
from app.data.database import transaction
from app.services import administration, servers, usage_registrations, membership_review, membership_revocation, member_profile
from test_membership_review import setup, post as review
from test_usage_registrations import usage, post as create
from test_auth import login
from test_administration import appoint
from test_administration_demotion import payload, demote
from test_server_disabling import snapshot, disable
from test_server_enabling import enable
from test_server_correction import patch
from test_servers import post as new_server
from test_membership_revocation import revoke
from test_member_profile import post as profile
from test_end_registrations import end
from test_update_registrations import update, AT
from test_server_correction_concurrency import overlap


@pytest.mark.parametrize('kind',['same','different'])
@pytest.mark.parametrize('first',[0,1])
def test_real_same_and_different_demotion_requests(usage,app,monkeypatch,kind,first):
    head,_,accounts,*_=usage;a,b=[x['id'] for x in accounts[:2]]
    assert appoint(head,a).status_code==200 and appoint(head,b).status_code==200
    second=app.test_client();assert login(second,'Review_主管').status_code==200
    pa,pb=payload(head,a),payload(head,b)
    before=snapshot(app)
    results,trace,connections=overlap(monkeypatch,[lambda:demote(head,a,pa),lambda:demote(second,a if kind=='same' else b,pa if kind=='same' else pb)],[administration,administration],first)
    after=snapshot(app)
    assert sorted(r.status_code for r in results)==([200,409] if kind=='same' else [200,200])
    assert after['administration_head']==before['administration_head'] and after['registrations']==before['registrations']
    for row in after['accounts']:
        if row['id']==a or kind=='different' and row['id']==b:assert row['management_role']=='member' and row['demotion_seq']==1
    print('DEMOTION_OVERLAP',json.dumps(dict(kind=kind,first=first,trace=trace,codes=[r.json['code'] for r in results],third_checked=True)))


@pytest.mark.parametrize('kind',['review','revoke','profile','new','correct','disable','enable','create','update','end'])
@pytest.mark.parametrize('first',[0,1])
def test_real_management_and_own_write_both_orders(usage,app,monkeypatch,kind,first):
    head,clients,accounts,sid,_=usage;own=clients[0];target=accounts[0]['id'];other=accounts[1]['id']
    assert appoint(head,target).status_code==200
    if kind in ['disable','update','end']:reg=create(own,sid).json['data']['registration']
    if kind=='enable':assert disable(head,sid).status_code==200
    action,module={
        'review':(lambda:review(own,accounts[2]['id']),membership_review),
        'revoke':(lambda:revoke(own,other),membership_revocation),
        'profile':(lambda:profile(own,other,'RealDemotion32','真实核对组32'),member_profile),
        'new':(lambda:new_server(own,{'name':'真实降级并发新增'}),servers),
        'correct':(lambda:patch(own,sid),servers),
        'disable':(lambda:disable(own,sid),servers),
        'enable':(lambda:enable(own,sid),servers),
        'create':(lambda:create(own,sid),usage_registrations),
        'update':(lambda:update(own,reg['id'],dict(AT,expected_version=1)),usage_registrations),
        'end':(lambda:end(own,reg['id']),usage_registrations),
    }[kind]
    body=payload(head,target);before=snapshot(app)
    results,trace,connections=overlap(monkeypatch,[action,lambda:demote(head,target,body)],[module,administration],first)
    assert results[1].status_code==200
    allowed=first==0 or kind in ['create','update','end']
    assert results[0].status_code==((201 if kind in ['new','create'] else 200) if allowed else 403)
    after=snapshot(app)
    if not allowed:
        for name in before:
            expected=[a|dict(management_role='member',demotion_seq=a['demotion_seq']+1) if a['id']==target else a for a in before[name]] if name=='accounts' else before[name]
            assert after[name]==expected,name
    if kind=='disable' and allowed:
        assert not after['servers'][0]['enabled']
        assert all(r['end_kind']=='server_disabled' for r in after['registrations'])
    if allowed:
        if kind=='review':assert next(a for a in after['accounts'] if a['id']==accounts[2]['id'])['membership_status']=='active'
        elif kind=='revoke':assert next(a for a in after['accounts'] if a['id']==other)['membership_status']=='revoked'
        elif kind=='profile':assert next(p for p in after['verified_profiles'] if p['account_id']==other)['platform_account']=='RealDemotion32'
        elif kind=='new':assert any(s['name']=='真实降级并发新增' for s in after['servers']) and len(after['servers'])==len(before['servers'])+1
        elif kind=='correct':assert after['servers'][0]['name']=='修正 A  B' and after['servers'][0]['version']==2
        elif kind=='enable':assert after['servers'][0]['enabled'] and after['registrations']==before['registrations']
        elif kind in ['create','update','end']:
            saved=results[0].json['data']['registration'];row=next(r for r in after['registrations'] if r['id']==saved['id'])
            assert row['account_id']==target and row['server_id']==sid
            if kind=='update':assert row['version']==2 and row['estimate_kind']=='at'
            if kind=='end':assert row['end_kind']=='self' and row['ended_at'] is not None
    assert after['administration_head']==before['administration_head']
    assert next(a for a in after['accounts'] if a['id']==target)['management_role']=='member'
    print('DEMOTION_WRITE_ORDER',json.dumps(dict(kind=kind,first=first,trace=trace,codes=[r.json['code'] for r in results],third_checked=True)))


@pytest.mark.parametrize('change',['reset_actor','target_cycle','target_revoke'])
def test_waiting_demote_rechecks_current_actor_and_target(usage,app,monkeypatch,change):
    from test_password_reset import grant,complete
    head,clients,accounts,*_=usage;target=accounts[0]['id'];assert appoint(head,target).status_code==200
    body=payload(head,target);entered,release=Event(),Event();original=administration.get_db
    def queued():
        db=original();entered.set();assert release.wait(15);return db
    monkeypatch.setattr(administration,'get_db',queued)
    second=app.test_client();assert login(second,'Review_主管').status_code==200
    with ThreadPoolExecutor(max_workers=1) as pool:
        future=pool.submit(demote,head,target,body);assert entered.wait(5)
        monkeypatch.setattr(administration,'get_db',original)
        try:
            if change=='reset_actor':
                reset=app.test_client();_,_,cap=grant(app,reset,'head14@example.org');assert complete(reset,cap).status_code==200
            else:
                assert demote(second,target).status_code==200
                if change=='target_cycle':assert appoint(second,target).status_code==200
                else:assert revoke(second,target).status_code==200
            before=snapshot(app)
        finally:release.set()
        result=future.result(20)
    assert result.status_code==(401 if change=='reset_actor' else 409) and snapshot(app)==before


def test_waiting_old_appointment_rejects_real_appointment_demotion_cycle(usage,app,monkeypatch):
    from test_administration import payload as appointment_payload
    head,_,accounts,*_=usage;target=accounts[0]['id'];body=appointment_payload(head,target)
    second=app.test_client();assert login(second,'Review_主管').status_code==200
    entered,release=Event(),Event();original=administration.get_db
    def queued():
        db=original();entered.set();assert release.wait(15);return db
    monkeypatch.setattr(administration,'get_db',queued)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future=pool.submit(appoint,head,target,body);assert entered.wait(5)
        monkeypatch.setattr(administration,'get_db',original)
        try:
            assert appoint(second,target).status_code==200 and demote(second,target).status_code==200
            before=snapshot(app)
        finally:release.set()
        result=future.result(20)
    assert result.status_code==409 and snapshot(app)==before

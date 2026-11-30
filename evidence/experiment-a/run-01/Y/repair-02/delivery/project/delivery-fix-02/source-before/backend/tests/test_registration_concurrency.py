"""同一个真实临时文件库、独立请求/连接、屏障和第三连接核对。"""

from concurrent.futures import ThreadPoolExecutor
import json
from threading import Barrier, Event, get_ident
import time

import pytest

from app.data.database import opened
from app.services import registration as service
from test_registration import DETAILS, binding, post, rows, start


@pytest.mark.parametrize('mode',['same_code','same_login'])
def test_two_independent_requests_one_winner(app,client,monkeypatch,mode):
    first,code=start(app,client)
    second,other_code=(first,code) if mode=='same_code' else start(app,client,email='other@example.org',login_name='USER_甲')
    barrier=Barrier(2)
    original=service.get_db
    observed=[]
    def synchronized_connection():
        db=original()
        observed.append({'thread':get_ident(),'connection':id(db),'entered_ns':time.monotonic_ns()})
        barrier.wait(timeout=10)
        return db
    monkeypatch.setattr(service,'get_db',synchronized_connection)
    def submit(flow,code):
        independent=app.test_client()
        result=post(independent,'complete',binding(flow,code))
        return {'status':result.status_code,'code':result.json['code'],'finished_ns':time.monotonic_ns()}
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures=[pool.submit(submit,first,code),pool.submit(submit,second,other_code)]
        results=[future.result(timeout=15) for future in futures]
    assert sorted(r['status'] for r in results) == [200,409]
    assert len({o['thread'] for o in observed}) == 2 and len({o['connection'] for o in observed}) == 2
    assert max(o['entered_ns'] for o in observed) < min(r['finished_ns'] for r in results)
    # rows每次使用第三个新连接，不沿用请求连接。
    accounts=rows(app,'accounts'); challenges=rows(app,'email_challenges'); flows=rows(app,'email_flows')
    assert len(accounts)==1 and accounts[0]['login_key']=='user_甲'
    assert sum(c['consumed_at'] is not None for c in challenges)==1
    assert sum(f['closed_at'] is not None for f in flows)==1
    closed=next(f for f in flows if f['closed_at'] is not None)
    assert closed['account_id']==accounts[0]['id'] and closed['target_email_key']==accounts[0]['email_key']
    assert sorted(r['code'] for r in results)==sorted(['REGISTERED','CODE_UNAVAILABLE' if mode=='same_code' else 'LOGIN_NAME_EXISTS'])
    print(json.dumps({'case':mode,'connections':observed,'responses':results,'third_connection':{'account_id':accounts[0]['id'],'login_key':accounts[0]['login_key'],'consumed_count':1,'closed_count':1}},ensure_ascii=False))


def test_network_wait_releases_lock_and_late_callback_cannot_revive(app,client,monkeypatch):
    clock=[1_800_000_000_000]
    monkeypatch.setattr(service,'now_ms',lambda:clock[0])
    entered,release=Event(),Event()
    mail=app.extensions['mail']; original=mail.send
    def delayed(**kw):
        original(**kw)
        if kw['recipient']==DETAILS['email'] and not entered.is_set():
            entered.set()
            assert release.wait(timeout=10)
        return 'accepted'
    monkeypatch.setattr(mail,'send',delayed)
    def first_request():
        return post(app.test_client(),'start',DETAILS)
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending=pool.submit(first_request)
        assert entered.wait(timeout=10)
        # 第一个请求仍在SMTP等待；不同scope完整注册（哈希/准备/消费）能够提交。
        other,other_code=start(app,client,login_name='Other',email='other@example.org')
        assert post(client,'complete',binding(other,other_code)).status_code==200
        assert not pending.done()
        clock[0]+=60000
        newer,new_code=start(app,client)
        assert post(client,'complete',binding(newer,new_code)).status_code==200
        release.set()
        old=pending.result(timeout=10).json['data']
    assert old['generation']==1 and newer['generation']==2
    assert post(client,'complete',binding(old,'000000')).json['code']=='FLOW_INVALID'
    flow=next(f for f in rows(app,'email_flows') if f['id']==newer['flow_id'])
    assert flow['current_generation']==2 and flow['closed_at'] is not None
    challenges=[c for c in rows(app,'email_challenges') if c['flow_id']==flow['id']]
    assert challenges[0]['invalidated_at'] is not None
    assert challenges[1]['consumed_at'] is not None
    print(json.dumps({'case':'SMTP等待释放写锁和旧回调','other_registration_completed_while_waiting':True,'current_generation':2,'old_invalidated':True,'new_consumed_and_closed':True},ensure_ascii=False))


@pytest.mark.parametrize('winner',['resend','verify','fifth_wrong','correct'])
def test_conflicting_requests_overlap_with_controlled_transaction_order(app,client,monkeypatch,winner):
    clock=[1_800_000_000_000]
    monkeypatch.setattr(service,'now_ms',lambda:clock[0])
    first,code=start(app,client)
    wrong='000000' if code!='000000' else '000001'
    wrong_race=winner in ('fifth_wrong','correct')
    if wrong_race:
        for _ in range(4):
            assert post(client,'complete',binding(first,wrong)).status_code==422
    else:
        clock[0]+=60000
    barrier=Barrier(2);first_done=Event();trace=[]
    original=service.get_db
    import threading
    role=threading.local()
    def ordered_db():
        db=original()
        trace.append({'actor':role.name,'connection':id(db),'arrived_ns':time.monotonic_ns()})
        barrier.wait(timeout=10)
        if role.name!=winner: assert first_done.wait(timeout=10)
        return db
    monkeypatch.setattr(service,'get_db',ordered_db)
    def submit(actor):
        role.name=actor
        try:
            c=app.test_client()
            return post(c,'start',DETAILS) if actor=='resend' else post(c,'complete',binding(first,wrong if actor=='fifth_wrong' else code))
        finally:
            if actor==winner: first_done.set()
    actors=['correct','fifth_wrong'] if wrong_race else ['resend','verify']
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs={actor:pool.submit(submit,actor) for actor in actors}
        results={actor:job.result(timeout=15) for actor,job in jobs.items()}
    assert len({t['connection'] for t in trace})==2
    if winner=='resend':
        assert results['resend'].status_code==200 and results['verify'].json['code']=='FLOW_INVALID'
        assert not rows(app,'accounts')
    elif winner=='verify':
        assert results['verify'].status_code==200 and results['resend'].json['code']=='EMAIL_REGISTERED'
    elif winner=='fifth_wrong':
        assert results['correct'].json['code']=='CODE_UNAVAILABLE'
        assert rows(app,'email_challenges')[0]['failed_attempts']==5 and not rows(app,'accounts')
    else:
        assert results['correct'].status_code==200 and results['fifth_wrong'].json['code']=='CODE_UNAVAILABLE'
        assert rows(app,'email_challenges')[0]['failed_attempts']==4
    print(json.dumps({'case':'受控竞争','winner':winner,'trace':trace,'responses':{a:r.json['code'] for a,r in results.items()}},ensure_ascii=False))

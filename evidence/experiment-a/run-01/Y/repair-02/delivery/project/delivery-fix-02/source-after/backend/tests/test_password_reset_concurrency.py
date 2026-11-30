"""同一临时文件库、独立真实请求/连接、屏障/受控先后及第三连接核对。"""

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from threading import Barrier, Event, local, get_ident
import json
import time

import pytest
from werkzeug.security import check_password_hash

from app.data.database import opened, transaction
from app.services import password_reset as service, email_change, auth
from test_auth import login
from test_registration import rows, DETAILS
from test_password_reset import owner, start, grant, post, binding, complete, snapshot, NEW_PASSWORD
from test_email_change import start as change_start, post as change_post, binding as change_binding


def race(monkeypatch, actions, modules=(service,), winner=None):
    barrier, done, actor, trace = Barrier(2), Event(), local(), []
    originals = [(module,module.get_db) for module in modules]
    def wrapper(original):
        def connected():
            db=original()
            trace.append(dict(actor=actor.name,thread=get_ident(),connection=id(db),entered_ns=time.monotonic_ns()))
            barrier.wait(timeout=10)
            if winner and actor.name!=winner: assert done.wait(timeout=10)
            return db
        return connected
    for module,original in originals: monkeypatch.setattr(module,'get_db',wrapper(original))
    def submit(name,action):
        actor.name=name
        try:
            r=action()
            return dict(status=r.status_code,code=r.json['code'],data=r.json.get('data'),finished_ns=time.monotonic_ns())
        finally:
            if name==winner: done.set()
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs={name:pool.submit(submit,name,action) for name,action in actions.items()}
        results={name:job.result(timeout=20) for name,job in jobs.items()}
    for module,original in originals: monkeypatch.setattr(module,'get_db',original)
    assert len({r['connection'] for r in trace})==len({r['thread'] for r in trace})==2
    assert max(r['entered_ns'] for r in trace)<min(r['finished_ns'] for r in results.values())
    print(json.dumps(dict(trace=trace,winner=winner,responses={n:{k:v for k,v in r.items() if k!='data'} for n,r in results.items()}),ensure_ascii=False))
    return results


@pytest.mark.parametrize('kind',['code','grant','scope'])
def test_simultaneous_single_winner(owner,app,monkeypatch,kind):
    a,b=app.test_client(),app.test_client()
    if kind=='scope':
        actions={n:(lambda c=c:post(c,'start',{'email':DETAILS['email']})) for n,c in [('a',a),('b',b)]}
    elif kind=='code':
        flow,code=start(app,a)
        actions={n:(lambda c=c:post(c,'verify',binding(flow,code))) for n,c in [('a',a),('b',b)]}
    else:
        _,_,capability=grant(app,a)
        actions={n:(lambda c=c,p=p:complete(c,capability,p)) for n,c,p in [('a',a,NEW_PASSWORD),('b',b,'虚构竞争新密码B_19')]}
    results=race(monkeypatch,actions)
    assert sorted(r['status'] for r in results.values())==[200,409]
    saved=rows(app,'accounts')[0]
    if kind=='scope':
        assert len([f for f in rows(app,'email_flows') if f['purpose']=='reset_password'])==1
        denied=next(r for r in results.values() if r['status']==409)
        assert denied['code']=='RESEND_TOO_EARLY' and 'flow_token' not in json.dumps(denied)
    elif kind=='code':
        assert len(rows(app,'reset_grants'))==1
        assert sum(c['consumed_at'] is not None for c in rows(app,'email_challenges') if c['flow_id']==flow['flow_id'])==1
        assert saved['auth_version']==1
    else:
        win=next(n for n,r in results.items() if r['status']==200)
        assert check_password_hash(saved['password_hash'],NEW_PASSWORD if win=='a' else '虚构竞争新密码B_19')
        assert saved['auth_version']==2 and rows(app,'reset_grants')[0]['consumed_at'] is not None


@pytest.mark.parametrize('winner',['resend','verify','fifth_wrong','correct'])
def test_controlled_resend_or_fifth_error_with_verification(owner,app,monkeypatch,winner):
    clock=[1_800_000_000_000]; monkeypatch.setattr(service,'now_ms',lambda:clock[0])
    a,b=app.test_client(),app.test_client(); flow,code=start(app,a)
    if winner in {'fifth_wrong','correct'}:
        wrong='000000' if code!='000000' else '000001'
        for _ in range(4): assert post(a,'verify',binding(flow,wrong)).status_code==422
        actions={'fifth_wrong':lambda:post(a,'verify',binding(flow,wrong)), 'correct':lambda:post(b,'verify',binding(flow,code))}
    else:
        clock[0]+=60000
        actions={'resend':lambda:post(a,'start',{'email':DETAILS['email']}), 'verify':lambda:post(b,'verify',binding(flow,code))}
    results=race(monkeypatch,actions,winner=winner)
    if winner=='resend':
        assert results['verify']['code']=='FLOW_INVALID' and not rows(app,'reset_grants')
    elif winner=='verify':
        assert results['verify']['status']==200 and results['resend']['status']==200
        assert rows(app,'reset_grants')[0]['invalidated_at'] is not None
        assert complete(a,results['verify']['data']).json['code']=='RESET_UNAVAILABLE'
    elif winner=='fifth_wrong':
        assert results['correct']['code']=='CODE_UNAVAILABLE'
        assert rows(app,'email_challenges')[-1]['failed_attempts']==5
    else:
        assert results['correct']['status']==200 and results['fifth_wrong']['status']==409
        assert rows(app,'email_challenges')[-1]['failed_attempts']==4


@pytest.mark.parametrize('winner',['change','reset'])
def test_real_change_and_reset_two_orders(owner,app,monkeypatch,winner):
    own,_=owner; c=app.test_client(); _,_,capability=grant(app,c)
    change,code=change_start(app,own,'race-current19@example.org')
    results=race(monkeypatch,{'change':lambda:change_post(own,'complete',change_binding(change,code)),
                              'reset':lambda:complete(c,capability)},modules=(service,email_change),winner=winner)
    assert results[winner]['status']==200
    saved=rows(app,'accounts')[0]
    if winner=='change':
        assert results['reset']['code']=='RESET_UNAVAILABLE'
        assert saved['email_version']==2 and saved['auth_version']==1
        assert rows(app,'reset_grants')[0]['invalidated_at'] is not None
    else:
        assert results['change']['code']=='SESSION_RESET'
        assert saved['email_version']==1 and saved['auth_version']==2


@pytest.mark.parametrize('winner',['reset','login'])
def test_login_validated_old_hash_then_real_reset(owner,app,monkeypatch,winner):
    c=app.test_client(); pending=app.test_client(); _,_,capability=grant(app,c)
    verified,release=Event(),Event(); trace=[]
    original=auth.check_password_hash
    def delayed(hash_value,password):
        result=original(hash_value,password)
        trace.append(dict(phase='old_password_verified_without_write_lock',at_ns=time.monotonic_ns()))
        verified.set(); assert release.wait(timeout=10)
        return result
    monkeypatch.setattr(auth,'check_password_hash',delayed)
    with ThreadPoolExecutor(max_workers=1) as pool:
        job=pool.submit(login,pending)
        assert verified.wait(timeout=10)
        if winner=='reset':
            assert complete(c,capability).status_code==200
            trace.append(dict(phase='reset_committed',at_ns=time.monotonic_ns()))
            release.set(); response=job.result(timeout=10)
            assert response.json['code']=='LOGIN_CHANGED'
        else:
            release.set(); response=job.result(timeout=10); assert response.status_code==200
            assert complete(c,capability).status_code==200
        assert pending.get('/api/me/account').status_code==401
    monkeypatch.setattr(auth,'check_password_hash',original)
    assert login(app.test_client(),password=NEW_PASSWORD).status_code==200
    assert rows(app,'accounts')[0]['auth_version']==2
    print(json.dumps(dict(case='真实登录旧密码锁外验证与重置',winner=winner,trace=trace,old_request=response.json['code'],old_cookie_rejected=True),ensure_ascii=False))


def test_hash_work_does_not_hold_lock_and_locked_finish_rechecks_expiry(owner,app,monkeypatch):
    clock=[1_800_000_000_000]; monkeypatch.setattr(service,'now_ms',lambda:clock[0])
    c=app.test_client(); _,_,capability=grant(app,c)
    original=service.generate_password_hash
    def hashing(*args,**kwargs):
        with opened(app.config['DATABASE_PATH']) as db:
            with transaction(db): db.execute('UPDATE accounts SET email=email')
        value=original(*args,**kwargs); clock[0]+=600000
        return value
    monkeypatch.setattr(service,'generate_password_hash',hashing)
    before=snapshot(app)
    assert complete(c,capability).json['code']=='RESET_UNAVAILABLE'
    assert snapshot(app)==before


def test_smtp_wait_other_write_and_new_generation_consumed_before_late_callback(owner,app,monkeypatch):
    clock=[1_800_000_000_000]; monkeypatch.setattr(service,'now_ms',lambda:clock[0])
    entered,release=Event(),Event(); mail=app.extensions['mail']; original=mail.send
    def delayed(**kwargs):
        original(**kwargs)
        if not entered.is_set(): entered.set(); assert release.wait(timeout=10)
        return 'accepted'
    monkeypatch.setattr(mail,'send',delayed)
    a,b=app.test_client(),app.test_client()
    with ThreadPoolExecutor(max_workers=1) as pool:
        job=pool.submit(post,a,'start',{'email':DETAILS['email']})
        assert entered.wait(timeout=10)
        with opened(app.config['DATABASE_PATH']) as db:
            with transaction(db): db.execute('UPDATE accounts SET email=email')
        clock[0]+=60000
        flow,code,capability=grant(app,b)
        assert complete(b,capability).status_code==200 and not job.done()
        release.set(); old=job.result(timeout=10).json['data']
    assert old['generation']==1 and flow['generation']==2
    current=next(f for f in rows(app,'email_flows') if f['id']==flow['flow_id'])
    assert current['current_generation']==2 and current['closed_at'] is not None
    assert post(a,'verify',binding(old,'000000')).status_code==409
    assert rows(app,'reset_grants')[0]['consumed_at'] is not None
    print('AC03：SMTP等待期间第三连接写入、新代验证和改密完成；晚回调不复活旧代或覆盖消费/关闭。')


def test_database_busy_rollback_no_partial_consumption(owner,app):
    c=app.test_client(); _,_,capability=grant(app,c); before=snapshot(app)
    app.config['DB_BUSY_TIMEOUT_MS']=1
    with opened(app.config['DATABASE_PATH']) as blocker:
        with transaction(blocker):
            response=complete(c,capability)
            assert response.status_code==503 and response.json['code']=='DATABASE_BUSY'
    assert snapshot(app)==before
    assert complete(c,capability).status_code==200


def test_new_reset_wins_while_old_reset_hash_is_in_flight(owner,app,monkeypatch):
    clock=[1_800_000_000_000]; monkeypatch.setattr(service,'now_ms',lambda:clock[0])
    first,second=app.test_client(),app.test_client(); _,_,old=grant(app,first)
    entered,release=Event(),Event(); original=service.generate_password_hash
    def delayed(*args,**kwargs):
        result=original(*args,**kwargs)
        if not entered.is_set(): entered.set(); assert release.wait(timeout=10)
        return result
    monkeypatch.setattr(service,'generate_password_hash',delayed)
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending=pool.submit(complete,first,old)
        assert entered.wait(timeout=10)
        clock[0]+=60000
        _,_,new=grant(app,second)
        winner_password='虚构新一轮胜者密码_19'
        assert complete(second,new,winner_password).status_code==200
        release.set(); assert pending.result(timeout=10).json['code']=='RESET_UNAVAILABLE'
    saved=rows(app,'accounts')[0]
    assert saved['auth_version']==2 and check_password_hash(saved['password_hash'],winner_password)
    grants=rows(app,'reset_grants')
    assert grants[0]['consumed_at'] is None and grants[0]['invalidated_at'] is not None and grants[1]['consumed_at'] is not None
    print('AC06/09：旧改密在锁外哈希期间，新一轮真实发码/验证/改密先完成；旧请求锁内重验后拒绝，不能覆盖新密码。')

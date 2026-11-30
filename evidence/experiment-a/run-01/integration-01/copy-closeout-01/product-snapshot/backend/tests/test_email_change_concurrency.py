"""独立请求/连接、可控重叠和第三连接核对，不用顺序循环替代竞争。"""

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from threading import Barrier, Event, get_ident, local
import json
import time

import pytest

from app.data.database import opened, transaction
from app.services import email_change as service
from test_auth import register, login
from test_registration import rows
from test_email_change import owner, post, start, binding
from test_registration import start as register_start, post as register_post, binding as register_binding
from app.services import registration as registration_service


@pytest.mark.parametrize('mode', ['same_code', 'same_account_targets', 'different_accounts_target'])
def test_overlapping_finish_only_one_winner(owner, app, monkeypatch, mode):
    first, account = owner
    second = app.test_client()
    if mode == 'different_accounts_target':
        register(app, second, login_name='Race_乙', email='race-other18@example.org')
        login(second, 'Race_乙')
    else:
        login(second, account['login_name'])
    a, ca = start(app, first)
    b, cb = (a, ca) if mode == 'same_code' else start(app, second, 'different18@example.org' if mode == 'same_account_targets' else a['email'])
    barrier = Barrier(2); trace = []
    original = service.get_db
    def connected():
        db = original()
        trace.append(dict(thread=get_ident(), connection=id(db), entered_ns=time.monotonic_ns()))
        barrier.wait(timeout=10)
        return db
    monkeypatch.setattr(service, 'get_db', connected)
    def submit(c, f, code):
        r = post(c, 'complete', binding(f, code))
        return dict(status=r.status_code, code=r.json['code'], finished_ns=time.monotonic_ns())
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(submit, c, f, code) for c, f, code in [(first, a, ca), (second, b, cb)]]
        results = [f.result(timeout=15) for f in jobs]
    assert sorted(r['status'] for r in results) == [200, 409]
    assert len({r['connection'] for r in trace}) == len({r['thread'] for r in trace}) == 2
    assert max(r['entered_ns'] for r in trace) < min(r['finished_ns'] for r in results)
    saved = rows(app, 'accounts')
    assert sum(a['email_version'] == 2 for a in saved) == 1
    assert sum(c['consumed_at'] is not None for c in rows(app, 'email_challenges') if c['flow_id'] in {a['flow_id'], b['flow_id']}) == 1
    assert len(saved) == (2 if mode == 'different_accounts_target' else 1)
    print(json.dumps(dict(case=mode, trace=trace, responses=results, third_connection=dict(versions=[a['email_version'] for a in saved], consumed_count=1)), ensure_ascii=False))


@pytest.mark.parametrize('winner', ['resend', 'verify', 'fifth_wrong', 'correct'])
def test_controlled_resend_and_fifth_wrong_competition(owner, app, monkeypatch, winner):
    clock = [1_800_000_000_000]
    monkeypatch.setattr(service, 'now_ms', lambda: clock[0])
    a, ca = start(app, owner[0])
    wrong = '000000' if ca != '000000' else '000001'
    wrong_race = winner in {'fifth_wrong', 'correct'}
    if wrong_race:
        for _ in range(4):
            assert post(owner[0], 'complete', binding(a, wrong)).status_code == 422
    else:
        clock[0] += 60000
    clients = [app.test_client(), app.test_client()]
    for c in clients:
        login(c, owner[1]['login_name'])
    barrier, done, role, trace = Barrier(2), Event(), local(), []
    original = service.get_db
    def connected():
        db = original()
        trace.append(dict(actor=role.actor, connection=id(db), entered_ns=time.monotonic_ns()))
        barrier.wait(timeout=10)
        if role.actor != winner:
            assert done.wait(timeout=10)
        return db
    monkeypatch.setattr(service, 'get_db', connected)
    actors = ['fifth_wrong', 'correct'] if wrong_race else ['resend', 'verify']
    def submit(c, actor):
        role.actor = actor
        try:
            return post(c, 'start', {'email': a['email']}) if actor == 'resend' else post(c, 'complete', binding(a, wrong if actor == 'fifth_wrong' else ca))
        finally:
            if actor == winner:
                done.set()
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = {actor: pool.submit(submit, c, actor) for c, actor in zip(clients, actors)}
        results = {actor: job.result(timeout=15) for actor, job in jobs.items()}
    if winner == 'resend':
        assert results['resend'].status_code == 200 and results['verify'].json['code'] == 'FLOW_INVALID'
    elif winner == 'verify':
        assert results['verify'].status_code == 200 and results['resend'].json['code'] == 'EMAIL_UNCHANGED'
    elif winner == 'fifth_wrong':
        assert results['correct'].json['code'] == 'CODE_UNAVAILABLE'
        assert rows(app, 'email_challenges')[-1]['failed_attempts'] == 5
    else:
        assert results['correct'].status_code == 200 and results['fifth_wrong'].status_code == 409
        assert rows(app, 'email_challenges')[-1]['failed_attempts'] == 4
    assert len({r['connection'] for r in trace}) == 2
    print(json.dumps(dict(case='受控事务次序', winner=winner, trace=trace, responses={a: r.json['code'] for a, r in results.items()}), ensure_ascii=False))


def test_same_scope_resend_gate_across_sessions(owner, app, monkeypatch):
    other = app.test_client(); login(other, owner[1]['login_name'])
    barrier = Barrier(2); original = service.get_db
    def connected():
        db = original(); barrier.wait(timeout=10); return db
    monkeypatch.setattr(service, 'get_db', connected)
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(post, c, 'start', {'email': 'shared-scope18@example.org'}) for c in [owner[0], other]]
        results = [job.result(timeout=15) for job in jobs]
    assert sorted(r.status_code for r in results) == [200, 409]
    failure = next(r for r in results if r.status_code == 409)
    assert failure.json['code'] == 'RESEND_TOO_EARLY' and 'flow_token' not in failure.text
    assert len([f for f in rows(app, 'email_flows') if f['purpose'] == 'change_email']) == 1


@pytest.mark.parametrize('action', ['start', 'complete'])
def test_lock_wait_rechecks_session(owner, app, monkeypatch, action):
    flow, code = start(app, owner[0])
    ready, release = Event(), Event()
    original = service.transaction
    @contextmanager
    def waiting(db, **kwargs):
        ready.set()
        assert release.wait(timeout=10)
        with original(db, **kwargs):
            yield
    monkeypatch.setattr(service, 'transaction', waiting)
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(post, owner[0], action, {'email': 'other-target18@example.org'} if action == 'start' else binding(flow, code))
        assert ready.wait(timeout=10)
        with opened(app.config['DATABASE_PATH']) as db:
            with transaction(db):
                db.execute('UPDATE accounts SET auth_version=auth_version+1 WHERE id=?', (owner[1]['id'],))
        before = rows(app, 'accounts'), rows(app, 'email_flows'), rows(app, 'email_challenges')
        release.set()
        assert pending.result(timeout=15).json['code'] == 'SESSION_RESET'
    assert (rows(app, 'accounts'), rows(app, 'email_flows'), rows(app, 'email_challenges')) == before


def test_smtp_wait_allows_write_and_late_callback_cannot_revive(owner, app, monkeypatch):
    clock = [1_800_000_000_000]
    monkeypatch.setattr(service, 'now_ms', lambda: clock[0])
    other = app.test_client(); login(other, owner[1]['login_name'])
    entered, release = Event(), Event()
    mail = app.extensions['mail']; original = mail.send
    def delayed(**kwargs):
        original(**kwargs)
        if not entered.is_set():
            entered.set(); assert release.wait(timeout=10)
        return 'accepted'
    monkeypatch.setattr(mail, 'send', delayed)
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(post, owner[0], 'start', {'email': 'late18@example.org'})
        assert entered.wait(timeout=10)
        # 网络仍等待时，第三连接的合法SQLite写事务能够完成。
        with opened(app.config['DATABASE_PATH']) as db:
            with transaction(db):
                db.execute('UPDATE accounts SET email=email WHERE id=?', (owner[1]['id'],))
        clock[0] += 60000
        newer, code = start(app, other, 'late18@example.org')
        assert post(other, 'complete', binding(newer, code)).status_code == 200
        assert not pending.done()
        release.set(); old = pending.result(timeout=10).json['data']
    assert old['generation'] == 1 and newer['generation'] == 2
    current = next(f for f in rows(app, 'email_flows') if f['id'] == newer['flow_id'])
    assert current['closed_at'] is not None and current['current_generation'] == 2
    ch = [c for c in rows(app, 'email_challenges') if c['flow_id'] == current['id']]
    assert ch[0]['invalidated_at'] is not None and ch[1]['consumed_at'] is not None
    assert post(other, 'complete', binding(old, '000000')).status_code == 409
    print('SMTP等待期间其他写入及新代消费成功；晚回调仅更新旧代发送字段，旧代仍作废，新代消费/flow关闭保持。')


@pytest.mark.parametrize('winner', ['register', 'change'])
def test_registration_and_email_change_share_unique_key(owner, app, monkeypatch, winner):
    flow, code = start(app, owner[0], 'unique-race18@example.org')
    newcomer = app.test_client()
    registration, register_code = register_start(app, newcomer, login_name='UniqueRace18', email='unique-race18@example.org')
    barrier, done, role, trace = Barrier(2), Event(), local(), []
    original = service.get_db
    def connected():
        db = original(); trace.append(dict(actor=role.actor, connection=id(db), entered_ns=time.monotonic_ns()))
        barrier.wait(timeout=10)
        if role.actor != winner: assert done.wait(timeout=10)
        return db
    monkeypatch.setattr(service, 'get_db', connected)
    monkeypatch.setattr(registration_service, 'get_db', connected)
    def submit(actor):
        role.actor = actor
        try:
            return register_post(newcomer, 'complete', register_binding(registration, register_code)) if actor == 'register' else post(owner[0], 'complete', binding(flow, code))
        finally:
            if actor == winner: done.set()
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = {actor: pool.submit(submit, actor) for actor in ['register', 'change']}
        results = {actor: f.result(timeout=15) for actor, f in jobs.items()}
    assert results[winner].status_code == 200
    assert results['change' if winner == 'register' else 'register'].json['code'] == 'EMAIL_REGISTERED'
    saved = rows(app, 'accounts')
    assert len([a for a in saved if a['email_key'] == 'unique-race18@example.org']) == 1
    own = next(a for a in saved if a['id'] == owner[1]['id'])
    assert own['email_version'] == (2 if winner == 'change' else 1)
    assert len({x['connection'] for x in trace}) == 2
    print(json.dumps(dict(case='注册与换绑共用email_key唯一', winner=winner, trace=trace, responses={a: r.json['code'] for a, r in results.items()}, account_count=len(saved)), ensure_ascii=False))

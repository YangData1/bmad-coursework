"""同库、独立请求/连接、可控重叠和第三连接：结束/创建及身份提交先后。"""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event, get_ident
import json
import time
import pytest
from app.data.database import opened
from app.data import usage_registrations as data
from app.services import usage_registrations as service
from test_auth import login
from test_membership_review import setup
from test_membership_revocation import revoke
from test_password_reset import grant, complete
from test_usage_registrations import usage, post, rows
from test_end_registrations import end


@pytest.mark.parametrize('initially_ended', [False, True])
def test_two_independent_end_requests_one_terminal_and_repeat(usage, app, monkeypatch, initially_ended):
    owner, account, sid = usage[1][0], usage[2][0], usage[3]
    rid = post(owner, sid).json['data']['registration']['id']
    if initially_ended:
        assert end(owner, rid).status_code == 200
    before = rows(app)
    other = app.test_client(); assert login(other, account['login_name']).status_code == 200
    barrier = Barrier(2); original = service.get_db; connections = []; trace = []
    def synchronized():
        db = original(); connections.append(db)
        trace.append(dict(connection=id(db), thread=get_ident(), phase='connected', ns=time.monotonic_ns()))
        db.set_trace_callback(lambda sql: trace.append(dict(connection=id(db), phase=sql, ns=time.monotonic_ns())) if sql in ['BEGIN IMMEDIATE', 'COMMIT', 'ROLLBACK'] else None)
        barrier.wait(10); return db
    monkeypatch.setattr(service, 'get_db', synchronized)
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(end, actor, rid) for actor in [owner, other]]
        results = [f.result(15) for f in futures]
    assert sorted(r.json['code'] for r in results) == (['ALREADY_ENDED', 'ALREADY_ENDED'] if initially_ended else ['ALREADY_ENDED', 'REGISTRATION_ENDED'])
    assert results[0].json['data']['registration'] == results[1].json['data']['registration']
    assert len({id(c) for c in connections}) == 2 and len({t['thread'] for t in trace if t['phase'] == 'connected'}) == 2
    with opened(app.config['DATABASE_PATH']) as third:
        assert id(third) not in {id(c) for c in connections}
        stored = [dict(r) for r in third.execute('SELECT * FROM registrations')]
        assert len(stored) == 1 and stored[0]['version'] == 2 and stored[0]['end_kind'] == 'self'
        assert not third.execute('PRAGMA foreign_key_check').fetchall()
        if initially_ended: assert stored == before
    print('END_CONCURRENCY ' + json.dumps(dict(trace=trace, codes=[r.json['code'] for r in results], stored=stored), ensure_ascii=False))


@pytest.mark.parametrize('first', ['create', 'end'])
def test_end_create_real_lock_order(usage, app, monkeypatch, first):
    owner, sid = usage[1][0], usage[3]
    rid = post(owner, sid).json['data']['registration']['id']
    other = app.test_client(); assert login(other, usage[2][0]['login_name']).status_code == 200
    held, release, waiting = Event(), Event(), Event()
    original_get = service.get_db; original_own = data.own_open; original_end = data.end_self
    trace, connections = [], []
    def get_db():
        db = original_get(); connections.append(db)
        db.set_trace_callback(lambda sql: (trace.append(dict(connection=id(db), sql=sql, ns=time.monotonic_ns())), waiting.set() if held.is_set() and sql == 'BEGIN IMMEDIATE' else None) if sql in ['BEGIN IMMEDIATE', 'COMMIT', 'ROLLBACK'] else None)
        return db
    def pause(): held.set(); assert release.wait(10)
    def own(*args):
        row = original_own(*args)
        if first == 'create': pause()
        return row
    def end_self(*args):
        row = original_end(*args)
        if first == 'end': pause()
        return row
    monkeypatch.setattr(service, 'get_db', get_db)
    monkeypatch.setattr(data, 'own_open', own); monkeypatch.setattr(data, 'end_self', end_self)
    with ThreadPoolExecutor(max_workers=2) as pool:
        a = pool.submit(post, other, sid) if first == 'create' else pool.submit(end, owner, rid)
        try:
            assert held.wait(5)
            b = pool.submit(end, owner, rid) if first == 'create' else pool.submit(post, other, sid)
            assert waiting.wait(5)
        finally: release.set()
        responses = [a.result(15), b.result(15)]
    assert len({id(c) for c in connections}) == 2
    assert [r.json['code'] for r in responses] == (['REGISTRATION_EXISTS', 'REGISTRATION_ENDED'] if first == 'create' else ['REGISTRATION_ENDED', 'REGISTRATION_CREATED'])
    saved = rows(app)
    assert saved[0]['id'] == rid and saved[0]['end_kind'] == 'self'
    assert len(saved) == (1 if first == 'create' else 2)
    assert len([r for r in saved if r['ended_at'] is None]) == (0 if first == 'create' else 1)
    print('END_CREATE_ORDER ' + json.dumps(dict(first=first, trace=trace, codes=[r.json['code'] for r in responses], third_connection_rows=saved), ensure_ascii=False))


@pytest.mark.parametrize('change', ['revoke', 'reset'])
@pytest.mark.parametrize('first', ['identity', 'end'])
def test_real_identity_api_before_or_after_end_transaction(usage, app, monkeypatch, change, first):
    head, clients, accounts, sid, _ = usage
    owner = clients[0]; rid = post(owner, sid).json['data']['registration']['id']
    entered, release = Event(), Event(); original = service.get_db
    def waiting():
        db = original(); entered.set(); assert release.wait(10); return db
    def identity():
        if change == 'revoke': assert revoke(head, accounts[0]['id']).status_code == 200
        else:
            reset = app.test_client(); _, _, capability = grant(app, reset, accounts[0]['email'])
            assert complete(reset, capability).status_code == 200
    before = rows(app)
    if first == 'identity':
        monkeypatch.setattr(service, 'get_db', waiting)
        with ThreadPoolExecutor(max_workers=1) as pool:
            pending = pool.submit(end, owner, rid)
            try: assert entered.wait(5); identity()
            finally: release.set()
            response = pending.result(15)
        assert response.status_code == (403 if change == 'revoke' else 401) and rows(app) == before
    else:
        assert end(owner, rid).status_code == 200
        frozen = rows(app); identity(); assert rows(app) == frozen
    print('END_IDENTITY_ORDER', first, change, '真实API先后及第三连接核对通过')

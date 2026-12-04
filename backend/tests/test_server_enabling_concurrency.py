"""2.8独立请求/连接同文件，真实取锁重叠及第三连接核对。"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from threading import Event, Barrier, local, get_ident
import json
import time
import pytest
from app.data.database import opened, transaction
from app.services import servers as service, usage_registrations as usage_service, password_reset
from test_auth import login
from test_membership_review import setup
from test_usage_registrations import usage, post as create
from test_server_correction import correction, patch
from test_server_disabling import disabling, disable, snapshot
from test_server_enabling import enabling, enable, read
from test_password_reset import grant, complete


def overlap(monkeypatch, actions, modules, first):
    """首请求取锁后等待另一BEGIN开始，拒绝分支同样保留真实锁重叠。"""
    barrier = Barrier(2); held = Event(); waiting = Event(); marker = local()
    trace = []; connections = []
    @contextmanager
    def ordered(db, **kwargs):
        index = marker.index; connections.append(db)
        def traced(sql):
            if sql in ['BEGIN IMMEDIATE', 'COMMIT', 'ROLLBACK']:
                trace.append(dict(index=index, connection=id(db), thread=get_ident(), sql=sql, ns=time.monotonic_ns()))
            if index != first and sql == 'BEGIN IMMEDIATE': waiting.set()
        db.set_trace_callback(traced); barrier.wait(10)
        if index != first: assert held.wait(10)
        with transaction(db, **kwargs):
            if index == first:
                held.set(); assert waiting.wait(10)
            yield db
    for module in set(modules): monkeypatch.setattr(module, 'transaction', ordered)
    def run(index):
        marker.index = index; return actions[index]()
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(run, i) for i in [0, 1]]
        results = [f.result(20) for f in futures]
    assert len(connections) == 2 and len({id(db) for db in connections}) == 2
    assert len({r['thread'] for r in trace}) == 2
    begins = [r for r in trace if r['sql'] == 'BEGIN IMMEDIATE']
    finishes = [r for r in trace if r['sql'] in ['COMMIT', 'ROLLBACK']]
    assert len(begins) == 2 and begins[1]['ns'] < finishes[0]['ns']
    for db in connections:
        with pytest.raises(Exception): db.execute('SELECT 1')
    return results, trace, [id(db) for db in connections]


@pytest.mark.parametrize('kind', ['enable', 'correct', 'create'])
@pytest.mark.parametrize('first', [0, 1])
def test_two_actual_connections_both_orders(enabling, app, monkeypatch, kind, first):
    head, clients, _, sid, other, *_ = enabling
    second = app.test_client(); assert login(second, 'Review_主管').status_code == 200
    before = snapshot(app)
    if kind == 'enable': action = lambda: enable(second, sid)
    elif kind == 'correct': action = lambda: patch(second, sid, dict(name='虚构并发修正', expected_version=2))
    else: action = lambda: create(clients[0], sid)
    responses, trace, connections = overlap(monkeypatch, [lambda: enable(head, sid), action],
        [service, usage_service if kind == 'create' else service], first)
    monkeypatch.setattr(service, 'transaction', transaction)
    monkeypatch.setattr(usage_service, 'transaction', transaction)
    after = snapshot(app)
    assert after['servers'][1] == before['servers'][1]
    assert after['registrations'][:len(before['registrations'])] == before['registrations']
    if kind == 'enable':
        assert sorted(r.json['code'] for r in responses) == ['ALREADY_ENABLED', 'SERVER_ENABLED']
        assert after['servers'][0]['version'] == 3 and after['servers'][0]['enabled'] == 1
    elif kind == 'correct':
        assert responses[1-first].json['code'] == 'VERSION_CONFLICT'
        assert responses[first].status_code == 200
        if first == 1:
            assert not after['servers'][0]['enabled'] and enable(head, sid, {'expected_version': 3}).status_code == 200
        else:
            assert patch(head, sid, dict(name='刷新后真实修正', expected_version=3)).status_code == 200
        assert read(head, sid).json['data']['server']['enabled']
    else:
        assert responses[0].status_code == 200
        assert responses[1].status_code == (201 if first == 0 else 409)
        if first == 1:
            assert responses[1].json['code'] == 'SERVER_DISABLED' and after['registrations'] == before['registrations']
        else:
            new = responses[1].json['data']['registration']
            assert new['id'] != before['registrations'][1]['id'] and new['ended_at'] is None
        assert disable(head, sid, {'expected_version': 3}).status_code == 200
        final = snapshot(app)
        assert not [r for r in final['registrations'] if r['server_id'] == sid and r['ended_at'] is None]
        assert final['registrations'][:len(before['registrations'])] == before['registrations']
    with opened(app.config['DATABASE_PATH']) as third:
        assert id(third) not in connections and not third.execute('PRAGMA foreign_key_check').fetchall()
    print('ENABLE_CONCURRENCY ' + json.dumps(dict(kind=kind, first=first, trace=trace,
        codes=[r.json['code'] for r in responses], third_checked=True), ensure_ascii=False))


@pytest.mark.parametrize('change', ['demote', 'version'])
def test_real_sqlite_lock_wait_rechecks(enabling, app, monkeypatch, change):
    _, clients, accounts, sid, *_ = enabling
    with opened(app.config['DATABASE_PATH']) as db:
        db.execute("UPDATE accounts SET management_role='admin' WHERE id=?", (accounts[0]['id'],))
    before = snapshot(app); entered = Event(); trace = []; connections = []; original = service.get_db
    def tracked():
        db = original(); connections.append(db)
        def callback(sql):
            if sql in ['BEGIN IMMEDIATE', 'COMMIT', 'ROLLBACK']:
                trace.append(dict(sql=sql, ns=time.monotonic_ns(), connection=id(db)))
            if sql == 'BEGIN IMMEDIATE': entered.set()
        db.set_trace_callback(callback); return db
    monkeypatch.setattr(service, 'get_db', tracked)
    with ThreadPoolExecutor(max_workers=1) as pool:
        with opened(app.config['DATABASE_PATH']) as blocker, transaction(blocker):
            pending = pool.submit(enable, clients[0], sid)
            assert entered.wait(10) and not pending.done()
            if change == 'demote':
                blocker.execute("UPDATE accounts SET management_role='member',demotion_seq=demotion_seq+1 WHERE id=?", (accounts[0]['id'],))
            else: blocker.execute('UPDATE servers SET version=version+1 WHERE id=?', (sid,))
            released = time.monotonic_ns()
        response = pending.result(15)
    assert response.json['code'] == ('FORBIDDEN' if change == 'demote' else 'VERSION_CONFLICT')
    after = snapshot(app); expected = json.loads(json.dumps(before))
    if change == 'demote':
        a = next(a for a in expected['accounts'] if a['id'] == accounts[0]['id'])
        a['management_role'] = 'member'; a['demotion_seq'] += 1
    else: expected['servers'][0]['version'] += 1
    assert after == expected and trace[0]['ns'] < released and trace[-1]['sql'] == 'ROLLBACK'
    for db in connections:
        with pytest.raises(Exception): db.execute('SELECT 1')
    print('ENABLE_REAL_LOCK_WAIT', change, json.dumps(trace), '完整快照/第三连接/请求关闭；角色仅隔离fixture。')


@pytest.mark.parametrize('reset_first', [True, False])
def test_actual_password_reset_and_enable_both_lock_orders(enabling, app, monkeypatch, reset_first):
    _, clients, accounts, sid, *_ = enabling
    with opened(app.config['DATABASE_PATH']) as db:
        db.execute("UPDATE accounts SET management_role='admin' WHERE id=?", (accounts[0]['id'],))
    reset = app.test_client(); _, _, cap = grant(app, reset, accounts[0]['email'])
    before = snapshot(app)
    actions = [lambda: enable(clients[0], sid), lambda: complete(reset, cap)]
    responses, trace, connections = overlap(monkeypatch, actions, [service, password_reset], 1 if reset_first else 0)
    assert responses[1].status_code == 200
    assert responses[0].json['code'] == ('SESSION_RESET' if reset_first else 'SERVER_ENABLED')
    after = snapshot(app)
    assert after['registrations'] == before['registrations']
    assert after['servers'][0]['enabled'] == (0 if reset_first else 1)
    assert after['servers'][0]['version'] == (2 if reset_first else 3)
    print('ENABLE_REAL_RESET_WAIT', reset_first, json.dumps(trace), '真实1.9改密与启用独立请求/连接，BEGIN重叠，第三连接核对。')

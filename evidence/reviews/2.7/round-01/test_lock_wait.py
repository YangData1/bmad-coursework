"""评审补查：请求真正等待SQLite写锁后重核当前管理权/目标版本。"""
from concurrent.futures import ThreadPoolExecutor
from threading import Event
import json
import time

import pytest
from app.data.database import opened, transaction
from app.services import servers as service
from test_membership_review import setup
from test_usage_registrations import usage
from test_server_correction import correction
from test_server_disabling import disabling, disable, snapshot


@pytest.mark.parametrize('change', ['demote', 'version'])
def test_real_sqlite_lock_wait_rechecks(disabling, app, monkeypatch, change):
    _, clients, accounts, sid, *_ = disabling
    with opened(app.config['DATABASE_PATH']) as db:
        db.execute("UPDATE accounts SET management_role='admin' WHERE id=?", (accounts[0]['id'],))
    before = snapshot(app)
    entered = Event()
    trace = []
    connections = []
    original = service.get_db

    def tracked():
        db = original()
        connections.append(db)
        def callback(sql):
            if sql in ['BEGIN IMMEDIATE', 'ROLLBACK', 'COMMIT']:
                trace.append(dict(sql=sql, connection=id(db), ns=time.monotonic_ns()))
            if sql == 'BEGIN IMMEDIATE':
                entered.set()
        db.set_trace_callback(callback)
        return db

    monkeypatch.setattr(service, 'get_db', tracked)
    with ThreadPoolExecutor(max_workers=1) as pool:
        with opened(app.config['DATABASE_PATH']) as blocker, transaction(blocker):
            request = pool.submit(disable, clients[0], sid)
            assert entered.wait(10)
            assert not request.done()
            if change == 'demote':
                blocker.execute("UPDATE accounts SET management_role='member',demotion_seq=demotion_seq+1 WHERE id=?", (accounts[0]['id'],))
            else:
                blocker.execute('UPDATE servers SET version=version+1 WHERE id=?', (sid,))
            before_release = time.monotonic_ns()
        result = request.result(15)
    assert result.json['code'] == ('FORBIDDEN' if change == 'demote' else 'VERSION_CONFLICT')
    after = snapshot(app)
    expected = json.loads(json.dumps(before))
    if change == 'demote':
        account = next(a for a in expected['accounts'] if a['id'] == accounts[0]['id'])
        account['management_role'] = 'member'
        account['demotion_seq'] += 1
    else:
        next(s for s in expected['servers'] if s['id'] == sid)['version'] += 1
    assert after == expected
    assert trace[0]['sql'] == 'BEGIN IMMEDIATE' and trace[0]['ns'] < before_release
    assert trace[-1]['sql'] == 'ROLLBACK'
    for db in connections:
        with pytest.raises(Exception):
            db.execute('SELECT 1')
    print('REVIEW_REAL_LOCK_WAIT', json.dumps(dict(change=change, code=result.json['code'], trace=trace,
        blocker_connection=id(blocker), third_snapshot_exact=True, request_closed=True), ensure_ascii=False))

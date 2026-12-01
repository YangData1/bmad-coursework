"""NFR-2：三类各十轮真实并发；同库、独立Cookie/CSRF/连接、屏障和第三连接。"""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, get_ident
import json
import time

from app.data.database import opened
from app.services import usage_registrations as service
from test_auth import login
from test_membership_review import setup
from test_usage_registrations import usage, post, UNKNOWN, FUTURE
from test_servers import post as server_post


def test_nfr2_three_categories_ten_rounds_each(usage, app, monkeypatch):
    head, clients, accounts, _, _ = usage
    same = app.test_client()
    assert login(same, accounts[0]['login_name']).status_code == 200
    original = service.get_db
    rounds = []
    for category in ['A', 'B', 'C']:
        for number in range(1, 11):
            sid = server_post(head, {'name': f'虚构NFR2-{category}-{number}'}).json['data']['server']['id']
            prior = None
            if category == 'B':
                assert post(clients[0], sid, FUTURE).status_code == 201
                with opened(app.config['DATABASE_PATH']) as third:
                    prior = dict(third.execute('SELECT * FROM registrations WHERE server_id=?', (sid,)).fetchone())
            actors = [clients[0], clients[1] if category == 'C' else same]
            payloads = [FUTURE, UNKNOWN]
            tokens = [actor.get('/api/auth/csrf').json['data']['csrf_token'] for actor in actors]
            barrier = Barrier(2)
            connections, trace = [], []
            def synchronized():
                db = original()
                connections.append(db)  # 保持对象引用到第三连接核对后，防止id复用造成假证据。
                identity = id(db)
                trace.append({'thread': get_ident(), 'connection': identity, 'phase': 'connected', 'ns': time.monotonic_ns()})
                def observe(sql):
                    if sql in ['BEGIN IMMEDIATE', 'COMMIT', 'ROLLBACK']:
                        trace.append({'connection': identity, 'phase': sql, 'ns': time.monotonic_ns()})
                db.set_trace_callback(observe)
                barrier.wait(timeout=10)
                return db
            monkeypatch.setattr(service, 'get_db', synchronized)
            def submit(index):
                started = time.monotonic_ns()
                response = actors[index].post(f'/api/servers/{sid}/registrations', json=payloads[index],
                                             headers={'X-CSRFToken': tokens[index]})
                return {'actor': index, 'started_ns': started, 'finished_ns': time.monotonic_ns(),
                        'status': response.status_code, 'code': response.json['code'], 'data': response.json.get('data')}
            try:
                with ThreadPoolExecutor(max_workers=2) as pool:
                    futures = [pool.submit(submit, index) for index in range(2)]
                    results = [future.result(timeout=15) for future in futures]
            finally:
                monkeypatch.setattr(service, 'get_db', original)
            assert len(connections) == len({id(c) for c in connections}) == 2
            assert len({t['thread'] for t in trace if t['phase'] == 'connected'}) == 2
            assert max(r['started_ns'] for r in results) < min(r['finished_ns'] for r in results)
            assert max(t['ns'] for t in trace if t['phase'] == 'connected') < min(r['finished_ns'] for r in results)
            with opened(app.config['DATABASE_PATH']) as third:
                assert id(third) not in {id(c) for c in connections}
                saved = [dict(row) for row in third.execute('SELECT * FROM registrations WHERE server_id=?', (sid,))]
                assert not third.execute('PRAGMA foreign_key_check').fetchall()
                third_id = id(third)
            if category == 'A':
                assert sorted(r['status'] for r in results) == [201, 409]
                assert len(saved) == 1
            elif category == 'B':
                assert [r['status'] for r in results] == [409, 409]
                assert saved == [prior]
            else:
                assert [r['status'] for r in results] == [201, 201]
                assert len(saved) == 2 and {row['account_id'] for row in saved} == {a['id'] for a in accounts[:2]}
            for result in results:
                assert result['code'] == ('REGISTRATION_CREATED' if result['status'] == 201 else 'REGISTRATION_EXISTS')
                public = result['data']['registration']
                stored = next(row for row in saved if row['id'] == public['id'])
                assert service.serialize(stored) == public
                assert stored['server_id'] == sid and stored['ended_at'] is None and stored['end_kind'] is None
                if result['status'] == 201:
                    assert stored['estimate_kind'] == payloads[result['actor']]['estimate_kind']
                    assert (service.iso(stored['expected_end_at']) if stored['expected_end_at'] is not None else None) == (
                        None if result['actor'] == 1 else '2090-01-01T19:04:05.123Z')
                    assert stored['account_id'] == accounts[result['actor'] if category == 'C' else 0]['id']
                else:
                    assert stored['account_id'] == accounts[0]['id']
            record = {'category': category, 'round': number, 'file_database': True, 'server_id': sid,
                      'trace': trace, 'responses': results, 'third_connection': third_id, 'stored': saved, 'passed': True}
            rounds.append(record)
            print('NFR2 ' + json.dumps(record, ensure_ascii=False))
    assert len(rounds) == 30 and all(r['passed'] for r in rounds)

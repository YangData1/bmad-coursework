"""默认SQLite日志：先建立读快照时写提交等待；先写提交时新读取见当前状态。"""
from concurrent.futures import ThreadPoolExecutor
from threading import Event, current_thread
from time import monotonic_ns
import json

import pytest

from app.data import database
from app.services import usage_registrations as service
from test_membership_review import setup
from test_membership_revocation import revoke
from test_member_profile import post as profile_post
from test_email_change import start as email_start, post as email_post, binding
from test_password_reset import grant, complete
from test_usage_registrations import usage, post, rows
from test_shared_server_plans import shared, detail


@pytest.mark.parametrize('change', ['revoke_reader', 'reset_reader', 'create', 'profile', 'email'])
@pytest.mark.parametrize('snapshot_first', [True, False])
def test_same_snapshot_authorization_query_and_real_write_orders(shared, app, monkeypatch, change, snapshot_first):
    head, clients, accounts, sid, _ = shared
    observer = clients[2]
    original = detail(observer, sid)
    before = rows(app)
    # 密码哈希/邮件准备在读快照之前，写入仍调用正式完成API。
    if change == 'reset_reader':
        reset = app.test_client()
        _, _, capability = grant(app, reset, accounts[2]['email'])
    if change == 'email':
        flow, code = email_start(app, clients[0], 'snapshot-current23@example.org')
    ready, release, committing = Event(), Event(), Event()
    traces, connections = [], []
    connect, require = database.connect, service.require_scope

    def traced(*args, **kwargs):
        db = connect(*args, **kwargs)
        connections.append(db)  # 保持对象引用防止id复用，最终以第三独立连接核对。
        def record(sql):
            thread = current_thread().name
            traces.append(dict(connection=id(db), thread=thread, at_ns=monotonic_ns(), sql=sql.split()[0] if sql else '',
                               begin=sql if sql.startswith('BEGIN') else None))
            if thread.startswith('writer23') and sql == 'COMMIT':
                committing.set()
        db.set_trace_callback(record)
        return db

    def held_require(db, scope):
        if not current_thread().name.startswith('reader23'):
            return require(db, scope)
        if snapshot_first:
            result = require(db, scope)  # 第一次实际SELECT建立快照；暂停在授权后、数据查询前。
            ready.set(); assert release.wait(15)
            return result
        ready.set(); assert release.wait(15)  # BEGIN已发出但还未SELECT；不把BEGIN误作已建立快照。
        return require(db, scope)

    monkeypatch.setattr(database, 'connect', traced)
    monkeypatch.setattr(service, 'require_scope', held_require)

    def write():
        if change == 'revoke_reader': return revoke(head, accounts[2]['id'])
        if change == 'reset_reader': return complete(reset, capability)
        if change == 'create': return post(clients[2], sid)
        if change == 'profile': return profile_post(head, accounts[0]['id'], 'SnapshotChanged23', '虚构一致快照组23')
        return email_post(clients[0], 'complete', binding(flow, code))

    with ThreadPoolExecutor(max_workers=1, thread_name_prefix='reader23') as reader_pool, \
         ThreadPoolExecutor(max_workers=1, thread_name_prefix='writer23') as writer_pool:
        reading = reader_pool.submit(observer.get, f'/api/servers/{sid}')
        try:
            assert ready.wait(15)
            writing = writer_pool.submit(write)
            assert committing.wait(15)
            if snapshot_first:
                assert not writing.done(), '读快照未释放时默认日志写提交应等待'
                release.set()
                read_result = reading.result(15)
                write_result = writing.result(15)
                assert read_result.status_code == 200
                assert read_result.json['data']['plans'] == original['plans']
            else:
                write_result = writing.result(15)
                release.set()
                read_result = reading.result(15)
            assert write_result.status_code == (201 if change == 'create' else 200)
        finally:
            release.set()
    monkeypatch.setattr(service, 'require_scope', require)
    current = observer.get(f'/api/servers/{sid}')
    if change in ['revoke_reader', 'reset_reader']:
        expected = 403 if change == 'revoke_reader' else 401
        assert current.status_code == expected and not current.json.get('data')
        if not snapshot_first:
            assert read_result.status_code == expected and not read_result.json.get('data')
        assert rows(app) == before
    else:
        assert current.status_code == 200
        plans = current.json['data']['plans']
        if change == 'create':
            assert len(plans) == 3 and plans[-1]['account_id'] == accounts[2]['id']
            assert rows(app)[:2] == before
        elif change == 'profile':
            assert plans[0]['platform_account'] == 'SnapshotChanged23' and plans[0]['research_group'] == '虚构一致快照组23'
            assert plans[0]['email'] == accounts[0]['email'] and rows(app) == before
        else:
            assert plans[0]['email'] == 'snapshot-current23@example.org'
            assert plans[0]['platform_account'] == 'Platform14_0' and rows(app) == before
        if not snapshot_first:
            assert read_result.json['data']['plans'] == plans
    read_trace = [t for t in traces if t['thread'].startswith('reader23')]
    writer_ids = {t['connection'] for t in traces if t['thread'].startswith('writer23')}
    reader_ids = {t['connection'] for t in read_trace}
    assert len(reader_ids) == 1 and writer_ids and reader_ids.isdisjoint(writer_ids)
    assert all(t['sql'] not in ['INSERT', 'UPDATE', 'DELETE', 'REPLACE'] and t['begin'] != 'BEGIN IMMEDIATE' for t in read_trace)
    assert any(t['sql'] in ['COMMIT', 'ROLLBACK'] for t in read_trace)
    with database.opened(app.config['DATABASE_PATH']) as third:
        assert id(third) not in reader_ids | writer_ids
        assert not third.execute('PRAGMA foreign_key_check').fetchall()
    # 记录事务与连接事实，SQL只记动词和BEGIN模式，不记录凭据或邮箱验证能力。
    print('SNAPSHOT23 ' + json.dumps(dict(change=change, snapshot_first=snapshot_first, read_status=read_result.status_code,
          write_status=write_result.status_code, new_read_status=current.status_code, third_connection=id(third), traces=traces), ensure_ascii=False))

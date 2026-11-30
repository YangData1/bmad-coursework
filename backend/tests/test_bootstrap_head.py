"""T-02：正常前置走原注册/登录/申请；异常fixture明确独立说明。"""

from concurrent.futures import ThreadPoolExecutor, TimeoutError
import json
from pathlib import Path
import shutil
import sqlite3
from threading import Barrier, Event

import pytest

from app import create_app
from app.config import ConfigurationError
from app.data.database import opened, transaction
from app.data.migrations import MIGRATIONS, upgrade, validate, scripts
from app.services import administration as service
from app.services.runtime import require_head
from test_auth import register, login, auth_post
from test_registration import DETAILS

PLATFORM = 'Fictional_T02_Platform'
GROUP = '明确虚构T02课题组'
SOURCE = '虚构隔离演示；依据本人测试申请核对，不代表现实管理员参与'
TABLES = ('accounts', 'membership_applications', 'verified_profiles', 'administration_head', 'email_flows', 'email_challenges')


@pytest.fixture(autouse=True)
def isolate_local_config(monkeypatch, tmp_path):
    # 正常工厂验证也不读取个人config.toml。
    import app.config as config
    monkeypatch.setattr(config, 'PROJECT_ROOT', tmp_path)


def post_application(client, platform=PLATFORM):
    token = client.get('/api/auth/csrf').json['data']['csrf_token']
    return client.post('/api/me/membership-application', json=dict(platform_account=platform, research_group=GROUP, expected_version=None), headers={'X-CSRFToken': token})


def prepare(app, client, name='User_甲', email='fictional@example.org', platform=PLATFORM):
    account = register(app, client, login_name=name, email=email)
    assert login(client, name).status_code == 200
    assert post_application(client, platform).status_code == 200
    return account


def initialize(db, **changes):
    values = dict(application_version=1, platform_account=PLATFORM, research_group=GROUP, verification_source=SOURCE)
    values.update(changes)
    return service.initialize(db, 'bootstrap', DETAILS['login_name'], **values)


def snapshot(path):
    with opened(path) as db:
        return {t: [tuple(r) for r in db.execute('SELECT * FROM ' + t)] for t in TABLES}


def cli_args(**changes):
    args = dict(login=DETAILS['login_name'], application_version='1', platform_account=PLATFORM, research_group=GROUP, verification_source=SOURCE)
    args.update(changes)
    return ['bootstrap-head', *[v for k, value in args.items() for v in ('--' + k.replace('_', '-'), value)], '--confirm']


def normal(app, mode='development', **changes):
    # 只指向test工厂已建立的临时库；屏蔽本机SMTP值，不触碰个人库。
    return create_app(dict(APP_MODE=mode, DATABASE_PATH=app.config['DATABASE_PATH'],
                           SECRET_KEY=app.config['SECRET_KEY'], OTP_HMAC_KEY=app.config['OTP_HMAC_KEY'],
                           SMTP_HOST='', SMTP_USERNAME='', SMTP_FROM='', SMTP_APP_PASSWORD='', **changes))


def test_first_bootstrap_original_identity_normal_start_login_and_logout(app, client):
    account = prepare(app, client)
    before = snapshot(app.config['DATABASE_PATH'])
    app.config['APP_MODE'] = 'bootstrap'
    result = app.test_cli_runner().invoke(args=cli_args())
    assert result.exit_code == 0, result.output
    assert '初始化成功' in result.output and SOURCE in result.output
    after = snapshot(app.config['DATABASE_PATH'])
    with opened(app.config['DATABASE_PATH']) as db:
        saved = dict(db.execute('SELECT * FROM accounts').fetchone())
        for key in account.keys() - {'membership_status', 'management_role'}:
            assert saved[key] == account[key]
        assert saved['membership_status'] == 'active' and saved['management_role'] == 'admin'
        application = db.execute('SELECT * FROM membership_applications').fetchone()
        profile = db.execute('SELECT * FROM verified_profiles').fetchone()
        assert application['status'] == 'approved' and application['version'] == 2
        assert application['reviewer_id'] == profile['verified_by'] == account['id']
        assert application['reviewed_at'] == profile['verified_at']
        assert profile['platform_key'] == PLATFORM and profile['research_group'] == GROUP
        assert tuple(db.execute('SELECT * FROM administration_head').fetchone()) == (1, account['id'], 1)
        require_head(db)
    assert before['email_flows'] == after['email_flows'] and before['email_challenges'] == after['email_challenges']
    ctx = client.get('/api/auth/context').json['data']
    assert ctx['account']['role'] == 'head' and ctx['permissions']['head'] is False
    running = normal(app)
    for identifier in [DETAILS['login_name'], DETAILS['email']]:
        current = running.test_client()
        assert login(current, identifier).json['data']['account']['account_id'] == account['id']
        ctx = current.get('/api/auth/context').json['data']
        assert ctx['account']['role'] == 'head'
        assert all(ctx['permissions'].values())
        assert current.get('/api/me/membership-application').json['data']['application']['status'] == 'approved'
        assert auth_post(current, 'logout').status_code == 200
        assert current.get('/api/auth/context').status_code == 401
    # 已交付成员及服务器清单，但匿名仍不能读取；角色交接未实现。
    assert running.test_client().get('/api/management/members').status_code == 401
    assert running.test_client().get('/api/servers').status_code == 401
    for route in ['/api/management/head/transfer']:
        assert running.test_client().get(route).status_code == 404
    print('T02-C1/C2/C4：原API注册/登录/申请→CLI一次引导→关闭bootstrap正常工厂→双入口原密码同ID→退出；第三连接核对四对象。')


@pytest.mark.parametrize('case,code', [
    ('unknown', 'ACCOUNT_NOT_FOUND'), ('unfinished', 'ACCOUNT_NOT_FOUND'),
    ('unverified', 'EMAIL_NOT_VERIFIED'), ('unbound', 'EMAIL_NOT_VERIFIED'),
    ('wrong_email', 'EMAIL_NOT_VERIFIED'), ('no_application', 'APPLICATION_REQUIRED'),
    ('rejected', 'APPLICATION_STATE_CONFLICT'), ('old_version', 'APPLICATION_VERSION_CONFLICT'),
    ('platform_mismatch', 'VERIFICATION_MISMATCH'), ('group_mismatch', 'VERIFICATION_MISMATCH'),
    ('platform_conflict', 'PLATFORM_ACCOUNT_LINKED'), ('blank_platform', 'VERIFICATION_REQUIRED'),
    ('blank_group', 'VERIFICATION_REQUIRED'), ('blank_source', 'VERIFICATION_REQUIRED'),
    ('missing_version', 'APPLICATION_VERSION_REQUIRED'),
])
def test_refusal_branches_no_partial_writes(app, client, case, code):
    changes = {}
    if case == 'unfinished':
        from test_registration import start
        start(app, client)  # 尚未消费验证码，不能当已注册账号。
    elif case == 'no_application':
        register(app, client); login(client)
    elif case != 'unknown':
        account = prepare(app, client)
        # 下列SQL只用于异常/冲突注入，不冒充真实注册、申请或现实核对。
        with opened(app.config['DATABASE_PATH']) as db:
            if case == 'unverified': db.execute('UPDATE email_challenges SET consumed_at=NULL')
            if case == 'unbound': db.execute('UPDATE email_flows SET account_id=NULL')
            if case == 'wrong_email': db.execute("UPDATE email_flows SET target_email_key='other@example.org'")
            if case == 'rejected': db.execute("UPDATE membership_applications SET status='rejected',reason='异常fixture',reviewer_id=?,reviewed_at=1", (account['id'],))
        if case == 'old_version': changes['application_version'] = 2
        if case == 'platform_mismatch': changes['platform_account'] = 'different'
        if case == 'group_mismatch': changes['research_group'] = 'different'
        if case == 'blank_platform': changes['platform_account'] = ' '
        if case == 'blank_group': changes['research_group'] = ' '
        if case == 'blank_source': changes['verification_source'] = ' '
        if case == 'missing_version': changes['application_version'] = None
        if case == 'platform_conflict':
            other = register(app, app.test_client(), login_name='Other_乙', email='other@example.org')
            with opened(app.config['DATABASE_PATH']) as db:
                db.execute('INSERT INTO verified_profiles VALUES(?,?,?,?,1,?,1)', (other['id'], PLATFORM, PLATFORM, '明确标注冲突fixture', other['id']))
    before = snapshot(app.config['DATABASE_PATH'])
    with opened(app.config['DATABASE_PATH']) as db, pytest.raises(service.BootstrapError) as failure:
        initialize(db, **changes)
    assert failure.value.code == code
    assert snapshot(app.config['DATABASE_PATH']) == before


@pytest.mark.parametrize('mode', ['test', 'development', 'demo'])
def test_explicit_bootstrap_required(app, client, mode):
    prepare(app, client)
    before = snapshot(app.config['DATABASE_PATH'])
    with opened(app.config['DATABASE_PATH']) as db, pytest.raises(service.BootstrapError, match='显式'):
        service.initialize(db, mode, DETAILS['login_name'], application_version=1, platform_account=PLATFORM, research_group=GROUP, verification_source=SOURCE)
    assert snapshot(app.config['DATABASE_PATH']) == before


def test_interactive_cancel_and_required_confirmation_fields(app, client):
    prepare(app, client); app.config['APP_MODE'] = 'bootstrap'
    before = snapshot(app.config['DATABASE_PATH'])
    cancelled = app.test_cli_runner().invoke(args=['bootstrap-head', '--login', DETAILS['login_name']], input=f'1\n{PLATFORM}\n{GROUP}\n{SOURCE}\nn\n')
    assert cancelled.exit_code != 0
    missing = app.test_cli_runner().invoke(args=['bootstrap-head', '--login', DETAILS['login_name'], '--confirm'])
    assert missing.exit_code != 0 and 'VERIFICATION_REQUIRED' in missing.output
    assert snapshot(app.config['DATABASE_PATH']) == before


def test_existing_head_refuses_repeat_and_replacement(app, client):
    prepare(app, client)
    prepare(app, app.test_client(), 'Other_乙', 'other@example.org', 'OtherPlatform')
    app.config['APP_MODE'] = 'bootstrap'
    assert app.test_cli_runner().invoke(args=cli_args()).exit_code == 0
    before = snapshot(app.config['DATABASE_PATH'])
    for name, platform in [(DETAILS['login_name'], PLATFORM), ('Other_乙', 'OtherPlatform')]:
        result = app.test_cli_runner().invoke(args=cli_args(login=name, platform_account=platform))
        assert result.exit_code != 0 and 'HEAD_EXISTS' in result.output
    assert snapshot(app.config['DATABASE_PATH']) == before


@pytest.mark.parametrize('stage', ['save_profile', 'activate', 'approve', 'establish'])
def test_each_midpoint_failure_rolls_back_all_objects(app, client, monkeypatch, stage):
    prepare(app, client)
    before = snapshot(app.config['DATABASE_PATH'])
    original = getattr(service.data, stage)
    def fail(*args):
        original(*args)
        raise RuntimeError('测试故障注入')
    monkeypatch.setattr(service.data, stage, fail)
    with opened(app.config['DATABASE_PATH']) as db:
        with pytest.raises(RuntimeError, match='故障'):
            initialize(db)
        assert not db.in_transaction
    assert snapshot(app.config['DATABASE_PATH']) == before


@pytest.mark.parametrize('round_number', range(3))
def test_two_independent_connections_first_bootstrap_one_winner(app, client, round_number):
    a = prepare(app, client)
    b = prepare(app, app.test_client(), 'Other_乙', 'other@example.org', 'OtherPlatform')
    barrier = Barrier(2); connections = []
    def attempt(name, platform):
        with opened(app.config['DATABASE_PATH']) as db:
            connections.append(id(db))
            barrier.wait(timeout=10)
            try:
                result = service.initialize(db, 'bootstrap', name, application_version=1, platform_account=platform, research_group=GROUP, verification_source=SOURCE)
                return ('OK', result['account_id'])
            except service.BootstrapError as error:
                return (error.code, None)
    with ThreadPoolExecutor(max_workers=2) as pool:
        pending = [pool.submit(attempt, DETAILS['login_name'], PLATFORM), pool.submit(attempt, 'Other_乙', 'OtherPlatform')]
        results = [f.result(timeout=15) for f in pending]
    assert len(set(connections)) == 2
    assert sorted(r[0] for r in results) == ['HEAD_EXISTS', 'OK']
    winner = next(r[1] for r in results if r[0] == 'OK')
    with opened(app.config['DATABASE_PATH']) as third:
        assert third.execute('SELECT account_id FROM administration_head').fetchone()[0] == winner
        assert third.execute('SELECT count(*) FROM verified_profiles').fetchone()[0] == 1
        assert third.execute("SELECT count(*) FROM accounts WHERE management_role='admin' AND membership_status='active'").fetchone()[0] == 1
        assert third.execute("SELECT count(*) FROM membership_applications WHERE status='approved'").fetchone()[0] == 1
        assert third.execute("SELECT management_role FROM accounts WHERE id=?", (b['id'] if winner == a['id'] else a['id'],)).fetchone()[0] == 'member'
    print(json.dumps(dict(round=round_number, independent_connections=connections, outcomes=results, third_connection_checked=True)))


def test_waiting_initializer_rechecks_profile_after_lock(app, client):
    prepare(app, client)
    other = register(app, app.test_client(), login_name='Other_乙', email='other@example.org')
    entered = Event()
    def waiting():
        with opened(app.config['DATABASE_PATH']) as db:
            db.set_trace_callback(lambda sql: entered.set() if sql == 'BEGIN IMMEDIATE' else None)
            with pytest.raises(service.BootstrapError) as failure: initialize(db)
            return failure.value.code
    with ThreadPoolExecutor(max_workers=1) as pool:
        with opened(app.config['DATABASE_PATH']) as writer, transaction(writer):
            future = pool.submit(waiting)
            assert entered.wait(10)
            with pytest.raises(TimeoutError): future.result(timeout=.05)
            writer.execute('INSERT INTO verified_profiles VALUES(?,?,?,?,1,?,1)', (other['id'], PLATFORM, PLATFORM, '锁等待冲突fixture', other['id']))
        assert future.result(timeout=10) == 'PLATFORM_ACCOUNT_LINKED'
    with opened(app.config['DATABASE_PATH']) as third:
        assert third.execute('SELECT count(*) FROM administration_head').fetchone()[0] == 0
        assert third.execute("SELECT count(*) FROM membership_applications WHERE status='approved'").fetchone()[0] == 0


@pytest.mark.parametrize('sql', [
    'DELETE FROM administration_head', 'UPDATE administration_head SET account_id=NULL',
    'UPDATE administration_head SET account_id=999', 'UPDATE administration_head SET slot=2',
    'UPDATE administration_head SET version=0',
    "UPDATE accounts SET management_role='member' WHERE id=1",
    "UPDATE accounts SET membership_status='revoked',management_role='member' WHERE id=1",
    'DELETE FROM accounts WHERE id=1', 'UPDATE accounts SET id=99 WHERE id=1',
    'INSERT OR REPLACE INTO administration_head VALUES(1,1,2)',
    "INSERT OR REPLACE INTO accounts(id,login_name,login_key,email,email_key,password_hash,created_at) VALUES(1,'x','x','x@example.org','x@example.org','fixture',1)",
])
def test_database_guards_prevent_empty_or_invalid_head(app, client, sql):
    prepare(app, client)
    with opened(app.config['DATABASE_PATH']) as db: initialize(db)
    before = snapshot(app.config['DATABASE_PATH'])
    with opened(app.config['DATABASE_PATH']) as db:
        with pytest.raises(sqlite3.IntegrityError): db.execute(sql)
        require_head(db)
    assert snapshot(app.config['DATABASE_PATH']) == before


def test_head_cannot_point_to_ordinary_account_or_duplicate_slot(app, client):
    prepare(app, client)
    with opened(app.config['DATABASE_PATH']) as db:
        for sql in ['INSERT INTO administration_head VALUES(1,1,1)', 'INSERT INTO administration_head VALUES(1,999,1)']:
            with pytest.raises(sqlite3.IntegrityError): db.execute(sql)
        initialize(db)
        with pytest.raises(sqlite3.IntegrityError): db.execute('INSERT INTO administration_head VALUES(2,1,1)')


@pytest.mark.parametrize('mode', ['development', 'demo'])
def test_missing_and_invalid_head_startup_refuses(app, client, mode):
    prepare(app, client)
    with pytest.raises(ConfigurationError, match='主管理员'): normal(app, mode)
    with opened(app.config['DATABASE_PATH']) as db:
        initialize(db)
        # 故障fixture专门移除触发器模拟外部破坏；产品没有此入口。
        db.execute('DROP TRIGGER head_account_update_guard')
        db.execute("UPDATE accounts SET management_role='member' WHERE id=1")
    with pytest.raises(ConfigurationError, match='主管理员'): normal(app, mode)


def test_running_mode_identity_rejects_corruption_without_data(app, client):
    prepare(app, client)
    with opened(app.config['DATABASE_PATH']) as db: initialize(db)
    running = normal(app); current = running.test_client()
    assert login(current).status_code == 200
    with opened(app.config['DATABASE_PATH']) as db:
        db.execute('DROP TRIGGER head_delete_guard'); db.execute('DELETE FROM administration_head')
    result = current.get('/api/auth/context')
    assert result.status_code == 503 and result.json['code'] == 'HEAD_INVALID'
    assert not result.json.get('data')


def test_0003_upgrade_backup_restore_and_preserved_identity(tmp_path):
    chain = tmp_path / 'old-chain'; chain.mkdir()
    for p in sorted(MIGRATIONS.glob('*.sql'))[:3]: shutil.copy2(p, chain / p.name)
    path = tmp_path / 'old.sqlite3'; upgrade(path, directory=chain)
    with opened(path) as db:
        # 迁移测试fixture：只核验已有业务数据保留，不称真实注册/核对。
        db.execute("INSERT INTO accounts(id,login_name,login_key,email,email_key,password_hash,created_at) VALUES(7,'虚构','虚构','fictional@example.org','fictional@example.org','fictional-hash',1)")
        before = [tuple(r) for r in db.execute('SELECT * FROM accounts')]
        history = [tuple(r) for r in db.execute('SELECT * FROM schema_migrations')]
    result = upgrade(path)
    assert result['version'] == len(scripts()) and result['applied'] == len(scripts()) - 3
    with opened(result['backup']) as backup:
        assert validate(backup, chain) == 3
        assert [tuple(r) for r in backup.execute('SELECT * FROM accounts')] == before
    with opened(path) as db:
        assert validate(db) == len(scripts())
        assert [tuple(r) for r in db.execute('SELECT * FROM accounts')] == before
        assert [tuple(r) for r in db.execute('SELECT * FROM schema_migrations WHERE version<4')] == history
    restored = tmp_path / 'restored.sqlite3'
    with opened(path) as db, opened(restored, create=True) as dest: db.backup(dest)
    with opened(restored) as db: assert validate(db) == len(scripts())
    assert b'\r' not in (MIGRATIONS / '0004_administration_head.sql').read_bytes()

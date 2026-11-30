"""Y修复阶段专用虚构运行器：不读取前阶段配置、登录资料或收件箱。"""

import sys
sys.dont_write_bytecode = True
import lab_runtime as lab
from app import create_app
import app.config as app_config
from app.data.database import opened, transaction
from app.data.migrations import upgrade, validate
from app.infrastructure.mail import MockSMTP
import argparse
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import secrets

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / 'runtime/fix-01'
STAGE.mkdir(exist_ok=True)
DATABASE = STAGE / 'browser-attempt02.sqlite3'
CONFIG = STAGE / 'private-config-attempt02.json'
LOGIN = STAGE / 'private-login-attempt02.json'


def now():
    stamp = datetime.now(timezone(timedelta(hours=8)))
    if stamp.date().isoformat() != '2026-11-29':
        raise RuntimeError('已达到同日边界，停止。')
    return stamp.isoformat()


def output(name, value):
    (STAGE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')


def application(mode='demo'):
    # 只读本阶段由prepare新建的配置；不调用lab.config()/lab.application()。
    settings = json.loads(CONFIG.read_text(encoding='utf-8'))
    assert settings.pop('fictional_fix01') is True
    empty = STAGE / 'empty-config-root'; empty.mkdir(exist_ok=True)
    app_config.PROJECT_ROOT = empty
    app = create_app({'APP_MODE': mode, 'DATABASE_PATH': DATABASE,
                      **settings, 'FRONTEND_DIST': ROOT / 'runtime/fix-01/build',
                      'SMTP_CONFIGURED': False, 'MAIL_TRANSPORT': 'mock'})
    app.extensions['mail'] = MockSMTP()
    return app


def post(client, path, body, status=200):
    token = client.get('/api/auth/csrf').json['data']['csrf_token']
    response = client.post(path, json=body, headers={'X-CSRFToken': token})
    assert response.status_code == status, (path, response.status_code, response.json.get('code'))
    return response.json['data']


def prepare():
    now()
    if DATABASE.exists() or CONFIG.exists():
        raise RuntimeError('本阶段新库/配置已存在，拒绝prepare覆盖。')
    output(CONFIG.name, {'fictional_fix01': True, 'SECRET_KEY': secrets.token_hex(32), 'OTP_HMAC_KEY': secrets.token_hex(32)})
    upgrade(DATABASE)
    app = application('bootstrap')
    password = secrets.token_urlsafe(28)
    accounts, clients = [], []
    for index, name in enumerate(['Fix_主管', 'Fix_成员甲', 'Fix_成员乙', 'Fix_待审核']):
        client = app.test_client()
        flow = post(client, '/api/auth/register/start', {'login_name': name, 'email': f'fix01-{index}@example.org', 'password': password})
        # 验证码只来自内存Mock，绝不写证据或终端；沿用既有绑定契约。
        binding = lab.binding(flow, lab.code(app))
        post(client, '/api/auth/register/complete', binding)
        account = post(client, '/api/auth/login', {'identifier': name, 'password': password})['account']
        post(client, '/api/me/membership-application', {'platform_account': f'Fix01Platform{index}', 'research_group': f'明确虚构修复组{index}', 'expected_version': None})
        accounts.append({'login_name': name, 'account_id': account['account_id']}); clients.append(client)
    result = app.test_cli_runner().invoke(args=['bootstrap-head', '--login', accounts[0]['login_name'], '--application-version', '1',
        '--platform-account', 'Fix01Platform0', '--research-group', '明确虚构修复组0',
        '--verification-source', 'Y修复阶段新建虚构账号按本人申请核对，非现实人选', '--confirm'])
    assert result.exit_code == 0, '本阶段合法引导失败（不输出私有内容）'
    app.config['APP_MODE'] = 'development'
    for account in accounts[1:3]:
        post(clients[0], f'/api/management/members/applications/{account["account_id"]}/review', {'decision': 'approved', 'expected_version': 1, 'reason': ''})
    output(LOGIN.name, {'fictional_fix01': True, 'password': password, 'accounts': accounts})
    output('prepare-result.json', {'at': now(), 'result': 'passed', 'accounts': len(accounts), 'mock_smtp': True,
                                 'existing_credentials_read': False, 'blocked_events': lab.BLOCKED})
    print('本阶段全新虚构运行库准备成功：合法head、两名有效成员及待审核账号；未输出口令/验证码。')


def migrate():
    now()
    database = lab.checked_database('baseline.sqlite3')
    with opened(database) as db:
        before_version = db.execute('PRAGMA user_version').fetchone()[0]
        if before_version == 7:
            assert validate(db) == 7
            assert upgrade(database)['applied'] == 0
            print('本组虚构库已为版本7；重复迁移应用0项，不覆盖首次升级证据或备份。')
            return
        assert before_version == 6, '仅升级本组已有v6虚构库，不重复覆盖'
        tables = [row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        before = {table: [tuple(row) for row in db.execute('SELECT * FROM "' + table + '" ORDER BY rowid')] for table in tables}
        server_columns = [row['name'] for row in db.execute('PRAGMA table_info(servers)')]
    manual = STAGE / 'pre-migration-v6.sqlite3'
    if manual.exists():
        raise RuntimeError('阶段迁移前备份已存在，拒绝覆盖。')
    with opened(database) as source, opened(manual, create=True) as backup:
        source.backup(backup)
    result = upgrade(database)
    assert result['version'] == 7 and result['applied'] == 1 and result['backup'] is not None
    with opened(result['backup']) as backup:
        for table, rows in before.items():
            assert [tuple(row) for row in backup.execute('SELECT * FROM "' + table + '" ORDER BY rowid')] == rows
    with opened(database) as db:
        assert validate(db) == 7
        for table in tables:
            if table not in {'schema_migrations', 'servers'}:
                assert [tuple(row) for row in db.execute('SELECT * FROM "' + table + '" ORDER BY rowid')] == before[table]
        assert [tuple(row) for row in db.execute('SELECT * FROM schema_migrations WHERE version<=6 ORDER BY version')] == before['schema_migrations']
        after = [dict(row) for row in db.execute('SELECT * FROM servers ORDER BY id')]
        for old, new in zip(before['servers'], after, strict=True):
            assert tuple(new[key] for key in server_columns) == old
            assert new['enabled'] == 1 and new['version'] == 1 and new['updated_at'] == new['created_at']
        assert db.execute('PRAGMA foreign_key_check').fetchall() == []
    assert upgrade(database)['applied'] == 0
    assert lab.BLOCKED == []
    output('existing-v6-upgrade.json', {'at': now(), 'result': 'passed', 'before_version': 6, 'version': 7,
        'existing_server_count': len(after), 'original_ids_names_descriptions_accounts_profiles_head_preserved': True,
        'manual_backup': manual.relative_to(ROOT).as_posix(), 'automatic_backup': Path(result['backup']).relative_to(ROOT).as_posix(),
        'manual_backup_sha256': hashlib.sha256(manual.read_bytes()).hexdigest(),
        'backfill': 'enabled=1,version=1;updated_at=已有created_at；非重建历史修改事件',
        'idempotent': True, 'blocked_events': lab.BLOCKED})
    print(f'本组原v6虚构库停服备份升级核验通过：保留{len(after)}个已有清单项及原业务数据，版本7，重复迁移应用0项。')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'migrate', 'serve'])
    parser.add_argument('--mode', choices=['demo', 'development'], default='demo')
    parser.add_argument('--port', type=int, default=8041)
    args = parser.parse_args()
    now()
    if args.action == 'prepare': prepare()
    elif args.action == 'migrate': migrate()
    else:
        from waitress import serve
        print(f'Y修复专用虚构库/MockSMTP：127.0.0.1:{args.port}，模式{args.mode}', flush=True)
        serve(application(args.mode), host='127.0.0.1', port=args.port)

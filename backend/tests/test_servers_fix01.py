"""Y21-F01/Y21-E01：同一测试保留修前失败及修后重测。"""

from pathlib import Path
import shutil
import sqlite3

import pytest

from app.data.database import opened, transaction
from app.data.migrations import MIGRATIONS, upgrade, validate, scripts
from app.services.registration import iso
from test_servers import directory, post
from test_membership_review import setup


def test_y21_f01_saved_object_fields_and_another_member(directory, app):
    head, _, member, _, _ = directory
    response = post(head, {'name': '修复核验 原平台 A  B', 'description': '明确虚构说明'})
    assert response.status_code == 201
    server = response.json['data']['server']
    assert {'enabled', 'version', 'updated_at'} <= set(server), 'Y21-F01/Y21-E01：保存结果缺少原契约初始对象字段'
    assert server['enabled'] is True and server['version'] == 1
    assert isinstance(server['updated_at'], str) and server['updated_at'].endswith('Z')
    assert member.get('/api/servers').json['data']['servers'] == [server]
    with opened(app.config['DATABASE_PATH']) as db:
        saved = dict(db.execute('SELECT * FROM servers WHERE id=?', (server['id'],)).fetchone())
        assert saved['enabled'] == 1 and saved['version'] == 1
        assert type(saved['updated_at']) is int and saved['updated_at'] == saved['created_at']
        assert iso(saved['updated_at']) == server['updated_at']


def test_y21_f01_read_duplicate_and_other_create_never_mutate_saved_fields(directory, app):
    head, admin, member, _, _ = directory
    original = post(head, {'name': '保持 A  B', 'description': '原说明'}).json['data']['server']
    assert post(admin, {'name': ' 保持 A  B ', 'description': '不得覆盖'}).status_code == 409
    assert post(admin, {'name': '另一个服务器'}).status_code == 201
    for _ in range(3):
        assert member.get('/api/servers').json['data']['servers'][0] == original
    with opened(app.config['DATABASE_PATH']) as db:
        row = dict(db.execute('SELECT * FROM servers WHERE id=?', (original['id'],)).fetchone())
        assert {key: row[key] for key in ('id', 'name', 'description', 'enabled', 'version')} == {key: original[key] for key in ('id', 'name', 'description', 'enabled', 'version')}
        assert iso(row['updated_at']) == original['updated_at']


@pytest.mark.parametrize('extra', [{'enabled': False}, {'version': 99}, {'updated_at': 1}])
def test_y21_f01_initial_values_not_client_controlled(directory, app, extra):
    response = post(directory[0], {'name': '不能伪造初始字段', **extra})
    assert response.status_code == 422
    with opened(app.config['DATABASE_PATH']) as db:
        assert db.execute('SELECT count(*) FROM servers').fetchone()[0] == 0


def test_y21_f01_v6_upgrade_backup_history_preservation_and_idempotence(tmp_path):
    chain = tmp_path / 'v6-chain'; chain.mkdir()
    original_scripts = sorted(MIGRATIONS.glob('*.sql'))[:6]
    for file in original_scripts:
        shutil.copyfile(file, chain / file.name)
    path = tmp_path / 'legacy.sqlite3'
    assert upgrade(path, directory=chain)['version'] == 6
    with opened(path) as db, transaction(db):
        db.execute("INSERT INTO accounts(id,login_name,login_key,email,email_key,password_hash,created_at,membership_status,management_role) VALUES(7,'Fix_head','fix_head','fix-head@example.org','fix-head@example.org','fictional-fixture',123456,'active','admin')")
        db.execute("INSERT INTO verified_profiles VALUES(7,'Fix_platform','Fix_platform','明确虚构组',1,7,123456)")
        db.execute('INSERT INTO administration_head VALUES(1,7,1)')
        db.execute("INSERT INTO servers(id,name,description,created_by,created_at) VALUES(21,'历史 A  B','历史说明',7,123456)")
        before = {table: [tuple(row) for row in db.execute('SELECT * FROM ' + table)] for table in
                  ['accounts', 'verified_profiles', 'administration_head', 'schema_migrations', 'servers']}
    result = upgrade(path)
    assert result['version'] == len(scripts()) and result['applied'] == len(scripts()) - 6 and Path(result['backup']).is_file()
    with opened(result['backup']) as backup:
        assert validate(backup, chain) == 6
        for table, rows in before.items():
            assert [tuple(row) for row in backup.execute('SELECT * FROM ' + table)] == rows
    with opened(path) as db:
        assert validate(db) == len(scripts())
        for table in ['accounts', 'verified_profiles', 'administration_head']:
            assert [tuple(row) for row in db.execute('SELECT * FROM ' + table)] == before[table]
        assert [tuple(row) for row in db.execute('SELECT * FROM schema_migrations WHERE version<=6')] == before['schema_migrations']
        row = db.execute('SELECT * FROM servers WHERE id=21').fetchone()
        assert tuple(row)[:len(before['servers'][0])] == before['servers'][0]
        assert row['enabled'] == 1 and row['version'] == 1 and row['updated_at'] == row['created_at'] == 123456
        all_rows = [tuple(row) for row in db.execute('SELECT * FROM servers')]
    assert upgrade(path)['applied'] == 0
    with opened(path) as db:
        assert [tuple(row) for row in db.execute('SELECT * FROM servers')] == all_rows
        for sql in ["UPDATE servers SET enabled=2", "UPDATE servers SET version=0", "UPDATE servers SET updated_at=-1"]:
            with pytest.raises(sqlite3.IntegrityError):
                db.execute(sql)
        assert db.execute('PRAGMA foreign_key_check').fetchall() == []


def test_y21_f01_empty_initialization_and_repeat(tmp_path):
    path = tmp_path / 'empty.sqlite3'
    assert upgrade(path)['version'] == len(scripts())
    assert upgrade(path)['applied'] == 0
    with opened(path) as db:
        assert validate(db) == len(scripts())
        assert {'enabled', 'version', 'updated_at'} <= {row['name'] for row in db.execute('PRAGMA table_info(servers)')}
        assert db.execute('SELECT count(*) FROM servers').fetchone()[0] == 0

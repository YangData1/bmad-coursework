from pathlib import Path
import shutil
import sqlite3

import pytest

from app.data.database import opened
from app.data.migrations import MIGRATIONS, upgrade, validate


def test_v7_upgrade_backup_identity_relationships_idempotence_and_constraints(tmp_path):
    old = tmp_path / 'old-chain'; old.mkdir()
    for path in sorted(MIGRATIONS.glob('*.sql'))[:7]:
        shutil.copyfile(path, old / path.name)
    database = tmp_path / 'usage-v7.sqlite3'
    upgrade(database, directory=old)
    with opened(database) as db:
        db.execute("INSERT INTO accounts(login_name,login_key,email,email_key,password_hash,created_at) VALUES('虚构迁移','migration','migration@example.org','migration@example.org','fixture',1)")
        db.execute("INSERT INTO servers(name,description,created_by,created_at,updated_at) VALUES('虚构迁移服务器','原说明',1,1,1)")
        original = {table: [tuple(row) for row in db.execute(f'SELECT * FROM {table}')] for table in ['accounts', 'servers', 'schema_migrations']}
    result = upgrade(database)
    assert result['applied'] == 1 and result['version'] == 8 and Path(result['backup']).is_file()
    with opened(result['backup']) as backup:
        assert validate(backup, old) == 7
        assert not backup.execute("SELECT name FROM sqlite_master WHERE name='registrations'").fetchall()
    assert upgrade(database)['applied'] == 0
    with opened(database) as db:
        assert validate(db) == 8 and db.execute('PRAGMA foreign_keys').fetchone()[0] == 1
        for table in ['accounts', 'servers']:
            assert [tuple(row) for row in db.execute(f'SELECT * FROM {table}')] == original[table]
        assert [tuple(row) for row in db.execute('SELECT * FROM schema_migrations WHERE version<=7')] == original['schema_migrations']
        insert = "INSERT INTO registrations(account_id,server_id,estimate_kind,created_at,updated_at) VALUES(?,?,'unknown',1,1)"
        db.execute(insert, (1, 1))
        with pytest.raises(sqlite3.IntegrityError): db.execute(insert, (1, 1))
        for account, server in [(999, 1), (1, 999)]:
            with pytest.raises(sqlite3.IntegrityError): db.execute(insert, (account, server))
        with pytest.raises(sqlite3.IntegrityError): db.execute("UPDATE registrations SET estimate_kind='at'")
        with pytest.raises(sqlite3.IntegrityError): db.execute('UPDATE registrations SET ended_at=2')
        # 合法终态仅隔离数据前置，不声称结束业务已经实现。
        db.execute("UPDATE registrations SET ended_at=2,end_kind='self',ended_by=1 WHERE id=1")
        ended = dict(db.execute('SELECT * FROM registrations WHERE id=1').fetchone())
        db.execute(insert, (1, 1))
        assert dict(db.execute('SELECT * FROM registrations WHERE id=1').fetchone()) == ended
        assert db.execute('SELECT count(*) FROM registrations WHERE ended_at IS NULL').fetchone()[0] == 1
        with pytest.raises(sqlite3.IntegrityError): db.execute('DELETE FROM accounts WHERE id=1')
        with pytest.raises(sqlite3.IntegrityError): db.execute('DELETE FROM servers WHERE id=1')
        assert db.execute('PRAGMA foreign_key_check').fetchall() == []

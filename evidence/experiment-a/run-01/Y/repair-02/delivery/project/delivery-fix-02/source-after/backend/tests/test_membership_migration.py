"""原0002库升级，历史摘要/账号及备份保持；只使用临时文件。"""
import hashlib
import shutil
import sqlite3

import pytest

from app.data.database import opened
from app.data.migrations import MIGRATIONS, upgrade, validate, scripts


def test_0002_upgrade_preserves_old_account_hashes_backup_and_new_constraints(tmp_path):
    old_chain=tmp_path/'old-chain'; old_chain.mkdir()
    for name in ['0001_schema_metadata.sql','0002_registration.sql']:
        shutil.copy2(MIGRATIONS/name,old_chain/name)
    path=tmp_path/'old.sqlite3'; upgrade(path,directory=old_chain)
    with opened(path) as db:
        db.execute("INSERT INTO accounts(id,login_name,login_key,email,email_key,password_hash,created_at) VALUES(7,'Fixture','fixture','fictional@example.org','fictional@example.org','fictional-hash',1000)")
        before=[tuple(r) for r in db.execute('SELECT * FROM accounts')]
        history=[tuple(r) for r in db.execute('SELECT * FROM schema_migrations ORDER BY version')]
    result=upgrade(path)
    assert result['version']==len(scripts()) and result['applied']==len(scripts())-2
    with opened(result['backup']) as backup:
        assert validate(backup,old_chain)==2
        assert [tuple(r) for r in backup.execute('SELECT * FROM accounts')]==before
    with opened(path) as db:
        assert validate(db)==len(scripts())
        assert [tuple(r) for r in db.execute('SELECT * FROM accounts')]==before
        assert [tuple(r) for r in db.execute('SELECT * FROM schema_migrations WHERE version<3 ORDER BY version')]==history
        assert db.execute('PRAGMA foreign_keys').fetchone()[0]==1
        db.execute("INSERT INTO membership_applications(account_id,proposed_platform_account,proposed_research_group,status,version,submitted_at) VALUES(7,'X','虚构组','pending',1,1000)")
        for sql in ["INSERT INTO membership_applications(account_id,proposed_platform_account,proposed_research_group,status,version,submitted_at) VALUES(7,'Y','组','pending',1,1000)",
                    "INSERT INTO membership_applications(account_id,proposed_platform_account,proposed_research_group,status,version,submitted_at) VALUES(999,'Y','组','pending',1,1000)",
                    "UPDATE membership_applications SET status='rejected',reason=' ' WHERE account_id=7"]:
            with pytest.raises(sqlite3.IntegrityError): db.execute(sql)
        db.execute("INSERT INTO verified_profiles VALUES(7,'X','X','组',1,7,1000)")
        db.execute("INSERT INTO accounts(id,login_name,login_key,email,email_key,password_hash,created_at) VALUES(8,'Other','other','other@example.org','other@example.org','fictional-hash',1000)")
        with pytest.raises(sqlite3.IntegrityError): db.execute("INSERT INTO verified_profiles VALUES(8,'X','X','组',1,7,1000)")
        with pytest.raises(sqlite3.IntegrityError): db.execute('DELETE FROM accounts WHERE id=7')
    for version,digest,_ in history:
        script=next(MIGRATIONS.glob(f'{version:04d}_*.sql'))
        assert hashlib.sha256(script.read_bytes()).hexdigest()==digest
    assert b'\r' not in (MIGRATIONS/'0003_membership.sql').read_bytes()

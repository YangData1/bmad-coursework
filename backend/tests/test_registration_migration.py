import hashlib
import shutil
import subprocess

from app.data.database import opened
from app.data.migrations import MIGRATIONS, upgrade, validate, scripts


def test_real_0001_database_upgrade_backup_and_registration_constraints(tmp_path):
    old_chain=tmp_path/'old-migrations';old_chain.mkdir()
    original=MIGRATIONS/'0001_schema_metadata.sql'
    shutil.copy2(original,old_chain/original.name)
    path=tmp_path/'old.sqlite3'
    upgrade(path,directory=old_chain)
    with opened(path) as db:
        metadata=tuple(db.execute('SELECT * FROM schema_migrations').fetchone())
    result=upgrade(path)
    assert result['applied']==len(scripts())-1 and result['version']==len(scripts())
    assert hashlib.sha256(original.read_bytes()).hexdigest()==metadata[1]
    with opened(path) as db:
        assert tuple(db.execute('SELECT * FROM schema_migrations WHERE version=1').fetchone())==metadata
        assert validate(db)==len(scripts())
        assert {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}=={'schema_migrations','accounts','email_flows','email_challenges','membership_applications','verified_profiles','administration_head','reset_grants','servers','registrations'}
    with opened(result['backup']) as db:
        assert validate(db,old_chain)==1
    # 0001历史字节和SQL LF保护真实Git读取核对。
    baseline=subprocess.check_output(['git','show','8c3177de7754025502783871d8eae2a6eae4944c:backend/migrations/0001_schema_metadata.sql'])
    assert baseline==original.read_bytes()
    assert b'\r' not in (MIGRATIONS/'0002_registration.sql').read_bytes()

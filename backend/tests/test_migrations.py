from pathlib import Path
import shutil
import sqlite3

import pytest

from app import create_app
from app.data.database import opened, transaction
from app.data.migrations import MIGRATIONS, MigrationError, scripts, upgrade, validate


def chain_at(tmp_path):
    directory = tmp_path / "migrations"
    shutil.copytree(MIGRATIONS, directory)
    return directory


def test_empty_initialization_is_idempotent(tmp_path):
    path = tmp_path / "empty.sqlite3"
    assert upgrade(path)["applied"] == len(scripts())
    assert upgrade(path)["applied"] == 0
    with opened(path) as db:
        assert validate(db) == len(scripts())
        assert db.execute("PRAGMA user_version").fetchone()[0] == len(scripts())
        assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_upgrade_backs_up_and_preserves_existing_data(tmp_path):
    directory = chain_at(tmp_path)
    path = tmp_path / "old.sqlite3"
    upgrade(path, directory=directory)
    with opened(path) as db:
        original = tuple(db.execute("SELECT * FROM schema_migrations").fetchone())
    (directory / f"{len(scripts()) + 1:04d}_probe.sql").write_text("CREATE TABLE probe(id INTEGER PRIMARY KEY, value TEXT); INSERT INTO probe VALUES(1, 'fictional');", encoding="utf-8")
    result = upgrade(path, directory=directory)
    assert result["version"] == len(scripts()) + 1 and result["applied"] == 1
    with opened(path) as db:
        assert db.execute("SELECT value FROM probe").fetchone()[0] == "fictional"
        assert tuple(db.execute("SELECT * FROM schema_migrations WHERE version=1").fetchone()) == original
    with opened(result["backup"]) as backup:
        assert backup.execute("PRAGMA user_version").fetchone()[0] == len(scripts())
        assert backup.execute("SELECT name FROM sqlite_master WHERE name='probe'").fetchone() is None
        assert tuple(backup.execute("SELECT * FROM schema_migrations").fetchone()) == original


def test_migration_failure_rolls_back_schema_and_version(tmp_path):
    directory = chain_at(tmp_path)
    path = tmp_path / "failure.sqlite3"
    upgrade(path, directory=directory)
    (directory / f"{len(scripts()) + 1:04d}_broken.sql").write_text("CREATE TABLE partial(id INTEGER); INSERT INTO nonexistent VALUES(1);", encoding="utf-8")
    with pytest.raises(sqlite3.DatabaseError):
        upgrade(path, directory=directory)
    with opened(path) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == len(scripts())
        assert db.execute("SELECT count(*) FROM schema_migrations").fetchone()[0] == len(scripts())
        assert db.execute("SELECT name FROM sqlite_master WHERE name='partial'").fetchone() is None
        with pytest.raises(MigrationError, match="尚未完成"):
            validate(db, directory)
    # 修复尚未应用的脚本并重测；已应用脚本不得改写。
    (directory / f"{len(scripts()) + 1:04d}_broken.sql").write_text("CREATE TABLE recovered(id INTEGER);", encoding="utf-8")
    assert upgrade(path, directory=directory)["version"] == len(scripts()) + 1


def test_changed_applied_script_and_bad_version_refuse(tmp_path):
    directory = chain_at(tmp_path)
    path = tmp_path / "tampered.sqlite3"
    upgrade(path, directory=directory)
    script = next(directory.glob("*.sql"))
    script.write_text(script.read_text(encoding="utf-8") + "\n-- changed", encoding="utf-8")
    with pytest.raises(MigrationError, match="校验值"):
        upgrade(path, directory=directory)
    with opened(path) as db:
        db.execute("PRAGMA user_version=9")
        with pytest.raises(MigrationError):
            validate(db)


def test_startup_refuses_bad_hash(app):
    with opened(app.config["DATABASE_PATH"]) as db:
        db.execute("UPDATE schema_migrations SET script_hash=?", ("0" * 64,))
    with pytest.raises(MigrationError, match="校验值"):
        create_app({
            "APP_MODE": "bootstrap", "DATABASE_PATH": app.config["DATABASE_PATH"],
            "SECRET_KEY": "c" * 64, "OTP_HMAC_KEY": "d" * 64,
        })


def test_foreign_key_violation_and_nested_transaction(tmp_path):
    path = tmp_path / "fk-probe.sqlite3"
    upgrade(path)
    with opened(path) as db:
        db.execute("CREATE TABLE parent(id INTEGER PRIMARY KEY)")
        db.execute("CREATE TABLE child(parent_id INTEGER REFERENCES parent(id))")
        with pytest.raises(sqlite3.IntegrityError):
            db.execute("INSERT INTO child VALUES(123)")
        with transaction(db):
            with pytest.raises(RuntimeError, match="嵌套"):
                with transaction(db):
                    pass
        assert not db.in_transaction


@pytest.mark.parametrize("sql", ["CREATE TABLE partial(id); COMMIT;", "CREATE TABLE partial(id)"])
def test_unsafe_or_incomplete_script_rolls_back(tmp_path, sql):
    directory = chain_at(tmp_path)
    path = tmp_path / "unsafe.sqlite3"
    upgrade(path, directory=directory)
    (directory / f"{len(scripts()) + 1:04d}_unsafe.sql").write_text(sql, encoding="utf-8")
    with pytest.raises(MigrationError):
        upgrade(path, directory=directory)
    with opened(path) as db:
        assert db.execute("SELECT name FROM sqlite_master WHERE name='partial'").fetchone() is None


def test_unknown_database_and_number_gap_refuse(tmp_path):
    path = tmp_path / "unknown.sqlite3"
    with opened(path, create=True) as db:
        db.execute("CREATE TABLE unrelated(id INTEGER)")
    with pytest.raises(MigrationError, match="拒绝覆盖"):
        upgrade(path)
    directory = chain_at(tmp_path)
    (directory / f"{len(scripts()) + 2:04d}_gap.sql").write_text("SELECT 1;", encoding="utf-8")
    with pytest.raises(MigrationError, match="连续递增"):
        scripts(directory)

"""跨真实Git检出验证原有迁移摘要；所有Git对象/索引及数据均位于临时目录。"""

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from app.data.database import opened
from app.data.migrations import MIGRATIONS, MigrationError, upgrade, validate, scripts

ROOT = Path(__file__).resolve().parents[2]
SQL_PATH = "backend/migrations/0001_schema_metadata.sql"


def git_checkout(tmp_path, autocrlf, *, attributes=True, incoming_crlf=False, extra_sql=None):
    repo = tmp_path / "git"
    repo.mkdir()
    # 不读取/修改个人Git配置，也不触碰项目索引。复现Windows的CRLF偏好。
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    empty = tmp_path / "empty-config"
    empty.write_bytes(b"")
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=str(empty), GIT_ATTR_NOSYSTEM="1")

    def git(*args, data=None):
        return subprocess.check_output(
            ["git", "-C", str(repo), "-c", f"core.autocrlf={autocrlf}",
             "-c", "core.eol=crlf", "-c", f"core.attributesFile={empty}", *args],
            input=data, env=env, stderr=subprocess.PIPE,
        )

    git("init", "--quiet")
    attribute_file = ROOT / ".gitattributes"
    if attributes and attribute_file.exists():
        (repo / ".gitattributes").write_bytes(attribute_file.read_bytes())
    raw = (ROOT / SQL_PATH).read_bytes()
    if incoming_crlf:
        raw = raw.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    (repo / SQL_PATH).parent.mkdir(parents=True)
    (repo / SQL_PATH).write_bytes(raw)
    for migration in MIGRATIONS.glob("*.sql"):
        if migration.name != Path(SQL_PATH).name:
            (repo / "backend/migrations" / migration.name).write_bytes(migration.read_bytes())
    if extra_sql:
        (repo / "backend/migrations/0005_probe.sql").write_bytes(extra_sql)
    # 只在隔离仓库构造索引，不产生任何commit；add实际运行Git clean过滤。
    git("add", "--", *([".gitattributes"] if (repo / ".gitattributes").exists() else []), "backend/migrations")
    blob = git("show", f":{SQL_PATH}")
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    git("checkout-index", "--all", "--force", f"--prefix={checkout.as_posix()}/")
    actual = (checkout / SQL_PATH).read_bytes()
    details = {
        "autocrlf": autocrlf, "core_eol": "crlf", "attributes_enabled": attributes,
        "incoming_crlf": incoming_crlf,
        "source_sha256": hashlib.sha256((ROOT / SQL_PATH).read_bytes()).hexdigest(),
        "blob_sha256": hashlib.sha256(blob).hexdigest(),
        "checkout_sha256": hashlib.sha256(actual).hexdigest(),
        "checkout_crlf_count": actual.count(b"\r\n"),
    }
    return checkout, details


def metadata(path):
    with opened(path) as db:
        return [tuple(row) for row in db.execute("SELECT * FROM schema_migrations ORDER BY version")]


def start_checked_out_app(checkout, database):
    # Python应用源码直接复制；关键SQL必须来自上方真实checkout-index。
    shutil.copytree(ROOT / "backend/app", checkout / "backend/app", ignore=shutil.ignore_patterns("__pycache__"))
    env = {key: value for key, value in os.environ.items() if not key.startswith("SMTP_")}
    env.update(PYTHONPATH=str(checkout / "backend"), PYTHONIOENCODING="utf-8")
    settings = {"APP_MODE": "bootstrap", "DATABASE_PATH": str(database),
                "SECRET_KEY": "test-signing-key-" * 4, "OTP_HMAC_KEY": "test-otp-key-" * 5}
    code = (
        "from app import create_app; "
        f"app=create_app({settings!r}); "
        "response=app.test_client().get('/api/system/status'); "
        "assert response.status_code==200; "
        "print(response.get_json()['data']['schema_version'])"
    )
    return subprocess.run([sys.executable, "-c", code], cwd=checkout, env=env,
                          capture_output=True, text=True, encoding="utf-8", timeout=20)


@pytest.mark.parametrize("autocrlf", ["true", "input", "false"])
def test_existing_database_survives_real_git_checkout(tmp_path, autocrlf):
    database = tmp_path / "existing.sqlite3"
    upgrade(database)
    before_rows = metadata(database)
    before_bytes = database.read_bytes()
    checkout, details = git_checkout(tmp_path, autocrlf)
    print(json.dumps(details, ensure_ascii=False))
    assert (checkout / SQL_PATH).read_bytes() == (ROOT / SQL_PATH).read_bytes(), details
    with opened(database) as db:
        assert validate(db, checkout / "backend/migrations") == len(scripts())
    assert upgrade(database, directory=checkout / "backend/migrations")["applied"] == 0
    started = start_checked_out_app(checkout, database)
    assert started.returncode == 0, started.stderr
    assert started.stdout.strip() == str(len(scripts()))
    assert metadata(database) == before_rows
    assert database.read_bytes() == before_bytes


def test_unprotected_checkout_reproduces_mismatch(tmp_path):
    database = tmp_path / "existing.sqlite3"
    upgrade(database)
    before_bytes = database.read_bytes()
    checkout, details = git_checkout(tmp_path, "true", attributes=False)
    print(json.dumps(details, ensure_ascii=False))
    assert details["checkout_crlf_count"] > 0
    assert details["checkout_sha256"] != details["source_sha256"]
    with opened(database) as db, pytest.raises(MigrationError, match="校验值"):
        validate(db, checkout / "backend/migrations")
    assert database.read_bytes() == before_bytes


def test_new_crlf_sql_is_normalized_by_git_and_real_content_change_is_rejected(tmp_path):
    database = tmp_path / "existing.sqlite3"
    upgrade(database)
    before_bytes = database.read_bytes()
    checkout, details = git_checkout(tmp_path, "true", incoming_crlf=True)
    print(json.dumps(details, ensure_ascii=False))
    assert details["checkout_sha256"] == details["source_sha256"] == details["blob_sha256"]
    assert details["checkout_crlf_count"] == 0
    with opened(database) as db:
        assert validate(db, checkout / "backend/migrations") == len(scripts())
    sql = checkout / SQL_PATH
    sql.write_bytes(sql.read_bytes() + b"\n-- deliberate content change\n")
    with opened(database) as db, pytest.raises(MigrationError, match="校验值"):
        validate(db, checkout / "backend/migrations")
    with pytest.raises(MigrationError, match="校验值"):
        upgrade(database, directory=checkout / "backend/migrations")
    started = start_checked_out_app(checkout, database)
    assert started.returncode != 0 and "MigrationError" in started.stderr
    assert database.read_bytes() == before_bytes


def test_future_crlf_migration_checks_out_lf_and_upgrades_existing_database(tmp_path):
    database = tmp_path / "existing.sqlite3"
    upgrade(database)
    original = metadata(database)[0]
    probe = b"-- fictional test only\r\nCREATE TABLE checkout_probe(value TEXT);\r\n"
    checkout, details = git_checkout(tmp_path, "true", extra_sql=probe)
    print(json.dumps(details, ensure_ascii=False))
    assert (checkout / "backend/migrations/0005_probe.sql").read_bytes() == probe.replace(b"\r\n", b"\n")
    result = upgrade(database, directory=checkout / "backend/migrations")
    assert result["version"] == len(scripts()) + 1 and result["applied"] == 1
    assert metadata(database)[0] == original
    with opened(result["backup"]) as backup:
        assert validate(backup) == len(scripts())
        assert tuple(backup.execute("SELECT * FROM schema_migrations").fetchone()) == original
    with opened(database) as db:
        assert validate(db, checkout / "backend/migrations") == len(scripts()) + 1

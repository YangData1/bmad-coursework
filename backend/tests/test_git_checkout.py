"""跨真实Git检出验证原有迁移摘要；所有Git对象/索引及数据均位于临时目录。"""

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import textwrap

import pytest

from app.data.database import opened
from app.data.migrations import MIGRATIONS, MigrationError, upgrade, validate, scripts

ROOT = Path(__file__).resolve().parents[2]
SQL_PATH = "backend/migrations/0001_schema_metadata.sql"
APP_ENV = {'APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY',
           'DB_BUSY_TIMEOUT_MS', 'COOKIE_SECURE'}


def clean_child_environment():
    return {key: value for key, value in os.environ.items()
            if key not in APP_ENV and not key.startswith(('SMTP_', 'GIT_', 'PYTHON'))}


def next_probe_path():
    # 使用迁移器验证过的真实链，不能在新增业务迁移后固定重用旧编号。
    return f"backend/migrations/{len(scripts()) + 1:04d}_probe.sql"


def git_checkout(tmp_path, autocrlf, *, attributes=True, incoming_crlf=False, extra_sql=None):
    tmp_path = tmp_path.resolve()
    repo = (tmp_path / "git").resolve()
    if repo.is_relative_to(ROOT) or not repo.is_relative_to(tmp_path):
        raise AssertionError("Git测试仓库必须位于主项目之外的独立临时目录。")
    print(json.dumps({"repository": str(repo), "verified_before_git": True}, ensure_ascii=True))
    repo.mkdir()
    # 不读取/修改个人Git配置，也不触碰项目索引。复现Windows的CRLF偏好。
    env = clean_child_environment()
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
        (repo / next_probe_path()).write_bytes(extra_sql)
    # 只在隔离仓库构造索引，不产生任何commit；add实际运行Git clean过滤。
    git("add", "--", *([".gitattributes"] if (repo / ".gitattributes").exists() else []), "backend/migrations")
    blob = git("show", f":{SQL_PATH}")
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    git("checkout-index", "--all", "--force", f"--prefix={checkout.as_posix()}/")
    actual = (checkout / SQL_PATH).read_bytes()
    details = {
        "repository": str(repo.resolve()), "checkout": str(checkout.resolve()),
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
    env = clean_child_environment()
    env.update(PYTHONPATH=str(checkout / "backend"), PYTHONIOENCODING="utf-8", PYTHONNOUSERSITE="1")
    settings = {"APP_MODE": "bootstrap", "DATABASE_PATH": str(database),
                "SECRET_KEY": "test-signing-key-" * 4, "OTP_HMAC_KEY": "test-otp-key-" * 5}
    # 子进程不继承pytest审计钩子；在导入应用前单独建立配置/文件/数据库/网络边界。
    code = textwrap.dedent(f"""
        import os, sys, smtplib
        from pathlib import Path
        from urllib.parse import unquote, urlsplit
        root, checkout, database = Path({str(ROOT)!r}), Path({str(checkout)!r}), Path({str(database)!r})
        database = database.resolve()
        private_roots = [base / part for base in (root, checkout) for part in ('instance', 'backend/instance')]
        def path_of(value):
            value = os.fsdecode(value)
            if value.startswith('file:'):
                value = unquote(urlsplit(value).path)
                if os.name == 'nt' and len(value)>2 and value[0]=='/' and value[2]==':': value=value[1:]
            return Path(value).resolve()
        def audit(event, args):
            blocked = False
            if event == 'open' and isinstance(args[0], (str, bytes, os.PathLike)):
                p = path_of(args[0])
                blocked = any(p.is_relative_to(base) for base in private_roots) or (
                    p.parent in (root, checkout) and p.name.startswith('.env') and p.name != '.env.example')
            elif event == 'sqlite3.connect':
                blocked = path_of(args[0]) != database
            elif event in ('socket.connect', 'smtplib.connect'):
                blocked = True
            if blocked: raise AssertionError('CHECKOUT_CHILD_ISOLATION')
        sys.addaudithook(audit)
        def forbidden_smtp(*args, **kwargs): raise AssertionError('CHECKOUT_CHILD_ISOLATION')
        smtplib.SMTP = smtplib.SMTP_SSL = forbidden_smtp
        from app import create_app
        import app.config as app_config
        app_config.PROJECT_ROOT = checkout / 'empty-config-root'
        app = create_app({settings!r})
        assert not app.config['SMTP_CONFIGURED'] and 'SMTP_APP_PASSWORD' not in app.config
        assert app.config['DB_BUSY_TIMEOUT_MS'] == 5000 and not app.config['SESSION_COOKIE_SECURE']
        response = app.test_client().get('/api/system/status')
        assert response.status_code == 200
        print(response.get_json()['data']['schema_version'])
    """)
    return subprocess.run([sys.executable, "-s", "-B", "-c", code], cwd=checkout, env=env,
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
    original = metadata(database)
    probe = b"-- fictional test only\r\nCREATE TABLE checkout_probe(value TEXT);\r\n"
    checkout, details = git_checkout(tmp_path, "true", extra_sql=probe)
    print(json.dumps(details, ensure_ascii=False))
    assert (checkout / next_probe_path()).read_bytes() == probe.replace(b"\r\n", b"\n")
    result = upgrade(database, directory=checkout / "backend/migrations")
    assert result["version"] == len(scripts()) + 1 and result["applied"] == 1
    assert metadata(database)[:-1] == original
    assert metadata(result['backup']) == original
    with opened(result["backup"]) as backup:
        assert validate(backup) == len(scripts())
        assert backup.execute("SELECT name FROM sqlite_master WHERE name='checkout_probe'").fetchone() is None
    with opened(database) as db:
        assert validate(db, checkout / "backend/migrations") == len(scripts()) + 1
        assert db.execute("SELECT count(*) FROM checkout_probe").fetchone()[0] == 0
    started = start_checked_out_app(checkout, database)
    assert started.returncode == 0, started.stderr
    assert started.stdout.strip() == str(len(scripts()) + 1)

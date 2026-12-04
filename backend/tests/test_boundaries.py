from pathlib import Path
import smtplib
import sqlite3

import pytest
from werkzeug.exceptions import Conflict, Forbidden, Unauthorized, UnprocessableEntity

from app import create_app
from app.config import ConfigurationError, load_config
from app.data.database import get_db, opened
from app.data.migrations import upgrade
from app.infrastructure.mail import MockSMTP
from app.services.runtime import require_head


def normal_config(tmp_path, **extra):
    return {
        "APP_MODE": "bootstrap", "DATABASE_PATH": tmp_path / "normal.sqlite3",
        "SECRET_KEY": "a" * 64, "OTP_HMAC_KEY": "b" * 64,
        **extra,
    }


def test_bootstrap_only_current_identity_tables_and_no_future_routes(tmp_path, monkeypatch):
    import app.config as config
    monkeypatch.setattr(config, "PROJECT_ROOT", tmp_path)
    settings = normal_config(tmp_path)
    upgrade(settings["DATABASE_PATH"])
    application = create_app(settings)
    with opened(settings["DATABASE_PATH"]) as db:
        assert {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")} == {"schema_migrations", "accounts", "email_flows", "email_challenges", "membership_applications", "verified_profiles", "administration_head", "reset_grants", "servers", "registrations"}
    client = application.test_client()
    assert client.get("/api/system/status").json["data"]["mode"] == "bootstrap"
    assert client.get("/api/system/status").json["data"]["mail_message"] == "邮件依赖未配置"
    assert client.get('/api/management/members').status_code == 401
    assert client.get('/api/servers').status_code == 401
    # 3.1已引入角色管理读取，但bootstrap/匿名仍不能取得数据。
    assert client.get('/api/management/administrators').status_code == 401
    for path in ("/api/auth/register", "/api/management/head/transfer"):
        assert client.get(path).status_code == 404
    # 1.2正式引入POST登录；GET必须拒绝，不回退成页面。
    response = client.get('/api/auth/login')
    assert response.status_code == 404 and response.json['code'] == 'NOT_FOUND'


@pytest.mark.parametrize("mode", ["development", "demo"])
def test_normal_mode_without_head_refuses(tmp_path, monkeypatch, mode):
    import app.config as config
    monkeypatch.setattr(config, "PROJECT_ROOT", tmp_path)
    settings = normal_config(tmp_path, APP_MODE=mode)
    upgrade(settings["DATABASE_PATH"])
    with pytest.raises(ConfigurationError, match="主管理员"):
        create_app(settings)


def test_head_validation_rejects_invalid_pointer(tmp_path):
    # 仅隔离测试的最小结构探针；不是业务迁移或T-02实现。
    path = tmp_path / "head-probe.sqlite3"
    with opened(path, create=True) as db:
        db.execute("CREATE TABLE accounts(id INTEGER PRIMARY KEY, membership_status TEXT, management_role TEXT)")
        db.execute("CREATE TABLE administration_head(slot INTEGER, account_id INTEGER, version INTEGER)")
        for case in ("empty", "dangling", "revoked", "member", "wrong_slot", "two_rows", "valid_plus_dangling", "null_version"):
            db.execute("DELETE FROM administration_head")
            db.execute("DELETE FROM accounts")
            if case != "dangling":
                db.execute("INSERT INTO accounts VALUES(1, ?, ?)", ("revoked" if case == "revoked" else "active", "member" if case == "member" else "admin"))
            if case != "empty":
                db.execute("INSERT INTO administration_head VALUES(?, 1, 1)", (2 if case == "wrong_slot" else 1,))
            if case == "two_rows":
                db.execute("INSERT INTO administration_head VALUES(1, 1, 1)")
            if case == "valid_plus_dangling":
                db.execute("INSERT INTO administration_head VALUES(1, 999, 1)")
            if case == "null_version":
                db.execute("UPDATE administration_head SET version=NULL")
            with pytest.raises(ConfigurationError):
                require_head(db)


def test_test_mode_forces_temporary_database_and_mock_mail(tmp_path, monkeypatch):
    sentinel = tmp_path / "real.sqlite3"
    sentinel.write_bytes(b"REAL-DATA-SENTINEL")
    monkeypatch.setenv("DATABASE_PATH", str(sentinel))
    monkeypatch.setenv("SMTP_APP_PASSWORD", "never-use-this-value")
    monkeypatch.setattr(smtplib, "SMTP", lambda *a, **kw: pytest.fail("禁止真实SMTP"))
    monkeypatch.setattr(smtplib, "SMTP_SSL", lambda *a, **kw: pytest.fail("禁止真实SMTP_SSL"))
    application = create_app({
        "APP_MODE": "test", "DATABASE_PATH": sentinel,
        "MAIL_TRANSPORT": "smtp", "SMTP_CONFIGURED": True, "WTF_CSRF_ENABLED": False,
    })
    try:
        assert Path(application.config["DATABASE_PATH"]) != sentinel
        assert application.config["WTF_CSRF_ENABLED"] is True
        assert isinstance(application.extensions["mail"], MockSMTP)
        assert application.extensions["mail"].send(recipient="fictional@example.invalid", subject="测试", body="虚构数据") == "accepted"
        assert len(application.extensions["mail"].deliveries) == 1
        assert sentinel.read_bytes() == b"REAL-DATA-SENTINEL"
    finally:
        application.extensions["test_directory"].cleanup()


@pytest.mark.parametrize("missing", ["SECRET_KEY", "OTP_HMAC_KEY"])
def test_missing_secret_refuses_without_disclosing_value(tmp_path, monkeypatch, missing):
    import app.config as config
    monkeypatch.setattr(config, "PROJECT_ROOT", tmp_path)
    monkeypatch.delenv(missing, raising=False)
    settings = normal_config(tmp_path)
    settings[missing] = ""
    with pytest.raises(ConfigurationError, match=missing) as failure:
        load_config(settings)
    assert "a" * 64 not in str(failure.value)
    assert "b" * 64 not in str(failure.value)


def test_missing_mode_and_equal_keys_refuse(tmp_path, monkeypatch):
    import app.config as config
    monkeypatch.setattr(config, "PROJECT_ROOT", tmp_path)
    monkeypatch.delenv("APP_MODE", raising=False)
    with pytest.raises(ConfigurationError, match="APP_MODE"):
        load_config({})
    with pytest.raises(ConfigurationError, match="分别生成"):
        load_config(normal_config(tmp_path, OTP_HMAC_KEY="a" * 64))


def test_csrf_is_real_and_rejections_do_not_write(app, client):
    @app.post("/api/test-only-write")
    def write_probe():
        get_db().execute("UPDATE schema_migrations SET applied_at=12345 WHERE version=1")
        return {"ok": True}

    with opened(app.config["DATABASE_PATH"]) as db:
        original = db.execute("SELECT applied_at FROM schema_migrations").fetchone()[0]
    for headers in ({}, {"X-CSRFToken": "incorrect"}):
        response = client.post("/api/test-only-write", json={}, headers=headers)
        assert response.status_code == 422
        assert response.json["code"] == "CSRF_INVALID"
        with opened(app.config["DATABASE_PATH"]) as db:
            assert db.execute("SELECT applied_at FROM schema_migrations").fetchone()[0] == original
    token_response = client.get("/api/auth/csrf")
    cookie = token_response.headers["Set-Cookie"]
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie and "Path=/" in cookie
    token = token_response.json["data"]["csrf_token"]
    assert client.post("/api/test-only-write", json={}, headers={"X-CSRFToken": token}).status_code == 200
    with opened(app.config["DATABASE_PATH"]) as db:
        assert db.execute("SELECT applied_at FROM schema_migrations").fetchone()[0] == 12345


def test_unknown_write_api_is_csrf_protected_and_remains_json_404(client):
    assert client.post("/api/not-delivered", json={}).status_code == 422
    token = client.get("/api/auth/csrf").json["data"]["csrf_token"]
    response = client.post("/api/not-delivered", json={}, headers={"X-CSRFToken": token})
    assert response.status_code == 404 and response.json["code"] == "NOT_FOUND"


@pytest.mark.parametrize("path", ["/api", "/api/missing", "/assets/missing.js", "/missing.png", "/unknown-page"])
def test_unknown_api_and_missing_files_never_become_homepage(client, path):
    response = client.get(path)
    assert response.status_code == 404
    assert response.is_json and response.json["ok"] is False
    assert response.json["code"] == "NOT_FOUND"
    assert response.json["request_id"] == response.headers["X-Request-ID"]
    assert response.headers["Cache-Control"] == "no-store"
    assert "Traceback" not in response.text


@pytest.mark.parametrize("error,status", [(Unauthorized, 401), (Forbidden, 403), (Conflict, 409), (UnprocessableEntity, 422)])
def test_http_errors_keep_json_contract(app, client, error, status):
    @app.get("/api/test-only-error")
    def failure():
        raise error("private-detail-never-expose")
    response = client.get("/api/test-only-error")
    assert response.status_code == status
    assert set(response.json) == {"ok", "code", "message", "field_errors", "request_id"}
    assert "private-detail" not in response.text


def test_unexpected_error_is_sanitized(app, client, caplog):
    @app.get("/api/test-only-error")
    def failure():
        raise RuntimeError("password=private-never-expose")
    response = client.get("/api/test-only-error")
    assert response.status_code == 500
    assert response.json["code"] == "INTERNAL_ERROR"
    assert "private-never-expose" not in response.text + caplog.text


def test_busy_returns_503_and_closes_request_connection(app, client):
    app.config["DB_BUSY_TIMEOUT_MS"] = 1

    @app.post("/api/test-only-busy")
    def write_probe():
        get_db().execute("BEGIN IMMEDIATE")
        return {"ok": True}

    token = client.get("/api/auth/csrf").json["data"]["csrf_token"]
    with opened(app.config["DATABASE_PATH"]) as db:
        db.execute("BEGIN IMMEDIATE")
        result = client.post("/api/test-only-busy", json={}, headers={"X-CSRFToken": token})
        assert result.status_code == 503
        assert result.json["code"] == "DATABASE_BUSY"


def test_request_connection_foreign_keys_rollback_and_explicit_close(app):
    with app.app_context():
        connection = get_db()
        assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        connection.execute("BEGIN IMMEDIATE")
        connection.execute("UPDATE schema_migrations SET applied_at=0")
    with pytest.raises(sqlite3.ProgrammingError):
        connection.execute("SELECT 1")
    with opened(app.config["DATABASE_PATH"]) as other:
        assert other.execute("SELECT applied_at FROM schema_migrations").fetchone()[0] != 0


def test_built_page_deep_link_and_missing_build(app, client, tmp_path, monkeypatch):
    # 真正Vue产物另由运行脚本验证；此处只测试路由与启动保护。
    import app.config as config
    monkeypatch.setattr(config, "PROJECT_ROOT", tmp_path)
    settings = normal_config(tmp_path, FRONTEND_DIST=tmp_path / "no-dist")
    upgrade(settings["DATABASE_PATH"])
    bootstrap = create_app(settings)
    assert bootstrap.test_client().get("/").status_code == 503
    with opened(settings["DATABASE_PATH"]) as db:
        db.execute("INSERT INTO accounts(id,login_name,login_key,email,email_key,password_hash,membership_status,management_role,created_at) VALUES(1,'fictional','fictional','fictional@example.org','fictional@example.org','test-hash','active','admin',0)")
        db.execute("INSERT INTO administration_head VALUES(1, 1, 1)")
    with pytest.raises(ConfigurationError, match="前端构建"):
        create_app({**settings, "APP_MODE": "demo"})

"""本机配置入口；test在读取个人配置之前即转入强隔离路径。"""

import os
from pathlib import Path
import secrets
from tempfile import TemporaryDirectory
import tomllib

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class ConfigurationError(RuntimeError):
    pass


def load_config(overrides=None):
    overrides = dict(overrides or {})
    mode = overrides.get("APP_MODE", os.environ.get("APP_MODE", ""))
    if mode == "test":
        temporary = TemporaryDirectory(prefix="coordination-test-")
        return {
            **overrides,
            "APP_MODE": "test", "TESTING": True,
            "DATABASE_PATH": Path(temporary.name) / "test.sqlite3",
            "SECRET_KEY": secrets.token_hex(32),
            "OTP_HMAC_KEY": secrets.token_hex(32),
            "SMTP_CONFIGURED": False, "MAIL_TRANSPORT": "mock",
            "DB_BUSY_TIMEOUT_MS": 5000,
            "SESSION_COOKIE_HTTPONLY": True, "SESSION_COOKIE_SAMESITE": "Lax",
            "SESSION_COOKIE_SECURE": False, "WTF_CSRF_ENABLED": True,
            "_TEST_DIRECTORY": temporary,
        }

    values = {}
    config_file = PROJECT_ROOT / "instance" / "config.toml"
    if config_file.exists():
        try:
            values = tomllib.loads(config_file.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError):
            raise ConfigurationError("本机 config.toml 无法读取或格式错误。") from None
    for key in (
        "APP_MODE", "DATABASE_PATH", "SECRET_KEY", "OTP_HMAC_KEY",
        "SMTP_HOST", "SMTP_PORT", "SMTP_TLS_MODE", "SMTP_USERNAME", "SMTP_FROM",
        "SMTP_APP_PASSWORD", "SMTP_TIMEOUT_SECONDS", "DB_BUSY_TIMEOUT_MS",
        "COOKIE_SECURE",
    ):
        if key in os.environ:
            values[key] = os.environ[key]
    values.update(overrides)
    mode = values.get("APP_MODE")
    if mode not in {"bootstrap", "development", "demo"}:
        raise ConfigurationError("APP_MODE 必须显式选择 bootstrap、development 或 demo。")
    for key in ("SECRET_KEY", "OTP_HMAC_KEY"):
        secret = values.get(key)
        if not isinstance(secret, str) or len(secret) < 32 or secret.startswith("CHANGE_"):
            raise ConfigurationError(f"缺少或无效的 {key}；请在本机配置随机秘密。")
    if values["SECRET_KEY"] == values["OTP_HMAC_KEY"]:
        raise ConfigurationError("SECRET_KEY 与 OTP_HMAC_KEY 必须分别生成。")
    db_path = Path(values.get("DATABASE_PATH", "instance/app.sqlite3"))
    db_path = (PROJECT_ROOT / db_path).resolve()
    if str(db_path).startswith("\\\\") or db_path.is_relative_to(PROJECT_ROOT / "frontend"):
        raise ConfigurationError("DATABASE_PATH 必须是前端目录之外的本机数据文件。")
    try:
        busy = int(values.get("DB_BUSY_TIMEOUT_MS", 5000))
        timeout = float(values.get("SMTP_TIMEOUT_SECONDS", 15))
        port = int(values.get("SMTP_PORT", 465))
        if busy < 0 or timeout <= 0 or not 1 <= port <= 65535:
            raise ValueError
    except (ValueError, TypeError):
        raise ConfigurationError("数据库等待或 SMTP 端口/超时配置无效。") from None
    mail_keys = ("SMTP_HOST", "SMTP_PORT", "SMTP_TLS_MODE", "SMTP_USERNAME", "SMTP_FROM", "SMTP_APP_PASSWORD")
    configured = all(values.get(key) for key in mail_keys)
    if configured and values["SMTP_TLS_MODE"] not in {"ssl", "starttls"}:
        raise ConfigurationError("SMTP_TLS_MODE 仅允许 ssl 或 starttls。")
    secure = values.get("COOKIE_SECURE", False)
    if isinstance(secure, str):
        if secure.lower() not in {"true", "false"}:
            raise ConfigurationError("COOKIE_SECURE 必须为 true 或 false。")
        secure = secure.lower() == "true"
    return {
        **values, "APP_MODE": mode, "TESTING": False,
        "DATABASE_PATH": db_path, "DB_BUSY_TIMEOUT_MS": busy,
        "SMTP_PORT": port, "SMTP_TIMEOUT_SECONDS": timeout,
        "SMTP_CONFIGURED": configured, "MAIL_TRANSPORT": "qq-smtp" if configured else "unconfigured",
        "SESSION_COOKIE_HTTPONLY": True, "SESSION_COOKIE_SAMESITE": "Lax",
        "SESSION_COOKIE_SECURE": secure, "SESSION_COOKIE_PATH": "/",
        "WTF_CSRF_ENABLED": True, "MAX_CONTENT_LENGTH": 1024 * 1024,
    }

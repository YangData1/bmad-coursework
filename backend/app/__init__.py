from pathlib import Path
import secrets
import weakref

from flask import Flask, abort, g, send_from_directory
from flask_wtf.csrf import CSRFProtect

from .api import api
from .api.registration import registration_api
from .api.auth import auth_api
from .api.membership import membership_api
from .api.membership_review import membership_review_api
from .api.platform_lookup import platform_lookup_api
from .api.membership_revocation import membership_revocation_api
from .api.email_change import email_change_api
from .api.password_reset import password_reset_api
from .api.member_profile import member_profile_api
from .api.servers import servers_api
from .api.usage_registrations import usage_registrations_api
from .api.administration import administration_api, head_api
from .config import ConfigurationError, PROJECT_ROOT, load_config
from .data.database import opened, teardown_db
from .data.migrations import upgrade, validate
from .infrastructure.mail import init_mail
from .responses import register_errors
from .services.runtime import require_head
from .cli import register_cli


def create_app(overrides=None):
    config = load_config(overrides)
    app = Flask(__name__, static_folder=None)
    app.config.update(config)
    if config["APP_MODE"] == "test":
        temporary = config["_TEST_DIRECTORY"]
        app.extensions["test_directory"] = temporary
        weakref.finalize(app, temporary.cleanup)
        upgrade(config["DATABASE_PATH"])
    with opened(config["DATABASE_PATH"], config["DB_BUSY_TIMEOUT_MS"]) as connection:
        app.extensions["schema_version"] = validate(connection)
        if config["APP_MODE"] in {"development", "demo"}:
            require_head(connection)
    dist = Path(config.get("FRONTEND_DIST", PROJECT_ROOT / "frontend" / "dist")).resolve()
    if config["APP_MODE"] == "demo" and not (dist / "index.html").is_file():
        raise ConfigurationError("缺少前端构建，请先运行 npm.cmd --prefix frontend run build。")

    @app.before_request
    def request_id():
        g.request_id = secrets.token_hex(12)

    CSRFProtect(app)
    register_errors(app)
    init_mail(app)
    register_cli(app)
    app.register_blueprint(api)
    app.register_blueprint(registration_api)
    app.register_blueprint(auth_api)
    app.register_blueprint(membership_api)
    app.register_blueprint(membership_review_api)
    app.register_blueprint(platform_lookup_api)
    app.register_blueprint(membership_revocation_api)
    app.register_blueprint(email_change_api)
    app.register_blueprint(password_reset_api)
    app.register_blueprint(member_profile_api)
    app.register_blueprint(servers_api)
    app.register_blueprint(usage_registrations_api)
    app.register_blueprint(administration_api)
    app.register_blueprint(head_api)
    app.teardown_appcontext(teardown_db)

    @app.route("/api", defaults={"unknown": ""}, methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
    @app.route("/api/<path:unknown>", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
    def unknown_api(unknown):
        # 提供实际路由端点，修改类未知请求也先进入统一CSRF保护。
        abort(404)

    @app.after_request
    def response_headers(response):
        response.headers["X-Request-ID"] = g.request_id
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.get("/", defaults={"path": ""})
    @app.get("/<path:path>")
    def frontend(path):
        if path == "api" or path.startswith("api/"):
            abort(404)
        segments = path.split('/')
        server_detail = len(segments) == 2 and segments[0] == 'servers' and segments[1].isascii() and segments[1].isdecimal()
        if server_detail or path in {"", "setup", "register", "login", "password-reset", "account", "membership", "management", "management/members", "platform-accounts", "servers", "management/servers", "management/administrators"}:
            if not (dist / "index.html").is_file():
                abort(503)
            return send_from_directory(dist, "index.html")
        # 只允许当期已交付页面回退，不把未知页或缺资源变成首页。
        if path.startswith("assets/"):
            return send_from_directory(dist, path)
        abort(404)

    return app

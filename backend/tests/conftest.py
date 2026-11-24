"""普通pytest入口的公共隔离；正常模式工厂也不得接触个人配置/库/SMTP。"""

import json
import os
from pathlib import Path
import smtplib
import sys
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlsplit

import pytest

ROOT = Path(__file__).resolve().parents[2]
BLOCKED = []
APP_ENV = {'APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY',
           'DB_BUSY_TIMEOUT_MS', 'COOKIE_SECURE'}


def private_path(value):
    if not isinstance(value, (str, bytes, os.PathLike)):
        return False
    candidate = Path(os.fsdecode(value)).resolve()
    return candidate.is_relative_to(ROOT / 'backend/instance') or candidate.is_relative_to(ROOT / 'instance') or (
        candidate.parent == ROOT and (candidate.name == '.env' or candidate.name.startswith('.env.') and candidate.name != '.env.example'))


def audit(event, args):
    blocked = False
    if event == 'open':
        blocked = private_path(args[0])
    elif event == 'sqlite3.connect':
        value = os.fsdecode(args[0])
        if value.startswith('file:'):
            value = unquote(urlsplit(value).path)
            if os.name == 'nt' and len(value) > 2 and value[0] == '/' and value[2] == ':':
                value = value[1:]
        blocked = private_path(value)
    elif event in {'smtplib.connect', 'socket.connect'}:
        blocked = True
    if blocked:
        BLOCKED.append(event)  # 只记类别，不记录路径内容、凭据或网络参数。
        raise AssertionError('测试隔离拒绝个人文件/数据库或真实网络访问。')


sys.addaudithook(audit)


def clean_environment(monkeypatch=None):
    for key in list(os.environ):
        if key.startswith('SMTP_') or key in APP_ENV:
            if monkeypatch is None:
                os.environ.pop(key, None)
            else:
                monkeypatch.delenv(key, raising=False)


def forbidden_smtp(*_args, **_kwargs):
    BLOCKED.append('smtp_constructor')
    raise AssertionError('测试禁止真实SMTP；邮件协议测试必须显式注入虚构适配器。')


# 在收集测试模块之前生效，而不是等某个app fixture被使用。
clean_environment()
smtplib.SMTP = smtplib.SMTP_SSL = forbidden_smtp

from app import create_app
import app.config as app_config

_CONFIG_DIRECTORY = TemporaryDirectory(prefix='pytest-empty-config-')
app_config.PROJECT_ROOT = Path(_CONFIG_DIRECTORY.name)


def pytest_terminal_summary(terminalreporter):
    # 普通入口自动留证，不需要额外CLI选项或调用者wrapper。
    terminalreporter.write_line('TEST_ISOLATION ' + json.dumps(dict(
        personal_file_or_database_or_network_attempts_blocked=BLOCKED,
        configuration_root='测试收集期临时根及每用例空临时根', caller_wrapper_required=False),
        ensure_ascii=False))


def pytest_unconfigure(config):
    _CONFIG_DIRECTORY.cleanup()


@pytest.fixture(autouse=True)
def isolate_configuration(monkeypatch, tmp_path):
    clean_environment(monkeypatch)
    monkeypatch.setattr(app_config, 'PROJECT_ROOT', tmp_path / 'empty-config-root')
    monkeypatch.setattr(smtplib, 'SMTP', forbidden_smtp)
    monkeypatch.setattr(smtplib, 'SMTP_SSL', forbidden_smtp)


@pytest.fixture
def app(isolate_configuration):
    application = create_app({"APP_MODE": "test"})
    yield application
    application.extensions["test_directory"].cleanup()


@pytest.fixture
def client(app):
    return app.test_client()

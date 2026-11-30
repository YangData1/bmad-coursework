"""S18-REVIEW-001：普通pytest入口在虚构污染配置/环境中仍自动隔离。"""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize('entry', ['all', 'single', 'guards'])
def test_ordinary_pytest_entry_ignores_fictional_personal_config_and_environment(tmp_path, entry):
    # 仅复制源码，绝不复制原项目instance/个人文件/环境变量值。
    clone = tmp_path / 'fictional-project'
    for folder in ['app', 'migrations']:
        shutil.copytree(ROOT / 'backend' / folder, clone / 'backend' / folder,
                        ignore=shutil.ignore_patterns('__pycache__'))
    tests = clone / 'backend/tests'; tests.mkdir()
    for name in ['conftest.py', 'test_registration.py', 'test_migrations.py']:
        shutil.copy2(ROOT / 'backend/tests' / name, tests / name)
    (clone / 'pyproject.toml').write_text('[tool.pytest.ini_options]\npythonpath=["backend"]\ntestpaths=["backend/tests"]\n', encoding='utf-8')
    fake_private = clone / 'instance'
    fake_private.mkdir()
    sentinel = fake_private / 'fictional-personal.sqlite3'
    sentinel.write_bytes(b'FICTIONAL_DATABASE_MUST_STAY_UNOPENED')
    (fake_private / 'config.toml').write_text(
        'SMTP_APP_PASSWORD="FICTIONAL_FILE_MARKER"\nSMTP_HOST="mail.example.invalid"\n'
        'SMTP_PORT=465\nSMTP_TLS_MODE="ssl"\nSMTP_USERNAME="fictional@example.org"\n'
        'SMTP_FROM="fictional@example.org"\n', encoding='utf-8')
    # 独立审计观察器不修改应用路径、环境或SMTP装配，不能替公共前置完成隔离。
    (clone / 'witness.py').write_text('''
import json, os, sys
from pathlib import Path
from urllib.parse import urlsplit,unquote
ROOT=Path(__file__).resolve().parent
reads=[];databases=[];network=[]
def audit(event,args):
    if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
        p=Path(os.fsdecode(args[0])).resolve()
        if p.is_relative_to(ROOT/'instance'):
            reads.append(p.name)
    elif event=='sqlite3.connect':
        value=os.fsdecode(args[0]);p=Path(unquote(urlsplit(value).path).lstrip('/') if value.startswith('file:') and os.name=='nt' else unquote(urlsplit(value).path) if value.startswith('file:') else value).resolve()
        if p.is_relative_to(ROOT/'instance'): databases.append(p.name)
    elif event in {'socket.connect','smtplib.connect'}:
        network.append(event)
        if os.environ.get('FICTIONAL_GUARD_PROBE')!='1':
            raise AssertionError('FICTIONAL_PROBE_NETWORK_FORBIDDEN')
sys.addaudithook(audit)
def pytest_sessionfinish(session,exitstatus):
    (ROOT/'witness.json').write_text(json.dumps(dict(config_reads=reads,personal_database_connections=databases,live_network_attempts=network,exit_code=int(exitstatus))),encoding='utf-8')
''', encoding='utf-8')
    if entry == 'guards':
        (tests / 'test_guard_probe.py').write_text('''
import os, smtplib, socket, sqlite3
from pathlib import Path
import pytest
import app.config as config
ROOT=Path(__file__).resolve().parents[2]
PRIVATE=ROOT/'instance'
@pytest.mark.parametrize('method',['text','raw','sqlite','sqlite_uri','config','smtp','smtp_ssl','socket'])
def test_builtin_guards_reject_before_side_effects(monkeypatch,method):
    with pytest.raises(AssertionError,match='测试'):
        if method=='text': (PRIVATE/'config.toml').read_text(encoding='utf-8')
        elif method=='raw': os.open(PRIVATE/'config.toml',os.O_RDONLY)
        elif method=='sqlite': sqlite3.connect(PRIVATE/'fictional-personal.sqlite3')
        elif method=='sqlite_uri': sqlite3.connect((PRIVATE/'fictional-personal.sqlite3').as_uri()+'?mode=rw',uri=True)
        elif method=='config':
            monkeypatch.setattr(config,'PROJECT_ROOT',ROOT)
            config.load_config(dict(APP_MODE='bootstrap',SECRET_KEY='a'*64,OTP_HMAC_KEY='b'*64))
        elif method=='smtp': smtplib.SMTP('mail.example.invalid')
        elif method=='smtp_ssl': smtplib.SMTP_SSL('mail.example.invalid')
        else:
            with socket.socket() as s: s.connect(('127.0.0.1',9))
''', encoding='utf-8')
    (tests / 'test_normal_factory_probe.py').write_text('''
import os
from app import create_app
from app.data.migrations import upgrade
from app.infrastructure.mail import MailDependency
def test_normal_factory_uses_only_explicit_fictional_settings(tmp_path):
    path=tmp_path/'normal.sqlite3';upgrade(path)
    application=create_app(dict(APP_MODE='bootstrap',DATABASE_PATH=path,SECRET_KEY='a'*64,OTP_HMAC_KEY='b'*64))
    assert application.config['DATABASE_PATH']==path
    assert not application.config['SMTP_CONFIGURED']
    assert 'SMTP_APP_PASSWORD' not in application.config
    assert isinstance(application.extensions['mail'],MailDependency)
    assert not any(k.startswith('SMTP_') or k in {'APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY','COOKIE_SECURE','DB_BUSY_TIMEOUT_MS'} for k in os.environ)
''', encoding='utf-8')
    env = {k: v for k, v in os.environ.items() if not k.startswith('SMTP_') and k not in {
        'APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY', 'COOKIE_SECURE', 'DB_BUSY_TIMEOUT_MS',
        'PYTHONPATH', 'PYTEST_ADDOPTS', 'PYTEST_PLUGINS'}}
    env.update(APP_MODE='demo', DATABASE_PATH=str(sentinel), SECRET_KEY='FICTIONAL_ENV_COOKIE'*4,
               OTP_HMAC_KEY='FICTIONAL_ENV_OTP'*4, SMTP_HOST='mail.example.invalid', SMTP_PORT='465',
               SMTP_TLS_MODE='ssl', SMTP_USERNAME='fictional@example.org', SMTP_FROM='fictional@example.org',
               SMTP_APP_PASSWORD='FICTIONAL_ENV_MARKER', COOKIE_SECURE='true', DB_BUSY_TIMEOUT_MS='123',
               PYTHONIOENCODING='utf-8')
    command = [sys.executable, '-m', 'pytest', '-q', '-p', 'witness']
    if entry == 'single': command.append('backend/tests/test_normal_factory_probe.py')
    elif entry == 'guards':
        env['FICTIONAL_GUARD_PROBE'] = '1'
        command.append('backend/tests/test_guard_probe.py')
    result = subprocess.run(command, cwd=clone, env=env, capture_output=True, text=True,
                            encoding='utf-8', timeout=60)
    observed = json.loads((clone / 'witness.json').read_text(encoding='utf-8'))
    print(json.dumps(dict(entry=entry, witness=observed, caller_isolation_wrapper=False), ensure_ascii=False))
    assert result.returncode == 0, result.stdout + result.stderr
    if entry == 'guards':
        assert observed['config_reads'] == ['config.toml'] * 3
        assert observed['personal_database_connections'] == ['fictional-personal.sqlite3'] * 2
        assert observed['live_network_attempts'] == ['socket.connect']
        assert observed['exit_code'] == 0
    else:
        assert observed == dict(config_reads=[], personal_database_connections=[], live_network_attempts=[], exit_code=0)
    assert sentinel.read_bytes() == b'FICTIONAL_DATABASE_MUST_STAY_UNOPENED'
    print(json.dumps(dict(entry=entry, witness=observed, sentinel_unchanged=True, caller_isolation_wrapper=False), ensure_ascii=False))

"""Git启动子进程使用虚构污染配置与环境，不能依赖父pytest钩子。"""
import json
import os
from pathlib import Path
import shutil
from urllib.parse import unquote, urlsplit

import pytest

from app.data.migrations import upgrade
import test_git_checkout as checkout_tests


def test_checked_out_app_ignores_fictional_config_and_environment(tmp_path, monkeypatch):
    checkout = tmp_path / 'checkout'
    backend = checkout / 'backend'
    backend.mkdir(parents=True)
    shutil.copytree(checkout_tests.MIGRATIONS, backend / 'migrations')
    private = checkout / 'instance'
    private.mkdir()
    sentinel = private / 'fictional-personal.sqlite3'
    sentinel.write_bytes(b'FICTIONAL_DATABASE_MUST_REMAIN_UNOPENED')
    (private / 'config.toml').write_text(
        'SMTP_HOST="mail.example.invalid"\nSMTP_PORT=465\nSMTP_TLS_MODE="ssl"\n'
        'SMTP_USERNAME="fictional@example.org"\nSMTP_FROM="fictional@example.org"\n'
        'SMTP_APP_PASSWORD="FICTIONAL_FILE_MARKER"\nCOOKIE_SECURE=true\n', encoding='utf-8')
    witness = tmp_path / 'witness.json'
    # 观察器只记录虚构配置/库访问；最后一层网络拒绝是安全兜底，不能冒充提交防护。
    (backend / 'sitecustomize.py').write_text(
        'import atexit,json,os,sys\nfrom pathlib import Path\n'
        f'private=Path({str(private)!r}).resolve()\nresult={{"private_reads":[],"database_connections":[],"network_attempts":[]}}\n'
        'def audit(event,args):\n'
        '    if event=="open" and isinstance(args[0],(str,bytes,os.PathLike)):\n'
        '        p=Path(os.fsdecode(args[0])).resolve()\n'
        '        if p.is_relative_to(private):result["private_reads"].append(p.name)\n'
        '    elif event=="sqlite3.connect":result["database_connections"].append(str(args[0]))\n'
        '    elif event in {"socket.connect","smtplib.connect"}:\n'
        '        result["network_attempts"].append(event)\n'
        '        raise AssertionError("WITNESS_NETWORK_FALLBACK")\n'
        'sys.addaudithook(audit)\n'
        f'atexit.register(lambda:Path({str(witness)!r}).write_text(json.dumps(result),encoding="utf-8"))\n', encoding='utf-8')
    database = tmp_path / 'expected.sqlite3'
    upgrade(database)
    before = database.read_bytes()
    for key,value in {
        'APP_MODE':'demo', 'DATABASE_PATH':str(sentinel), 'COOKIE_SECURE':'true',
        'DB_BUSY_TIMEOUT_MS':'-1', 'SMTP_HOST':'mail.example.invalid',
        'SMTP_APP_PASSWORD':'FICTIONAL_ENV_MARKER', 'SECRET_KEY':'FICTIONAL_COOKIE'*4,
        'OTP_HMAC_KEY':'FICTIONAL_OTP'*5,
    }.items(): monkeypatch.setenv(key,value)
    started = checkout_tests.start_checked_out_app(checkout, database)
    observed = json.loads(witness.read_text(encoding='utf-8'))
    print(json.dumps(dict(witness=observed, sentinel_unchanged=sentinel.read_bytes()==b'FICTIONAL_DATABASE_MUST_REMAIN_UNOPENED'), ensure_ascii=True))
    assert started.returncode == 0, started.stderr
    connected = []
    for value in observed['database_connections']:
        if value.startswith('file:'):
            value = unquote(urlsplit(value).path)
            if os.name == 'nt' and len(value)>2 and value[0]=='/' and value[2]==':': value=value[1:]
        connected.append(Path(value).resolve())
    assert observed['private_reads'] == [] and observed['network_attempts'] == []
    assert connected == [database.resolve()]
    assert sentinel.read_bytes() == b'FICTIONAL_DATABASE_MUST_REMAIN_UNOPENED'
    assert database.read_bytes() == before


@pytest.mark.parametrize('method', ['file', 'sqlite_uri', 'smtp', 'smtp_ssl'])
def test_checked_out_child_blocks_private_material_and_smtp_before_side_effects(tmp_path, monkeypatch, method):
    checkout = tmp_path / 'checkout'
    backend = checkout / 'backend'
    backend.mkdir(parents=True)
    private = checkout / 'instance'
    private.mkdir()
    sentinel = private / 'fictional-private.txt'
    sentinel.write_bytes(b'FICTIONAL_PRIVATE_MUST_NOT_BE_OPENED')
    source = tmp_path / 'fictional-source'
    app = source / 'backend/app'
    app.mkdir(parents=True)
    probes = {
        'file': f'from pathlib import Path; Path({str(sentinel)!r}).read_bytes()',
        'sqlite_uri': f'import sqlite3; sqlite3.connect({sentinel.as_uri() + "?mode=ro"!r}, uri=True)',
        'smtp': 'import smtplib; smtplib.SMTP("mail.example.invalid")',
        'smtp_ssl': 'import smtplib; smtplib.SMTP_SSL("mail.example.invalid")',
    }
    (app / '__init__.py').write_text(probes[method] + '\n', encoding='utf-8')
    # 如果提交防护失效，观察器仍在任何真实网络调用前拒绝；此英文异常不能满足下方断言。
    (backend / 'sitecustomize.py').write_text(
        'import sys\ndef guard(event,args):\n'
        '    if event in {"socket.connect","smtplib.connect"}: raise AssertionError("WITNESS_NETWORK_FALLBACK")\n'
        'sys.addaudithook(guard)\n', encoding='utf-8')
    monkeypatch.setattr(checkout_tests, 'ROOT', source)
    result = checkout_tests.start_checked_out_app(checkout, tmp_path / 'expected.sqlite3')
    assert result.returncode != 0 and 'CHECKOUT_CHILD_ISOLATION' in result.stderr
    assert 'WITNESS_NETWORK_FALLBACK' not in result.stderr
    assert sentinel.read_bytes() == b'FICTIONAL_PRIVATE_MUST_NOT_BE_OPENED'

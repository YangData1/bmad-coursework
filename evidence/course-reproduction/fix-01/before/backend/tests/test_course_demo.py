"""可携带入口专项；新虚构目录与子进程，不读取主项目instance。"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / 'scripts/course_demo.py'
spec = importlib.util.spec_from_file_location('portable_course_demo', SCRIPT)
demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)


def execute(*args, env=None):
    return subprocess.run([sys.executable, '-B', str(SCRIPT), *map(str, args)], cwd=ROOT,
                          env=env or demo.clean_env(), capture_output=True, text=True,
                          encoding='utf-8', timeout=90)


@pytest.fixture(scope='module')
def prepared(tmp_path_factory):
    path = tmp_path_factory.mktemp('portable-course') / '演示 data'
    poison = demo.clean_env() | {'DATABASE_PATH': str(path.parent / 'must-not-create.sqlite3'),
                                'SECRET_KEY': 'PERSONAL_SENTINEL', 'OTP_HMAC_KEY': 'OTHER_SENTINEL',
                                'SMTP_HOST': 'must-not-connect.invalid', 'SMTP_APP_PASSWORD': 'SMTP_SENTINEL',
                                'COOKIE_SECURE': 'true', 'PYTHONPATH': str(path.parent / 'must-not-import')}
    result = execute('prepare', '--directory', path, env=poison)
    assert result.returncode == 0, result.stdout + result.stderr
    assert not (path.parent / 'must-not-create.sqlite3').exists()
    return path, result


def test_prepare_real_api_cli_roles_and_shared_data(prepared):
    path, result = prepared
    summary = json.loads((path / 'preparation-summary.json').read_text(encoding='utf-8'))
    assert summary['mock_verifications'] == 4 and summary['real_mail_attempts'] == 0
    assert [a['role'] for a in summary['accounts'][:3]] == ['head', 'admin', 'member']
    assert len(summary['servers']) == 2
    assert summary['normal_runtime_mail'] == 'unconfigured'
    secrets = json.loads((path / 'instance/fictional-credentials.json').read_text(encoding='utf-8'))
    public = result.stdout + result.stderr + (path / 'preparation-summary.json').read_text(encoding='utf-8')
    assert secrets['password'] not in public
    config = (path / 'instance/config.toml').read_text(encoding='utf-8')
    assert 'PERSONAL_SENTINEL' not in config and 'SMTP_SENTINEL' not in config
    # 仅此新虚构库检查；共享真实API写入结果，不以fixture冒充。
    import sqlite3
    with sqlite3.connect(path / 'instance/app.sqlite3') as db:
        assert db.execute('PRAGMA user_version').fetchone()[0] == 8
        assert db.execute('SELECT count(*) FROM administration_head').fetchone()[0] == 1
        assert db.execute('SELECT count(*) FROM registrations WHERE ended_at IS NULL').fetchone()[0] == 2
        assert db.execute("SELECT count(*) FROM membership_applications WHERE status='pending'").fetchone()[0] == 1
        assert not db.execute('PRAGMA foreign_key_check').fetchall()


def test_existing_directory_refused_without_writes(prepared):
    path, _ = prepared
    before = {p.relative_to(path).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in path.rglob('*') if p.is_file()}
    result = execute('prepare', '--directory', path)
    assert result.returncode == 1 and '已存在' in result.stderr
    after = {p.relative_to(path).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
             for p in path.rglob('*') if p.is_file()}
    assert before == after


@pytest.mark.parametrize('target', [ROOT / 'instance' / 'must-not-create', ROOT, ROOT.parent])
def test_repository_and_ancestor_refused(target):
    with pytest.raises(demo.DemoError):
        demo.directory(target, new=True)


def test_network_path_refused():
    with pytest.raises(demo.DemoError):
        demo.directory(Path(r'\\server\share\fictional'), new=True)


def test_junction_refused_before_read(tmp_path):
    actual = tmp_path / 'actual'
    actual.mkdir()
    link = tmp_path / 'junction'
    if os.name == 'nt':
        # 本测试使用mklink /J创建目录联接，不删除或移动任何目标。
        result = subprocess.run(['cmd', '/c', 'mklink', '/J', str(link), str(actual)], capture_output=True)
        assert result.returncode == 0
    else:
        link.symlink_to(actual, target_is_directory=True)
    with pytest.raises(demo.DemoError):
        demo.directory(link / 'new', new=True)


def test_busy_port_refused_and_owner_preserved(prepared):
    path, _ = prepared
    with socket.socket() as listener:
        if os.name == 'nt':
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        listener.bind(('127.0.0.1', 0))
        listener.listen()
        port = listener.getsockname()[1]
        result = execute('serve', '--directory', path, '--port', port)
        assert result.returncode == 1 and '端口已占用' in result.stderr
        assert listener.getsockname()[1] == port


def test_incomplete_directory_refused(tmp_path):
    result = execute('serve', '--directory', tmp_path)
    assert result.returncode == 1 and '不完整' in result.stderr


def test_changed_source_copy_refused(prepared, tmp_path):
    import shutil
    original, _ = prepared
    target = tmp_path / 'changed'
    shutil.copytree(original, target)
    (target / 'backend/manage.py').write_text('# altered', encoding='utf-8')
    result = execute('serve', '--directory', target)
    assert result.returncode == 1 and '发生变化' in result.stderr


def test_smtp_configuration_refused(prepared, tmp_path):
    import shutil
    original, _ = prepared
    target = tmp_path / 'smtp-config'
    shutil.copytree(original, target)
    with (target / 'instance/config.toml').open('a', encoding='utf-8') as f:
        f.write('\nSMTP_HOST="must-not-connect.invalid"\n')
    result = execute('serve', '--directory', target)
    assert result.returncode == 1 and '演示配置不符' in result.stderr


def test_smtp_and_other_sqlite_hard_refused(tmp_path):
    probe = """
import importlib.util,sys,smtplib,sqlite3
from pathlib import Path
s=importlib.util.spec_from_file_location('demo',sys.argv[1]);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
m.protect(Path(sys.argv[2]))
for action in [lambda:smtplib.SMTP('must-not-connect.invalid'),lambda:sqlite3.connect(str(Path(sys.argv[2])/'wrong.sqlite3'))]:
 try:action()
 except m.DemoError:pass
 else:raise AssertionError('未拒绝')
print('SMTP及错误数据库目标均已拒绝')
"""
    result = subprocess.run([sys.executable, '-B', '-c', probe, str(SCRIPT), str(tmp_path)],
                            capture_output=True, text=True, encoding='utf-8', env=demo.clean_env())
    assert result.returncode == 0, result.stderr
    assert not (tmp_path / 'wrong.sqlite3').exists()

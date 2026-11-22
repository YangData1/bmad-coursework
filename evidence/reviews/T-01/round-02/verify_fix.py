"""T01-REVIEW-001独立复验；只改隔离Git检出，不改交付源码或原库。"""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = next(p for p in Path(__file__).resolve().parents
            if (p / 'pyproject.toml').is_file() and (p / 'backend/app').is_dir())
OUTPUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'backend'))
from app.config import load_config
from app.data.database import opened
from app.data.migrations import MigrationError, upgrade, validate


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def metadata(path):
    connection = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, autocommit=True)
    try:
        return {
            'rows': connection.execute('SELECT version,script_hash,applied_at FROM schema_migrations ORDER BY version').fetchall(),
            'user_version': connection.execute('PRAGMA user_version').fetchone()[0],
            'tables': connection.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall(),
        }
    finally:
        connection.close()


flags = {'creationflags': subprocess.CREATE_NO_WINDOW} if os.name == 'nt' else {}
settings = load_config({'APP_MODE': 'bootstrap'})
database = Path(settings['DATABASE_PATH'])
assert database.is_file()
before_hash = digest(database)
before_metadata = metadata(database)
assert before_metadata['tables'] == [('schema_migrations',)]
assert before_hash == 'f1e90bf07b077c5388594cc9e421ed076e1c10bfcf8a9cec5d6d909065f275d4'
results = {
    'recorded_at': datetime.now(timezone(timedelta(hours=8))).isoformat(),
    'database_kind': '原有本机数据库，同一路径直接启动；非新建库或替代fixture',
    'database_path_relative_to_project': str(database.relative_to(ROOT)),
    'database_before_sha256': before_hash,
    'metadata_before': before_metadata,
    'checkouts': [], 'negative_control': {}, 'tamper': [],
}
work = OUTPUT / 'git-and-db-probes'
work.mkdir(exist_ok=False)
empty = work / 'empty-git-config'
empty.write_bytes(b'')
git_env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
git_env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=str(empty), GIT_ATTR_NOSYSTEM='1')
app_env = {k: v for k, v in os.environ.items()
           if not k.startswith(('SMTP_', 'GIT_'))
           and k not in {'PYTHONPATH', 'APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY'}}
app_env.update(APP_MODE='bootstrap', DATABASE_PATH=str(database),
               SECRET_KEY=secrets.token_hex(32), OTP_HMAC_KEY=secrets.token_hex(32),
               PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1')
runtime = json.loads((OUTPUT / 'runtime/runtime-results.json').read_text('utf-8'))
clean_dist = Path(runtime['clean_directory']) / 'frontend/dist'
SQL_PATH = 'backend/migrations/0001_schema_metadata.sql'
source_sql = (ROOT / SQL_PATH).read_bytes()


def run_app(checkout, args, name, expected=0):
    response = subprocess.run([sys.executable, 'backend/manage.py', *args], cwd=checkout,
                              env=app_env, capture_output=True, text=True, encoding='utf-8',
                              errors='replace', timeout=30, **flags)
    (OUTPUT / f'{name}.log').write_text(
        f'command: python backend/manage.py {" ".join(args)}\nexit_code: {response.returncode}\n'
        + response.stdout + response.stderr, encoding='utf-8')
    assert response.returncode == expected, name
    assert digest(database) == before_hash
    assert metadata(database) == before_metadata
    return {'exit_code': response.returncode, 'log': f'{name}.log'}


def checkout_source(mode, *, attributes=True):
    name = f'{mode}-protected' if attributes else f'{mode}-unprotected'
    parent = work / name
    source = parent / 'source'; source.mkdir(parents=True)
    target = parent / 'checkout'; target.mkdir()
    shutil.copytree(ROOT / 'backend/app', source / 'backend/app', ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copytree(ROOT / 'backend/migrations', source / 'backend/migrations')
    shutil.copyfile(ROOT / 'backend/manage.py', source / 'backend/manage.py')
    if attributes:
        shutil.copyfile(ROOT / '.gitattributes', source / '.gitattributes')

    def git(*args):
        return subprocess.check_output(
            ['git', '-C', str(source), '-c', f'core.autocrlf={mode}', '-c', 'core.eol=crlf',
             '-c', f'core.attributesFile={empty}', *args], env=git_env, stderr=subprocess.PIPE, **flags)

    git('init', '--quiet')
    git('add', '--all')  # 仅隔离目录；没有commit，也不碰主仓库索引。
    blob = git('show', f':{SQL_PATH}')
    git('checkout-index', '--all', '--force', f'--prefix={target.as_posix()}/')
    actual = (target / SQL_PATH).read_bytes()
    shutil.copytree(clean_dist, target / 'frontend/dist')
    return target, {
        'mode': mode, 'attributes': attributes,
        'source_sha256': hashlib.sha256(source_sql).hexdigest(),
        'blob_sha256': hashlib.sha256(blob).hexdigest(),
        'checkout_sha256': hashlib.sha256(actual).hexdigest(),
        'source_equals_blob_equals_checkout': source_sql == blob == actual,
        'checkout_crlf_count': actual.count(b'\r\n'),
        'index_attributes': git('check-attr', '--cached', 'text', 'eol', '--', SQL_PATH).decode().strip(),
        'source_eol_status': git('ls-files', '--eol', '--', SQL_PATH).decode().strip(),
        'actual_checkout_path': str(target / SQL_PATH),
    }


def factory_probe(target, name):
    code = (
        'from app import create_app; app=create_app(); '
        "response=app.test_client().get('/api/system/status'); "
        'assert response.status_code==200; '
        "print(response.get_json()['data']['schema_version'])"
    )
    env = dict(app_env, PYTHONPATH=str(target / 'backend'))
    result = subprocess.run([sys.executable, '-c', code], cwd=target, env=env,
                            capture_output=True, text=True, encoding='utf-8', timeout=30, **flags)
    (OUTPUT / f'{name}.log').write_text(f'exit_code: {result.returncode}\n' + result.stdout + result.stderr,
                                       encoding='utf-8')
    assert result.returncode == 0 and result.stdout.strip() == '1', name
    assert digest(database) == before_hash and metadata(database) == before_metadata
    return {'exit_code': result.returncode, 'schema_version': 1, 'log': f'{name}.log'}


protected = None
for mode in ['true', 'input', 'false']:
    target, details = checkout_source(mode)
    assert details['source_equals_blob_equals_checkout'] and details['checkout_crlf_count'] == 0
    with opened(database) as connection:
        assert validate(connection, target / 'backend/migrations') == 1
    details['validate_original_database'] = 1
    details['init_db_original'] = run_app(target, ['init-db'], f'checkout-{mode}-noop-init')
    details['factory_original'] = factory_probe(target, f'checkout-{mode}-factory')
    results['checkouts'].append(details)
    if mode == 'true':
        protected = target


with socket.socket() as sock:
    sock.bind(('127.0.0.1', 0))
    port = sock.getsockname()[1]
server_log = OUTPUT / 'original-db-waitress.log'
with server_log.open('w', encoding='utf-8') as log:
    process = subprocess.Popen([sys.executable, 'backend/manage.py', 'serve', '--mode', 'bootstrap', '--port', str(port)],
                               cwd=protected, env=app_env, stdout=log, stderr=subprocess.STDOUT,
                               stdin=subprocess.DEVNULL, **flags)
    try:
        base = f'http://127.0.0.1:{port}'
        deadline = time.monotonic() + 25
        while True:
            try:
                with urllib.request.urlopen(base + '/api/system/status', timeout=2) as response:
                    status = json.loads(response.read())
                    assert response.status == 200 and status['data']['schema_version'] == 1
                    assert status['data']['mode'] == 'bootstrap'
                break
            except (OSError, urllib.error.URLError):
                assert process.poll() is None, 'Waitress exited'
                if time.monotonic() >= deadline:
                    raise AssertionError('Waitress startup timeout')
                time.sleep(.1)
        observed = {}
        for path in ['/', '/setup', '/api/system/status']:
            with urllib.request.urlopen(base + path, timeout=3) as response:
                observed[path] = response.status
                assert response.status == 200
        results['original_db_waitress'] = {'url': base, 'http_results': observed,
                                            'source': 'all backend files and SQL from real checkout-index',
                                            'stopped_after_probe': True}
    finally:
        process.terminate()
        process.wait(timeout=10)
assert digest(database) == before_hash and metadata(database) == before_metadata
results['normal_without_head'] = {
    'development': run_app(protected, ['dev', '--mode', 'development'], 'normal-development-refusal', expected=1),
    'demo': run_app(protected, ['serve', '--mode', 'demo'], 'normal-demo-refusal', expected=1),
}


unprotected, details = checkout_source('true', attributes=False)
assert details['checkout_crlf_count'] > 0 and not details['source_equals_blob_equals_checkout']
with opened(database) as connection:
    try:
        validate(connection, unprotected / 'backend/migrations')
        raise AssertionError('unprotected checkout should mismatch')
    except MigrationError as error:
        details['validate_refusal'] = str(error)
details['startup'] = run_app(unprotected, ['serve', '--mode', 'bootstrap'], 'negative-unprotected-startup', expected=1)
details['init_db'] = run_app(unprotected, ['init-db'], 'negative-unprotected-init', expected=1)
results['negative_control'] = details


sql = protected / SQL_PATH
for kind, raw in [('comment', source_sql + b'\n-- deliberate review tamper\n'),
                  ('ddl', source_sql.replace(b'version > 0', b'version > 1'))]:
    assert raw != source_sql
    sql.write_bytes(raw)  # 只改隔离检出文件，原项目SQL保持原字节。
    observations = {'kind': kind, 'tampered_sha256': digest(sql)}
    try:
        with opened(database) as connection:
            validate(connection, protected / 'backend/migrations')
        raise AssertionError('tampered validate accepted')
    except MigrationError as error:
        observations['validate_refusal'] = str(error)
    try:
        upgrade(database, directory=protected / 'backend/migrations')
        raise AssertionError('tampered upgrade accepted')
    except MigrationError as error:
        observations['upgrade_refusal'] = str(error)
    observations['startup'] = run_app(protected, ['serve', '--mode', 'bootstrap'], f'tamper-{kind}-startup', expected=1)
    observations['init_db'] = run_app(protected, ['init-db'], f'tamper-{kind}-init', expected=1)
    results['tamper'].append(observations)
sql.write_bytes(source_sql)
results['startup_after_restoring_checked_out_sql'] = factory_probe(protected, 'restored-checkout-factory')
results['database_after_sha256'] = digest(database)
results['metadata_after'] = metadata(database)
results['database_bytes_and_metadata_unchanged'] = digest(database) == before_hash and metadata(database) == before_metadata
assert results['database_bytes_and_metadata_unchanged']
assert (ROOT / SQL_PATH).read_bytes() == source_sql
results['project_sql_unchanged'] = True
results['git_commits_created'] = 0
results['main_repository_index_used'] = False
(OUTPUT / 'targeted-results.json').write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(results, ensure_ascii=False, indent=2))

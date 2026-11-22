"""本轮评审的额外验证；仅使用临时数据库，不修改交付源码。"""
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = next(parent for parent in Path(__file__).resolve().parents
            if (parent / 'pyproject.toml').is_file() and (parent / 'backend/app').is_dir())
sys.path.insert(0, str(ROOT / 'backend'))
from app import create_app
from app.data.database import get_db, opened, transaction
from app.data.migrations import MIGRATIONS, MigrationError, upgrade, validate
from app.responses import success

results = {'recorded_at': datetime.now(timezone(timedelta(hours=8))).isoformat(), 'checks': []}
app = create_app({'APP_MODE': 'test'})
handles = []
try:
    @app.route('/api/review-write', methods=['POST', 'PUT', 'PATCH', 'DELETE'])
    def write():
        db = get_db()
        handles.append(db)
        with transaction(db):
            db.execute('UPDATE schema_migrations SET applied_at=applied_at+1')
        return success({})

    @app.post('/api/review-fault')
    def fault():
        db = get_db()
        handles.append(db)
        with transaction(db):
            db.execute('UPDATE schema_migrations SET applied_at=0')
            raise RuntimeError('REVIEW-SECRET-SENTINEL')

    client = app.test_client()
    token = client.get('/api/auth/csrf').json['data']['csrf_token']
    for method in ['POST', 'PUT', 'PATCH', 'DELETE']:
        observed = []
        for headers in [{}, {'X-CSRFToken': 'invalid'}, {'X-CSRFToken': token}]:
            response = client.open('/api/review-write', method=method, json={}, headers=headers)
            observed.append(response.status_code)
        assert observed == [422, 422, 200], (method, observed)
        results['checks'].append({'case': f'CSRF-{method}', 'expected': [422, 422, 200], 'actual': observed})
    other = app.test_client()
    assert other.post('/api/review-write', json={}, headers={'X-CSRFToken': token}).status_code == 422
    results['checks'].append({'case': 'CSRF-session-binding', 'actual': 422})
    with opened(app.config['DATABASE_PATH']) as db:
        before = db.execute('SELECT applied_at FROM schema_migrations').fetchone()[0]
    response = client.post('/api/review-fault', json={}, headers={'X-CSRFToken': token})
    assert response.status_code == 500 and 'REVIEW-SECRET-SENTINEL' not in response.text
    with opened(app.config['DATABASE_PATH']) as db:
        assert db.execute('SELECT applied_at FROM schema_migrations').fetchone()[0] == before
    for db in handles:
        try:
            db.execute('SELECT 1')
            raise AssertionError('request connection still open')
        except sqlite3.ProgrammingError:
            pass
    results['checks'].append({'case': 'exception-rollback-close', 'actual': '500 JSON, original value preserved, all five request connections closed'})
finally:
    app.extensions['test_directory'].cleanup()

with TemporaryDirectory(prefix='t01-review-extra-') as name:
    temp = Path(name)
    v1 = temp/'v1'; shutil.copytree(MIGRATIONS, v1)
    v2 = temp/'v2'; shutil.copytree(MIGRATIONS, v2)
    (v2/'0002_probe.sql').write_text('CREATE TABLE review_probe(value TEXT);', encoding='utf-8')
    path = temp/'source.sqlite3'
    upgrade(path, directory=v1)
    with opened(path) as db:
        original = tuple(db.execute('SELECT * FROM schema_migrations').fetchone())
    upgraded = upgrade(path, directory=v2)
    restored = temp/'restored.sqlite3'
    shutil.copyfile(upgraded['backup'], restored)
    with opened(restored) as db:
        assert validate(db, directory=v1) == 1
        assert tuple(db.execute('SELECT * FROM schema_migrations').fetchone()) == original
        assert db.execute("SELECT name FROM sqlite_master WHERE name='review_probe'").fetchone() is None
    results['checks'].append({'case': 'backup-restore-to-another-path', 'actual': 'restored copy validates at v1, original metadata unchanged, no v2 probe table'})
    broken = temp/'broken'; shutil.copytree(MIGRATIONS, broken)
    (broken/'0002_broken.sql').write_text('CREATE TABLE partial(id); INSERT INTO absent VALUES(1);', encoding='utf-8')
    path = temp/'new-failure.sqlite3'
    try:
        upgrade(path, directory=broken)
        raise AssertionError('expected failed migration')
    except sqlite3.DatabaseError:
        pass
    with opened(path) as db:
        assert db.execute('PRAGMA user_version').fetchone()[0] == 0
        assert db.execute("SELECT count(*) FROM sqlite_master WHERE type='table'").fetchone()[0] == 0
    results['checks'].append({'case': 'fresh-whole-chain-failure', 'actual': 'all DDL including metadata rolled back; user_version=0'})

    # Use real Git checkout filters in an isolated repo; do not stage or commit.
    repo = temp/'git-filter'; repo.mkdir()
    subprocess.run(['git', 'init', '--quiet', str(repo)], check=True, capture_output=True)
    original_sql = (MIGRATIONS/'0001_schema_metadata.sql').read_bytes()
    oid = subprocess.check_output(['git', '-C', str(repo), 'hash-object', '-w', '--stdin'], input=original_sql).decode().strip()
    checked_out = subprocess.check_output(['git', '-C', str(repo), '-c', 'core.autocrlf=true', 'cat-file', '--filters', '--path=backend/migrations/0001_schema_metadata.sql', oid])
    path = temp/'checkout.sqlite3'
    upgrade(path, directory=v1)
    checkout_chain = temp/'checkout-chain'; checkout_chain.mkdir()
    (checkout_chain/'0001_schema_metadata.sql').write_bytes(checked_out)
    try:
        with opened(path) as db:
            validate(db, directory=checkout_chain)
        outcome = 'accepted'
    except MigrationError as error:
        outcome = str(error)
    results['line_endings'] = {
        'git_core_autocrlf': subprocess.check_output(['git', '-C', str(ROOT), 'config', '--get', 'core.autocrlf']).decode().strip(),
        'attributes': subprocess.check_output(['git', '-C', str(ROOT), 'check-attr', 'text', 'eol', '--', 'backend/migrations/0001_schema_metadata.sql']).decode().strip(),
        'source_crlf_count': original_sql.count(b'\r\n'), 'checkout_crlf_count': checked_out.count(b'\r\n'),
        'same_sql_after_normalizing_line_endings': original_sql.replace(b'\r\n', b'\n') == checked_out.replace(b'\r\n', b'\n'),
        'original_sha256': hashlib.sha256(original_sql).hexdigest(),
        'checkout_sha256': hashlib.sha256(checked_out).hexdigest(), 'validate_after_git_checkout_filter': outcome,
    }

destination = Path(__file__).with_name('targeted-results.json')
destination.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(results, ensure_ascii=False, indent=2))

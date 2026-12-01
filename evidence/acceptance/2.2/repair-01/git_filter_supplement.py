"""Review-only Git clean/smudge probe: temporary objects, no index/add/commit.

Does NOT execute or claim to pass backend/tests/test_git_checkout.py.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime, timezone
import hashlib
import json
import os
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'backend'))
from app.data.database import opened
from app.data.migrations import upgrade, validate, scripts, MigrationError


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def main():
    records = []
    for mode, autocrlf, attributes, incoming in [
        ('protected-true', 'true', True, False),
        ('protected-input', 'input', True, False),
        ('protected-false', 'false', True, False),
        ('unprotected', 'true', False, False),
        ('incoming-crlf', 'true', True, True),
        ('future-crlf', 'true', True, False),
    ]:
        with TemporaryDirectory(prefix='story22-git-object-review-') as temporary:
            base = Path(temporary)
            repo, checkout = base / 'objects', base / 'filtered'
            repo.mkdir(); checkout.mkdir()
            empty = base / 'empty-config'; empty.write_bytes(b'')
            env = {k: v for k, v in os.environ.items() if not k.startswith(('GIT_', 'SMTP_'))
                   and k not in {'APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY', 'DB_BUSY_TIMEOUT_MS', 'COOKIE_SECURE'}}
            env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=str(empty), GIT_ATTR_NOSYSTEM='1')
            def git(*args, data=None):
                return subprocess.check_output(['git', '-C', str(repo), '-c', f'core.autocrlf={autocrlf}',
                    '-c', 'core.eol=crlf', '-c', f'core.attributesFile={empty}', *args], input=data, env=env, stderr=subprocess.PIPE)
            git('init', '--quiet')
            if attributes:
                (repo / '.gitattributes').write_bytes((ROOT / '.gitattributes').read_bytes())
            source = sorted((ROOT / 'backend/migrations').glob('*.sql'))
            raw_by_name = {p.name: p.read_bytes() for p in source}
            database = base / 'existing.sqlite3'
            upgrade(database)
            before = database.read_bytes()
            future_name = f'{len(scripts()) + 1:04d}_review_probe.sql'
            if mode == 'future-crlf':
                raw_by_name[future_name] = b'-- fictional review only\r\nCREATE TABLE review_probe(value TEXT);\r\n'
            detail = []
            for name, original in raw_by_name.items():
                path = 'backend/migrations/' + name
                raw = original.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n') if incoming else original
                oid = git('hash-object', '-w', '--path=' + path, '--stdin', data=raw).decode().strip()
                blob = git('cat-file', 'blob', oid)
                filtered = git('cat-file', '--filters', '--path=' + path, oid)
                target = checkout / path
                target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(filtered)
                detail.append(dict(path=path, source_sha256=sha(original), blob_sha256=sha(blob),
                                   filtered_sha256=sha(filtered), crlf_count=filtered.count(b'\r\n')))
                if attributes:
                    assert filtered == original.replace(b'\r\n', b'\n') and b'\r\n' not in filtered
            assert not (repo / '.git/index').exists()
            chain = checkout / 'backend/migrations'
            if mode == 'unprotected':
                assert all(x['crlf_count'] > 0 for x in detail)
                with opened(database) as db:
                    try: validate(db, chain)
                    except MigrationError: pass
                    else: raise AssertionError('unprotected checksum mismatch not rejected')
            elif mode == 'future-crlf':
                result = upgrade(database, directory=chain)
                assert result['version'] == 9 and result['applied'] == 1
                with opened(result['backup']) as db: assert validate(db) == 8
                with opened(database) as db:
                    assert validate(db, chain) == 9
                    assert db.execute("SELECT name FROM sqlite_master WHERE name='review_probe'").fetchone()
            else:
                assert upgrade(database, directory=chain)['applied'] == 0
                with opened(database) as db: assert validate(db, chain) == 8
                # Normal startup is in the filtered temporary tree, with explicit fictional settings.
                shutil.copytree(ROOT / 'backend/app', checkout / 'backend/app', ignore=shutil.ignore_patterns('__pycache__'))
                env.update(PYTHONPATH=str(checkout / 'backend'), PYTHONIOENCODING='utf-8')
                settings = dict(APP_MODE='bootstrap', DATABASE_PATH=str(database), SECRET_KEY='review-fictional-signing-' * 3,
                                OTP_HMAC_KEY='review-fictional-otp-' * 4)
                code = f"from app import create_app; a=create_app({settings!r}); assert a.test_client().get('/api/system/status').status_code==200"
                result = subprocess.run([sys.executable, '-c', code], cwd=checkout, env=env, capture_output=True, timeout=30)
                assert result.returncode == 0, result.stderr.decode(errors='replace')
                if incoming:
                    altered = chain / source[0].name
                    altered.write_bytes(altered.read_bytes() + b'\n-- deliberate content change\n')
                    for action in ('validate', 'upgrade', 'startup'):
                        if action == 'startup':
                            rejected = subprocess.run([sys.executable, '-c', code], cwd=checkout, env=env, capture_output=True, timeout=30)
                            assert rejected.returncode != 0 and b'MigrationError' in rejected.stderr
                        else:
                            try:
                                if action == 'upgrade': upgrade(database, directory=chain)
                                else:
                                    with opened(database) as db: validate(db, chain)
                            except MigrationError: pass
                            else: raise AssertionError('content change not rejected: ' + action)
            if mode != 'future-crlf': assert database.read_bytes() == before
            records.append(dict(case=mode, autocrlf=autocrlf, attributes=attributes,
                                all_migrations=detail, temporary_index_created=False, passed=True))
    result = dict(observed_at=datetime.now(timezone.utc).isoformat(), original_six_tests_executed=False,
                  method='hash-object clean + cat-file --filters smudge in temporary object repository; no Git index',
                  original_future_probe='0006_probe conflicts with existing 0006_servers; inherited from baseline',
                  cases=records)
    (Path(__file__).parent / 'git-filter-supplement.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print('6 supplemental cases passed; original six tests remain NOT EXECUTED; no Git staging or index.')


if __name__ == '__main__':
    main()


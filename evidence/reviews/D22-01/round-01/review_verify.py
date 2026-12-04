"""Independent review recorder. Writes only this new review directory and its new scratch root."""
from datetime import datetime, timezone, timedelta
import difflib
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import uuid
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
DELIVERY = ROOT / 'evidence/system-verification/2026-12-05-01'
TZ = timezone(timedelta(hours=8))


def now():
    return datetime.now(TZ).isoformat()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def environment(scratch):
    keys = {'APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY', 'DB_BUSY_TIMEOUT_MS',
            'COOKIE_SECURE', 'PYTEST_ADDOPTS', 'PYTEST_PLUGINS'}
    env = {k: v for k, v in os.environ.items()
           if k not in keys and not k.startswith(('SMTP_', 'GIT_', 'PYTHON'))}
    env.update(PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', PYTHONNOUSERSITE='1',
               PYTEST_DISABLE_PLUGIN_AUTOLOAD='1', GIT_CONFIG_NOSYSTEM='1',
               GIT_CONFIG_GLOBAL=str(scratch / 'empty-config'), GIT_ATTR_NOSYSTEM='1',
               TEMP=str(scratch), TMP=str(scratch))
    return env


def git(*args):
    scratch = Path(read(OUT / 'review-start.json')['scratch'])
    return subprocess.check_output(['git', '-C', str(ROOT), *args], env=environment(scratch))


def init():
    assert not (OUT / 'review-start.json').exists()
    scratch = (ROOT.parent / '_codex-isolated-validation' / ('d22-review-20261205-' + uuid.uuid4().hex[:12])).resolve()
    assert not scratch.exists() and not scratch.is_relative_to(ROOT) and not ROOT.is_relative_to(scratch)
    assert scratch.parent == (ROOT.parent / '_codex-isolated-validation').resolve()
    print(json.dumps({'verified_new_absolute_scratch_before_any_git': str(scratch)}, ensure_ascii=True), flush=True)
    scratch.mkdir(parents=True)
    (scratch / 'empty-config').write_bytes(b'')
    baseline = read(DELIVERY / 'baseline.json')
    # These are explicitly enumerated project source/planning/evidence files, never instance/config/DB.
    paths = set(baseline['files'])
    paths.update(p.relative_to(ROOT).as_posix() for p in DELIVERY.rglob('*') if p.is_file())
    paths.update(['backend/tests/test_git_checkout_isolation.py',
                  '_bmad-output/implementation-artifacts/spec-d22-01-git-validation.md'])
    save('review-start.json', dict(observed_at=now(), root=str(ROOT), scratch=str(scratch),
         index_sha256=digest(ROOT / '.git/index'), files={p: digest(ROOT / p) for p in sorted(paths)}))
    audit('initial-audit.json')
    patch = []
    for name in ['backend/tests/test_git_checkout.py', 'backend/tests/test_git_checkout_isolation.py']:
        old = git('show', 'HEAD:' + name) if name.endswith('/test_git_checkout.py') else b''
        new = (ROOT / name).read_bytes()
        patch.append(f'diff --git a/{name} b/{name}\n')
        if not old:
            patch.append('new file mode 100644\n')
        patch.extend(difflib.unified_diff(old.decode('utf-8').replace('\r\n', '\n').splitlines(keepends=True),
            new.decode('utf-8').replace('\r\n', '\n').splitlines(keepends=True),
            fromfile='a/' + name if old else '/dev/null', tofile='b/' + name))
    actual = ''.join(patch).replace('\r\n', '\n')
    (OUT / 'actual-source.patch').write_text(actual, encoding='utf-8', newline='\n')
    (OUT / 'tracked-git-diff.patch').write_bytes(git('diff', 'HEAD', '--no-ext-diff'))
    (OUT / 'claims.md').write_text((DELIVERY / 'd22-report.md').read_text(encoding='utf-8'), encoding='utf-8')
    assert digest(OUT / 'actual-source.patch') == read(DELIVERY / 'd22-delivery.json')['patch_sha256']


def audit(label):
    start = read(OUT / 'review-start.json')
    baseline = read(DELIVERY / 'baseline.json')
    checked = {p: dict(expected=h, actual=digest(ROOT / p)) for p, h in baseline['files'].items()}
    final = read(DELIVERY / 'final-manifest.json')
    delivered = [dict(path=f['path'], matches=(ROOT / f['path']).stat().st_size == f['size']
                     and digest(ROOT / f['path']) == f['sha256']) for f in final['files']]
    tracked = git('diff', 'HEAD', '--name-only').decode('utf-8').splitlines()
    result = dict(observed_at=now(), head=git('rev-parse', 'HEAD').decode().strip(),
        branch=git('branch', '--show-current').decode().strip(),
        staged_paths=git('diff', '--cached', '--name-only').decode(),
        index_sha256=digest(ROOT / '.git/index'),
        index_matches_development_baseline=digest(ROOT / '.git/index') == baseline['index_sha256'],
        tracked_changed_paths=tracked, protected_count=len(checked),
        protected_changes=[p for p, h in checked.items() if h['actual'] != h['expected']],
        all_protected_fingerprints=checked, delivered_fingerprints=delivered,
        files_changed_since_review_start=[p for p, h in start['files'].items() if digest(ROOT / p) != h],
        before_test_equals_head=(DELIVERY / 'before/test_git_checkout.py').read_bytes() == git('show', 'HEAD:backend/tests/test_git_checkout.py'),
        before_conftest_equals_head=(DELIVERY / 'before/conftest.py').read_bytes() == git('show', 'HEAD:backend/tests/conftest.py'),
        status=git('status', '--porcelain=v1', '-uall').decode('utf-8'))
    save(label, result)
    print(json.dumps({k: v for k, v in result.items() if k not in {'all_protected_fingerprints', 'delivered_fingerprints', 'status'}}, ensure_ascii=True))
    print(json.dumps({'delivery_files': len(delivered), 'delivery_mismatches': [f for f in delivered if not f['matches']]}))


def run(label, before=False):
    start = read(OUT / 'review-start.json')
    scratch = Path(start['scratch']).resolve()
    stage = scratch / label
    assert not stage.exists() and not (OUT / (label + '.xml')).exists()
    assert stage.is_relative_to(scratch) and not stage.is_relative_to(ROOT)
    stage.mkdir()
    cwd = ROOT
    targets = ['backend/tests/test_git_checkout.py', 'backend/tests/test_git_checkout_isolation.py',
               'backend/tests/test_migrations.py', 'backend/tests/test_test_isolation.py']
    if before:
        cwd = stage / 'fictional-source'
        for folder in ['app', 'migrations']:
            shutil.copytree(ROOT / 'backend' / folder, cwd / 'backend' / folder,
                            ignore=shutil.ignore_patterns('__pycache__'))
        tests = cwd / 'backend/tests'
        tests.mkdir()
        for name in ['conftest.py', 'test_git_checkout.py']:
            shutil.copy2(DELIVERY / 'before' / name, tests / name)
        shutil.copy2(ROOT / 'backend/tests/test_git_checkout_isolation.py', tests)
        shutil.copy2(ROOT / '.gitattributes', cwd)
        shutil.copy2(ROOT / 'pyproject.toml', cwd)
        targets = ['backend/tests/test_git_checkout.py'] if label == 'before-six' else [
            'backend/tests/test_git_checkout_isolation.py::test_checked_out_app_ignores_fictional_config_and_environment']
    command = [sys.executable, '-B', '-m', 'pytest', '-p', 'no:cacheprovider', '-vv', '-s',
               '--basetemp', str(stage / 'pytest'), '--junitxml', str(OUT / (label + '.xml')), *targets]
    meta = dict(started_at=now(), cwd=str(cwd.resolve()), command=command,
                temporary_root_verified=str(stage.resolve()), outer_guard=False,
                source_fingerprints={str(p.relative_to(cwd)): digest(p) for p in (cwd / 'backend/tests').glob('*.py')})
    save(label + '-command.json', meta)
    print(json.dumps(meta, ensure_ascii=True), flush=True)
    with (OUT / (label + '.log')).open('wb') as log:
        result = subprocess.run(command, cwd=cwd, env=environment(scratch), stdout=log, stderr=subprocess.STDOUT)
    cases = []
    for case in ET.parse(OUT / (label + '.xml')).iter('testcase'):
        cases.append(dict(module=case.get('classname'), name=case.get('name'),
            result='failed' if case.find('failure') is not None else 'error' if case.find('error') is not None else 'skipped' if case.find('skipped') is not None else 'passed'))
    meta.update(finished_at=now(), returncode=result.returncode, cases=cases)
    save(label + '-command.json', meta)
    print(json.dumps({'label': label, 'returncode': result.returncode, 'results': cases}, ensure_ascii=True))


if __name__ == '__main__':
    if sys.argv[1] == 'init':
        init()
    elif sys.argv[1] == 'audit':
        audit('final-audit.json')
    else:
        run(sys.argv[1], before=sys.argv[1].startswith('before-'))

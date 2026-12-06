"""Sequential independent recheck; all injected faults use this review's fresh fictional copies."""
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import socket
import sqlite3
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
FIX = ROOT / 'evidence/course-reproduction/fix-01'
OVERLAY = ['scripts/course_demo.py', 'scripts/build_frontend.mjs', 'frontend/package.json',
           'backend/tests/test_course_demo.py', 'docs/course-demo.md', 'README.md']


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot(path):
    return {p.relative_to(path).as_posix(): sha(p) for p in sorted(path.rglob('*')) if p.is_file()}


def save(name, data):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def env():
    return {k: v for k, v in os.environ.items()
            if not k.upper().startswith(('SMTP_', 'PYTHON', 'UV_', 'NPM_CONFIG_'))
            and k.upper() not in {'APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY',
                                  'COOKIE_SECURE', 'DB_BUSY_TIMEOUT_MS', 'VIRTUAL_ENV'}} | {
                                      'PYTHONIOENCODING': 'utf-8', 'PYTHONNOUSERSITE': '1'}


def run(label, command, cwd, *, expected=0, environment=None):
    started = datetime.now(timezone.utc).isoformat()
    result = subprocess.run(list(map(str, command)), cwd=cwd, env=environment or env(),
                            capture_output=True, text=True, encoding='utf-8', timeout=180)
    (OUT / (label + '.log')).write_text(result.stdout + result.stderr, encoding='utf-8')
    save(label + '-command.json', {'command': list(map(str, command)), 'cwd': str(cwd),
         'started_at_utc': started, 'ended_at_utc': datetime.now(timezone.utc).isoformat(),
         'returncode': result.returncode, 'expected': expected})
    print(label, 'returncode', result.returncode, flush=True)
    assert result.returncode == expected, f'{label}: unexpected return code; see retained log'
    return result


def paths():
    state = json.loads((OUT / 'stage.json').read_text(encoding='utf-8'))
    return Path(state['stage']), Path(state['source']), Path(state['runtime'])


def free_port():
    with socket.socket() as probe:
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        probe.bind(('127.0.0.1', 0))
        return probe.getsockname()[1]


def assert_free(port):
    with socket.socket() as probe:
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        probe.bind(('127.0.0.1', port))


def preflight():
    manifest = json.loads((FIX / 'delivery-manifest.json').read_text(encoding='utf-8'))
    baseline = json.loads((FIX / 'baseline.json').read_text(encoding='utf-8'))
    bad = [e['path'] for e in manifest['files'] if sha(ROOT / e['path']) != e['sha256']
           or (ROOT / e['path']).stat().st_size != e['size']]
    protected = [p for p, h in baseline['protected'].items() if sha(ROOT / p) != h]
    for group in ['build_files', 'build_inputs']:
        bad.extend(p for p, h in manifest[group].items() if sha(ROOT / p) != h)
    original = ROOT / 'evidence/reviews/course-demo/round-01'
    original_manifest = json.loads((original / 'evidence-manifest.json').read_text(encoding='utf-8'))
    original_bad = [e['path'] for e in original_manifest['files'] if sha(original / e['path']) != e['sha256']]
    data = {'head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'branch': subprocess.check_output(['git', 'branch', '--show-current'], cwd=ROOT, text=True).strip(),
            'index_sha256': sha(ROOT / '.git/index'), 'delivery_files': len(manifest['files']),
            'build_inputs': len(manifest['build_inputs']), 'build_outputs': len(manifest['build_files']),
            'delivery_mismatch': bad, 'protected_count': len(baseline['protected']), 'protected_changes': protected,
            'round_01_files_checked': len(original_manifest['files']), 'round_01_changes': original_bad,
            'round_01_manifest_sha256': sha(original / 'evidence-manifest.json'),
            'original_issue_status': 'RCD-01/RCD-02 open/P2; first-round changes-required preserved',
            'tracked_diff_sha256': hashlib.sha256(subprocess.check_output(['git', 'diff', 'HEAD', '--binary'], cwd=ROOT, stderr=subprocess.DEVNULL)).hexdigest()}
    save('preflight.json', data)
    assert not bad and not protected and not original_bad
    assert data['head'] == manifest['head'] and data['index_sha256'] == baseline['index_sha256']
    for name in ['delivery-manifest.json', 'fix-only.patch', 'candidate-full.patch']:
        shutil.copyfile(FIX / name, OUT / ('reviewed-' + name))
    print('preflight passed', flush=True)


def setup():
    stage = Path(tempfile.mkdtemp(prefix='course-demo-round02-', dir=ROOT.parent))
    source = stage / '源码 source'
    source.mkdir()
    command = ['git', '-c', 'core.autocrlf=false', 'archive', 'HEAD', 'backend', 'frontend',
               'scripts', 'pyproject.toml', 'uv.lock', '.python-version', '.gitattributes']
    archive = subprocess.check_output(command, cwd=ROOT)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(source, filter='data')
    for name in OVERLAY:
        dest = source / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, dest)
    userconfig = stage / 'empty-user.npmrc'
    globalconfig = stage / 'empty-global.npmrc'
    userconfig.write_text('', encoding='utf-8')
    globalconfig.write_text('', encoding='utf-8')
    environment = env() | {'NPM_CONFIG_USERCONFIG': str(userconfig), 'NPM_CONFIG_GLOBALCONFIG': str(globalconfig),
                           'NPM_CONFIG_CACHE': str(stage / 'npm-cache')}
    save('stage.json', {'stage': str(stage), 'source': str(source), 'runtime': str(stage / '演示 data'),
         'archive_command': command, 'overlay_sha256': {n: sha(ROOT / n) for n in OVERLAY},
         'fresh_venv': not (source / '.venv').exists(), 'fresh_node_modules': not (source / 'frontend/node_modules').exists(),
         'method': 'fresh archive of required source paths; full clone evidence reused from fix-01'})
    run('install-python', [shutil.which('uv'), '--no-config', 'sync', '--frozen', '--group', 'dev'], source, environment=environment)
    run('install-node', [shutil.which('npm.cmd'), '--prefix', 'frontend', 'ci'], source, environment=environment)
    run('build', [shutil.which('npm.cmd'), '--prefix', 'frontend', 'run', 'build'], source, environment=environment)
    manifest = json.loads((FIX / 'delivery-manifest.json').read_text(encoding='utf-8'))
    outputs = {n: sha(source / n) for n in manifest['build_files']}
    save('build-match.json', {'outputs': outputs, 'all_match': outputs == manifest['build_files']})
    assert outputs == manifest['build_files']
    run('targeted-20', [source / '.venv/Scripts/python.exe', '-B', '-m', 'pytest', 'backend/tests/test_course_demo.py',
                        '-q', '--junitxml=' + str(OUT / 'targeted-20.xml')], source)
    run('prepare', [source / '.venv/Scripts/python.exe', '-B', 'scripts/course_demo.py', 'prepare',
                    '--directory', '../演示 data'], source)


def audit_run():
    # Called only as a child, before importing the copied app. Record paths as booleans, never contents.
    source, runtime, action, port, output = sys.argv[2:]
    source, runtime = Path(source), Path(runtime)
    audit = {'sqlite_connect_attempts': 0, 'sqlite_open_handles': 0, 'network_connect_attempts': 0}
    allowed = runtime / 'instance/app.sqlite3'
    def hook(event, args):
        if event == 'sqlite3.connect':
            audit['sqlite_connect_attempts'] += 1
            assert str(args[0]) in {str(allowed), allowed.as_uri() + '?mode=rw', allowed.as_uri() + '?mode=rwc'}
        elif event == 'sqlite3.connect/handle':
            audit['sqlite_open_handles'] += 1
        elif event == 'socket.connect':
            audit['network_connect_attempts'] += 1
            raise AssertionError('independent fictional recheck forbids network connections in failed startup probes')
    sys.addaudithook(hook)
    sys.argv = [str(source / 'scripts/course_demo.py'), action, '--directory', str(runtime), '--port', port]
    try:
        runpy.run_path(sys.argv[0], run_name='__main__')
    finally:
        Path(output).write_text(json.dumps(audit, indent=2) + '\n', encoding='utf-8')


def rcd02():
    stage, source, runtime = paths()
    outcomes = []
    cases = ['short-secret', 'damaged-db', 'array-metadata', 'bad-fields', 'bad-toml', 'wrong-schema', 'bad-credentials']
    for fault in cases:
        target = stage / ('fault-' + fault)
        shutil.copytree(runtime, target)
        if fault == 'short-secret':
            file = target / 'instance/config.toml'
            file.write_text(re.sub(r'SECRET_KEY = "[^"]+"', 'SECRET_KEY = "short"', file.read_text(encoding='utf-8')), encoding='utf-8')
        elif fault == 'damaged-db':
            (target / 'instance/app.sqlite3').write_bytes(b'independent fictional damaged database sentinel')
        elif fault == 'array-metadata':
            (target / 'course-demo.json').write_text('[]', encoding='utf-8')
        elif fault == 'bad-fields':
            value = json.loads((target / 'course-demo.json').read_text(encoding='utf-8'))
            value['frontend_inputs'] = {'frontend/index.html': 7}
            (target / 'course-demo.json').write_text(json.dumps(value), encoding='utf-8')
        elif fault == 'bad-toml':
            (target / 'instance/config.toml').write_text('broken=[', encoding='utf-8')
        elif fault == 'wrong-schema':
            with sqlite3.connect(target / 'instance/app.sqlite3') as db:
                db.execute('PRAGMA user_version=999')
        elif fault == 'bad-credentials':
            (target / 'instance/fictional-credentials.json').write_text('[]', encoding='utf-8')
        before = snapshot(target)
        port = free_port()
        action = 'credentials' if fault == 'bad-credentials' else 'serve'
        result = run('RCD02-' + fault, [source / '.venv/Scripts/python.exe', '-B', Path(__file__).resolve(),
             'audit-run', source, target, action, port, OUT / ('RCD02-' + fault + '-audit.json')], source, expected=1)
        audit = json.loads((OUT / ('RCD02-' + fault + '-audit.json')).read_text(encoding='utf-8'))
        assert 'Traceback' not in result.stderr and '课程演示拒绝' in result.stderr
        assert all(s in result.stderr for s in ['保留现场', '全新目录'])
        assert before == snapshot(target)
        assert_free(port)
        assert audit['network_connect_attempts'] == 0
        if fault in ['damaged-db', 'wrong-schema']:
            assert audit['sqlite_open_handles'] > 0, 'must reach actual copied database, not fail at unrelated validation'
        outcomes.append({'fault': fault, 'returncode': result.returncode, 'no_traceback': True,
             'actionable_recovery_message': True, 'all_files_unchanged': True, 'file_count': len(before),
             'port_free': True, 'audit': audit})
    save('RCD02-results.json', outcomes)


def build_boundaries():
    stage, source, runtime = paths()
    marker = source / 'frontend/dist/course-build.json'
    raw = marker.read_bytes()
    original = json.loads(raw)
    before_runtime = snapshot(runtime)
    outcomes = []
    cases = ['array', 'bad-input-map', 'bad-output-map', 'bad-version', 'wrong-output-hash', 'missing-record', 'changed-output']
    for case in cases:
        value = json.loads(raw)
        html = source / 'frontend/dist/index.html'
        original_html = html.read_bytes()
        if case == 'array': value = []
        elif case == 'bad-input-map': value['inputs'] = []
        elif case == 'bad-output-map': value['outputs'] = {'frontend/dist/index.html': None}
        elif case == 'bad-version': value['version'] = '1'
        elif case == 'wrong-output-hash': value['outputs']['frontend/dist/index.html'] = '0' * 64
        elif case == 'changed-output': html.write_bytes(original_html + b'<!-- independent output mutation -->')
        marker.write_text(json.dumps(value), encoding='utf-8')
        if case == 'missing-record': marker.rename(stage / 'missing-build-record-preserved.json')
        dest = stage / ('must-not-create-' + case)
        result = run('RCD01-build-' + case, [source / '.venv/Scripts/python.exe', '-B', 'scripts/course_demo.py',
                     'prepare', '--directory', dest], source, expected=1)
        assert 'npm.cmd --prefix frontend run build' in result.stderr and 'Traceback' not in result.stderr
        assert not dest.exists() and snapshot(runtime) == before_runtime
        outcomes.append({'case': case, 'prepare_refused_before_writes': True, 'old_runtime_unchanged': True})
        # Only our own injected source specimens are restored; no runtime/config/database is reset.
        marker.write_bytes(raw)
        html.write_bytes(original_html)
    save('RCD01-build-boundaries.json', outcomes)


def rcd01_stale():
    stage, source, runtime = paths()
    before_runtime = snapshot(runtime)
    page = source / 'frontend/src/views/LoginView.vue'
    raw = page.read_bytes()
    (stage / 'original-LoginView.vue').write_bytes(raw)
    new = raw.replace('<h1>登录</h1>'.encode(), '<h1>独立复验新版登录页</h1>'.encode())
    assert new != raw
    page.write_bytes(new)
    port = free_port()
    for action, target in [('serve', runtime), ('prepare', stage / 'must-not-create-stale')]:
        result = run('RCD01-stale-' + action, [source / '.venv/Scripts/python.exe', '-B', 'scripts/course_demo.py',
                     action, '--directory', target, '--port', port], source, expected=1)
        assert '旧构建' in result.stderr and 'npm.cmd --prefix frontend run build' in result.stderr
        assert 'Traceback' not in result.stderr
    assert not (stage / 'must-not-create-stale').exists() and snapshot(runtime) == before_runtime
    assert_free(port)
    save('RCD01-stale-results.json', {'visible_heading_change': '登录 -> 独立复验新版登录页',
        'before_source_sha256': hashlib.sha256(raw).hexdigest(), 'after_source_sha256': sha(page),
        'stale_serve_refused': True, 'new_prepare_without_build_refused': True,
        'all_old_runtime_files_unchanged': True, 'file_count': len(before_runtime), 'port_free': True})
    environment = env() | {'NPM_CONFIG_USERCONFIG': str(stage / 'empty-user.npmrc'),
        'NPM_CONFIG_GLOBALCONFIG': str(stage / 'empty-global.npmrc'), 'NPM_CONFIG_CACHE': str(stage / 'npm-cache')}
    run('RCD01-rebuild', [shutil.which('npm.cmd'), '--prefix', 'frontend', 'run', 'build'], source, environment=environment)
    run('RCD01-rebuilt-prepare', [source / '.venv/Scripts/python.exe', '-B', 'scripts/course_demo.py', 'prepare',
         '--directory', '../重建 demo'], source)
    assert snapshot(runtime) == before_runtime


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    {'preflight': preflight, 'setup': setup, 'rcd02': rcd02, 'build-boundaries': build_boundaries,
     'rcd01': rcd01_stale, 'audit-run': audit_run}[sys.argv[1]]()

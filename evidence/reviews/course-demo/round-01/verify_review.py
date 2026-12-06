"""Independent, sequential review probes. Only fresh fictional runtime data are used."""
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import http.cookiejar
import urllib.request
import urllib.error
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def save(name, data):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def environment():
    return {k: v for k, v in os.environ.items()
            if not k.upper().startswith(('SMTP_', 'PYTHON', 'NPM_CONFIG_', 'UV_'))
            and k.upper() not in {'APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY',
                                  'COOKIE_SECURE', 'DB_BUSY_TIMEOUT_MS', 'VIRTUAL_ENV'}} | {
                                      'PYTHONIOENCODING': 'utf-8', 'PYTHONNOUSERSITE': '1'}


def run(label, command, cwd, env=None, expected=0):
    started = datetime.now(timezone.utc).isoformat()
    result = subprocess.run(list(map(str, command)), cwd=cwd, env=env or environment(),
                            capture_output=True, text=True, encoding='utf-8', timeout=180)
    (OUT / (label + '.log')).write_text(result.stdout + result.stderr, encoding='utf-8')
    save(label + '-command.json', {'command': list(map(str, command)), 'cwd': str(cwd),
                                 'started_at_utc': started, 'ended_at_utc': datetime.now(timezone.utc).isoformat(),
                                 'returncode': result.returncode, 'expected': expected})
    print(label, 'returncode', result.returncode, flush=True)
    return result


def preflight():
    source = ROOT / 'evidence/course-reproduction/run-01'
    manifest = json.loads((source / 'delivery-manifest.json').read_text(encoding='utf-8'))
    baseline = json.loads((source / 'baseline.json').read_text(encoding='utf-8'))
    diffindex = json.loads((source / 'worktree-diff-index.json').read_text(encoding='utf-8'))
    mismatch = [e['path'] for e in manifest['files'] if sha(ROOT / e['path']) != e['sha256']
                or (ROOT / e['path']).stat().st_size != e['size']]
    protected = baseline['protected']
    if isinstance(protected, dict):
        changed = [p for p, h in protected.items() if sha(ROOT / p) != h]
    else:
        changed = [e['path'] for e in protected if sha(ROOT / e['path']) != e['sha256']]
    olduntracked = diffindex['all_nonexcluded_untracked']
    untracked_changed = [e['path'] for e in olduntracked if sha(ROOT / e['path']) != e['sha256']]
    fullpatch = Path(diffindex['full_text_diff_local_temp'])
    patch_valid = fullpatch.is_file() and sha(fullpatch) == diffindex['sha256']
    tracked = subprocess.check_output(['git', 'diff', 'HEAD', '--binary'], cwd=ROOT)
    (OUT / 'tracked-diff-at-review.patch').write_bytes(tracked)
    save('preflight.json', {'head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
         'branch': subprocess.check_output(['git', 'branch', '--show-current'], cwd=ROOT, text=True).strip(),
         'delivery_files_checked': len(manifest['files']), 'delivery_mismatch': mismatch,
         'protected_files_checked': len(protected), 'protected_changes': changed,
         'preexisting_untracked_checked': len(olduntracked), 'preexisting_untracked_changes': untracked_changed,
         'full_worktree_patch_matches_index': patch_valid, 'full_worktree_patch_bytes': diffindex['bytes'],
         'index_sha256': sha(ROOT / '.git/index'), 'status': subprocess.check_output(['git', 'status', '--short'], cwd=ROOT, text=True, encoding='utf-8'),
         'excluded_local_only': diffindex['excluded_local_only']})
    assert not mismatch and not changed and not untracked_changed and patch_valid
    shutil.copyfile(source / 'delivery-source.patch', OUT / 'reviewed-candidate.patch')
    shutil.copyfile(source / 'delivery-manifest.json', OUT / 'reviewed-delivery-manifest.json')
    print('preflight passed', flush=True)


def setup():
    stage = Path(tempfile.mkdtemp(prefix='course-demo-independent-', dir=ROOT.parent))
    checkout = stage / 'source copy'
    checkout.mkdir()
    # Fresh source extraction, no instance/.env/old runtime/dependencies. Prior full-clone evidence is reused separately.
    archive = subprocess.check_output(['git', 'archive', 'HEAD', 'backend', 'frontend', 'scripts',
                                       'pyproject.toml', 'uv.lock', '.python-version', 'README.md'], cwd=ROOT)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(checkout, filter='data')
    for p in ['scripts/course_demo.py', 'backend/tests/test_course_demo.py', 'docs/course-demo.md', 'README.md']:
        dest = checkout / p
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / p, dest)
    dummy_user = stage / 'empty-user.npmrc'
    dummy_global = stage / 'empty-global.npmrc'
    dummy_user.write_text('', encoding='utf-8')
    dummy_global.write_text('', encoding='utf-8')
    env = environment() | {'NPM_CONFIG_USERCONFIG': str(dummy_user), 'NPM_CONFIG_GLOBALCONFIG': str(dummy_global),
                           'NPM_CONFIG_CACHE': str(stage / 'npm-cache')}
    save('stage.json', {'stage': str(stage), 'source': str(checkout), 'runtime': str(stage / '演示 data'),
                       'source_method': 'git archive HEAD runtime/source paths plus four fingerprinted candidate files; prior full-clone evidence reused',
                       'fresh_venv': not (checkout / '.venv').exists(), 'fresh_node_modules': not (checkout / 'frontend/node_modules').exists(),
                       'secrets_or_personal_data_copied': False})
    assert run('independent-install-python', [shutil.which('uv'), '--no-config', 'sync', '--frozen', '--group', 'dev'], checkout, env).returncode == 0
    assert run('independent-install-node', [shutil.which('npm.cmd'), '--prefix', 'frontend', 'ci'], checkout, env).returncode == 0
    assert run('independent-build', [shutil.which('npm.cmd'), '--prefix', 'frontend', 'run', 'build'], checkout, env).returncode == 0
    python = checkout / '.venv/Scripts/python.exe'
    assert run('independent-targeted', [python, '-B', '-m', 'pytest', 'backend/tests/test_course_demo.py', '-q',
                                       '--junitxml=' + str(OUT / 'independent-targeted.xml')], checkout, env).returncode == 0
    assert run('independent-prepare', [python, '-B', 'scripts/course_demo.py', 'prepare', '--directory', '../演示 data'], checkout, env).returncode == 0
    build = {p.relative_to(checkout).as_posix(): sha(p) for p in (checkout / 'frontend/dist').rglob('*') if p.is_file()}
    save('fresh-source-check.json', {'build_sha256': build, 'matches_original_build': all(sha(ROOT / p) == h for p, h in build.items()),
                                   'tool_same': sha(checkout / 'scripts/course_demo.py') == sha(ROOT / 'scripts/course_demo.py'),
                                   'tests_same': sha(checkout / 'backend/tests/test_course_demo.py') == sha(ROOT / 'backend/tests/test_course_demo.py')})


def stage_paths():
    name = 'canonical-stage.json' if '--canonical' in sys.argv else 'stage.json'
    data = json.loads((OUT / name).read_text(encoding='utf-8'))
    return Path(data['stage']), Path(data['source']), Path(data['runtime'])


def boundaries():
    stage, source, runtime = stage_paths()
    python = source / '.venv/Scripts/python.exe'
    script = source / 'scripts/course_demo.py'
    # Check fingerprint before/after a visible frontend-only edit, without changing the submitted files.
    worker = """import importlib.util,sys,json
from pathlib import Path
s=importlib.util.spec_from_file_location('review_demo',sys.argv[1]);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
d=m.validated(Path(sys.argv[2]));print(json.dumps({'validated':True,'state':d['state']}))
"""
    view = source / 'frontend/src/views/LoginView.vue'
    original = view.read_bytes()
    before = sha(view)
    changed = original.decode('utf-8').replace('<h1>登录</h1>', '<h1>独立评审新版登录页</h1>')
    assert changed.encode('utf-8') != original
    view.write_text(changed, encoding='utf-8')
    after = sha(view)
    result = run('probe-frontend-source-change', [python, '-B', '-c', worker, script, runtime], source)
    save('frontend-source-change.json', {'changed_file': 'frontend/src/views/LoginView.vue',
         'before_sha256': before, 'after_sha256': after, 'dist_untouched': True,
         'visible_change': 'h1 登录 -> 独立评审新版登录页', 'validated_returncode': result.returncode,
         'accepted_despite_source_change': result.returncode == 0})
    # Preserve a separate changed-source specimen locally; restore only our own fresh source copy.
    shutil.copyfile(view, stage / 'frontend-changed-specimen.vue')
    view.write_bytes(original)
    invalid = stage / 'invalid-secret'
    shutil.copytree(runtime, invalid)
    config = invalid / 'instance/config.toml'
    import re
    config.write_text(re.sub(r'SECRET_KEY = "[^"]+"', 'SECRET_KEY = "short"', config.read_text(encoding='utf-8')), encoding='utf-8')
    run('probe-invalid-secret', [python, '-B', script, 'serve', '--directory', invalid, '--port', '18467'], source, expected=1)
    damaged = stage / 'damaged-db'
    shutil.copytree(runtime, damaged)
    (damaged / 'instance/app.sqlite3').write_bytes(b'fictional damaged database sentinel')
    run('probe-damaged-db', [python, '-B', script, 'serve', '--directory', damaged, '--port', '18467'], source, expected=1)
    metadata = stage / 'bad-metadata'
    shutil.copytree(runtime, metadata)
    (metadata / 'course-demo.json').write_text('[]', encoding='utf-8')
    run('probe-bad-metadata', [python, '-B', script, 'serve', '--directory', metadata, '--port', '18467'], source, expected=1)
    # A cached wrong module must be rejected before the factory reads config; factory is a sentinel only.
    import_probe = """import importlib.util,sys,types
from pathlib import Path
s=importlib.util.spec_from_file_location('d',sys.argv[1]);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
a=types.ModuleType('app');c=types.ModuleType('app.config');c.PROJECT_ROOT=Path(sys.argv[2]).parent/'wrong-fake-root'
def forbidden(*x):raise AssertionError('factory must not run')
a.create_app=forbidden;sys.modules['app']=a;sys.modules['app.config']=c
try:m.application(Path(sys.argv[2]),'demo')
except m.DemoError:print('wrong import refused before factory')
else:raise AssertionError('wrong import accepted')
"""
    assert run('probe-wrong-import', [python, '-B', '-c', import_probe, script, runtime], source).returncode == 0


def http_checks(label, port):
    stage, source, runtime = stage_paths()
    credentials = json.loads((runtime / 'instance/fictional-credentials.json').read_text(encoding='utf-8'))
    base = f'http://127.0.0.1:{port}'
    def client():
        return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    def request(opener, method, route, body=None, csrf=True):
        headers = {}
        if method != 'GET' and csrf:
            _, token = request(opener, 'GET', '/api/auth/csrf')
            headers['X-CSRFToken'] = token['data']['csrf_token']
        if body is not None:
            headers['Content-Type'] = 'application/json'
        req = urllib.request.Request(base + route, data=json.dumps(body).encode() if body is not None else None,
                                     headers=headers, method=method)
        try:
            response = opener.open(req, timeout=10)
        except urllib.error.HTTPError as error:
            response = error
        raw = response.read()
        return response.status, json.loads(raw) if 'application/json' in response.headers.get('Content-Type', '') else raw
    results = []
    for account in credentials['accounts']:
        opener = client()
        code, body = request(opener, 'POST', '/api/auth/login', {'identifier': account['login_name'], 'password': credentials['password']})
        assert code == 200 and body['data']['account']['role'] == account['role']
        code, body = request(opener, 'GET', '/api/servers/1')
        expected = 403 if account['login_name'] == 'Demo_Pending' else 200
        assert code == expected
        if expected == 200:
            assert len(body['data']['plans']) == 2
        else:
            assert 'data' not in body
        detail = {'account': account['login_name'], 'role': account['role'], 'shared_status': code,
                  'plans': len(body['data']['plans']) if code == 200 else 0}
        manage_code, _ = request(opener, 'GET', '/api/management/administrators')
        assert manage_code == (200 if account['role'] == 'head' else 403)
        detail['head_only_status'] = manage_code
        results.append(detail)
    opener = client()
    code, _ = request(opener, 'POST', '/api/auth/login', {'identifier': 'Demo_Head', 'password': credentials['password']}, csrf=False)
    assert code == 422
    code, status = request(client(), 'GET', '/api/system/status')
    assert code == 200 and status['data']['mode'] == 'demo' and not status['data']['mail_configured']
    code, html = request(client(), 'GET', '/login')
    assert code == 200
    # credentials output is consumed locally; only the result is persisted.
    command = [str(source / '.venv/Scripts/python.exe'), '-B', 'scripts/course_demo.py', 'credentials', '--directory', os.path.relpath(runtime, source)]
    result = subprocess.run(command, cwd=source, env=environment(), capture_output=True, text=True, encoding='utf-8')
    assert result.returncode == 0 and credentials['password'] in result.stdout
    save(label + '.json', {'checks': results, 'missing_csrf_status': 422,
         'normal_demo_mail_unconfigured': True, 'login_html_sha256': hashlib.sha256(html).hexdigest(),
         'database_sha256': sha(runtime / 'instance/app.sqlite3'),
         'credentials_command': command, 'credentials_returncode': result.returncode, 'secret_output_persisted': False,
         'browser_evidence': 'same-version developer Edge evidence reused; these are independent real HTTP checks'})
    print(label, 'four accounts, permissions and unconfigured mail passed', flush=True)


def isolation():
    stage, source, runtime = stage_paths()
    python = source / '.venv/Scripts/python.exe'
    script = source / 'scripts/course_demo.py'
    fake_instance = source / 'instance'
    fake_instance.mkdir()
    (fake_instance / 'config.toml').write_text('FAKE_PERSONAL_CONFIG_SENTINEL', encoding='utf-8')
    (fake_instance / 'app.sqlite3').write_bytes(b'FAKE_PERSONAL_DATABASE_SENTINEL')
    (source / '.env').write_text('FAKE_PERSONAL_ENV_SENTINEL', encoding='utf-8')
    poisoned = environment() | {'DATABASE_PATH': str(stage / 'must-not-create.sqlite3'),
        'SECRET_KEY': 'FAKE_PERSONAL_KEY', 'OTP_HMAC_KEY': 'FAKE_PERSONAL_OTP', 'APP_MODE': 'development',
        'SMTP_HOST': 'must-not-connect.invalid', 'SMTP_USERNAME': 'fictional@example.org',
        'SMTP_FROM': 'fictional@example.org', 'SMTP_PORT': '465', 'SMTP_TLS_MODE': 'ssl',
        'SMTP_APP_PASSWORD': 'FAKE_SMTP_SENTINEL', 'PYTHONPATH': str(stage / 'wrong-pythonpath')}
    worker = """import sys,runpy,os
from pathlib import Path
script,root,target=sys.argv[1:];root=Path(root)
forbidden={root/'instance/config.toml',root/'instance/app.sqlite3',root/'.env'}
def audit(event,args):
 if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)) and Path(os.fsdecode(args[0])).resolve() in forbidden:raise AssertionError('source fake personal file read attempted')
 if event=='socket.connect':raise AssertionError('network connection attempted')
sys.addaudithook(audit)
sys.argv=[script,'prepare','--directory',target];runpy.run_path(script,run_name='__main__')
"""
    result = run('probe-isolation-sentinels', [python, '-B', '-c', worker, script, source, stage / 'sentinel-demo'], source, poisoned)
    assert result.returncode == 0 and not (stage / 'must-not-create.sqlite3').exists()
    invariant_worker = """import importlib.util,sys,json,hashlib
from pathlib import Path
s=importlib.util.spec_from_file_location('d',sys.argv[1]);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
p=Path(sys.argv[2]);m.validated(p);m.protect(p)
credentials=json.loads((p/'instance/fictional-credentials.json').read_text(encoding='utf-8'))
before=hashlib.sha256((p/'instance/app.sqlite3').read_bytes()).hexdigest()
app=m.application(p,'bootstrap')
r=app.test_cli_runner().invoke(args=['bootstrap-head','--login','Demo_Head','--application-version','1','--platform-account','FictionalDemo0','--research-group','fictional','--verification-source','fictional','--confirm'])
assert r.exit_code!=0 and 'HEAD_EXISTS' in r.output
app=m.application(p,'demo');head=m.Session(app);head.login('Demo_Head',credentials['password'])
snap=head.request('GET','management/administrators/1');target=snap['target']
payload={'expected_head_version':snap['head']['version'],'expected_revocation_seq':target['revocation_seq'],'expected_demotion_seq':target['demotion_seq'],'expected_membership_status':'active','expected_management_role':'admin'}
head.post('management/administrators/1/demote',payload,409)
head.post('management/members/1/revoke',{},403)
assert hashlib.sha256((p/'instance/app.sqlite3').read_bytes()).hexdigest()==before
print('repeat bootstrap HEAD_EXISTS; self-demote 409; head-revoke 403; full database bytes unchanged')
"""
    assert run('probe-head-protections', [python, '-B', '-c', invariant_worker, script, runtime], source).returncode == 0


if __name__ == '__main__':
    if sys.argv[1] == 'preflight':
        preflight()
    elif sys.argv[1] == 'setup':
        setup()
    elif sys.argv[1] == 'boundaries':
        boundaries()
    elif sys.argv[1] == 'http':
        http_checks(sys.argv[2], int(sys.argv[3]))
    elif sys.argv[1] == 'isolation':
        isolation()

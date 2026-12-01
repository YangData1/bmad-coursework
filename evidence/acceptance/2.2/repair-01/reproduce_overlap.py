"""Reproduce only in new fictional copy; personal data and SMTP are excluded."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import shutil
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'scripts'))
from verify_usage_registration_runtime import prepare, state
from verify_bootstrap_runtime import clean_env
from verify_runtime import free_port, run, server, wait_url

OUT = Path(__file__).parent / 'r22-01-browser-before'
OUT.mkdir(exist_ok=False)
with TemporaryDirectory(prefix='review-isolated-story22-overlap-', dir=ROOT / '.analysis') as temporary:
    workspace = Path(temporary) / 'review-isolated-app'
    prepare(workspace, OUT)
    env = clean_env()
    env['USAGE_TEST_PASSWORD'] = json.loads((workspace / 'private-login.json').read_text(encoding='utf-8'))['password']
    port = free_port()
    command = [sys.executable, str(ROOT / 'scripts/verify_usage_registration_runtime.py'), '--serve',
               '--workspace', str(workspace), '--mode', 'demo', '--port', str(port)]
    before = state(workspace)
    with server(command, workspace, env, OUT / 'normal.log'):
        base = f'http://127.0.0.1:{port}'
        wait_url(base + '/api/system/status')
        run([shutil.which('node'), str(Path(__file__).with_name('reproduce-overlap.mjs')),
             base, str(OUT / 'edge'), str(workspace)], ROOT, env, OUT, 'edge')
    assert state(workspace) == before
print('Review overlap reproduction complete, database unchanged, isolated server stopped, real mail 0.')

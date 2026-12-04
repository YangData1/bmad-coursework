"""New isolated API/CLI fixture and normal-mode server; never uses manual copy."""
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'scripts'))
from verify_administration_runtime import prepare
from verify_bootstrap_runtime import clean_env
from verify_runtime import free_port, run, server, wait_url

OUT = Path(__file__).resolve().parent / 'focus-probe'
OUT.mkdir(exist_ok=False)
for mode in ['demo', 'development']:
    local = OUT / mode
    local.mkdir()
    with TemporaryDirectory(prefix='review-isolated-focus-3-1-', dir=ROOT / '.analysis') as temporary:
        workspace = Path(temporary) / 'review-isolated-app'
        prepare(workspace, local)
        env = clean_env()
        port = free_port()
        command = [sys.executable, str(ROOT / 'scripts/verify_administration_runtime.py'),
                   '--serve', '--workspace', str(workspace), '--mode', mode, '--port', str(port)]
        probe = [shutil.which('node'), str(Path(__file__).with_name('focus_probe.mjs'))]
        with server(command, workspace, env, local / 'normal.log'):
            base = f'http://127.0.0.1:{port}'
            wait_url(base + '/api/system/status')
            if mode == 'development':
                vite_port = free_port()
                env['BACKEND_PORT'] = str(port)
                vite = f'http://127.0.0.1:{vite_port}'
                with server([shutil.which('npm.cmd'), '--prefix', 'frontend', 'run', 'dev', '--', '--port', str(vite_port)], ROOT, env, local / 'vite.log'):
                    wait_url(vite)
                    run(probe + [vite, str(workspace), str(local / 'edge')], ROOT, env, local, 'focus-edge')
            else:
                run(probe + [base, str(workspace), str(local / 'edge')], ROOT, env, local, 'focus-edge')

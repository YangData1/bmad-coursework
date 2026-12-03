from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent / 'focus-editable'
sys.path.insert(0, str(ROOT / 'scripts'))
from verify_server_correction_runtime import prepare, serve
from verify_bootstrap_runtime import clean_env
from verify_runtime import free_port, run, server, wait_url

OUT.mkdir(exist_ok=False)
with TemporaryDirectory(prefix='review-isolated-correction-focus-', dir=ROOT / '.analysis') as directory:
    workspace = Path(directory) / 'review-isolated-app'
    prepare(workspace, OUT)
    port = free_port()
    base = f'http://127.0.0.1:{port}'
    command = [sys.executable, str(ROOT / 'scripts/verify_server_correction_runtime.py'), '--serve',
               '--workspace', str(workspace), '--mode', 'demo', '--port', str(port)]
    with server(command, workspace, clean_env(), OUT / 'server.log'):
        wait_url(base + '/api/system/status')
        run([shutil.which('node'), str(Path(__file__).parent / 'focus-editable.mjs'), base,
             str(OUT / 'edge'), str(workspace)], ROOT, clean_env(), OUT, 'edge')
print('Editable T focus theft independently reproduced; T values and database target remain correct.')

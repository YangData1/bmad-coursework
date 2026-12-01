"""仅自检人工辅助工具；不操作A正在检查的数据库。"""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'scripts'))
from verify_usage_registration_runtime import prepare
from verify_bootstrap_runtime import clean_env
from verify_runtime import free_port, run, server, wait_url

stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
output = Path(__file__).parent / ('helper-machine-check-' + stamp)
output.mkdir(exist_ok=False)
with TemporaryDirectory(prefix='review-isolated-manual-gate-check-', dir=ROOT / '.analysis') as temporary:
    workspace = Path(temporary) / 'review-isolated-app'
    prepare(workspace, output)
    env = clean_env()
    # 只读本次新建虚构检查口令；不访问人工会话口令或个人凭据。
    env['USAGE_TEST_PASSWORD'] = json.loads((workspace / 'private-login.json').read_text(encoding='utf-8'))['password']
    port = free_port()
    with server([sys.executable, str(ROOT / 'scripts/verify_usage_registration_runtime.py'), '--serve', '--workspace', str(workspace), '--port', str(port)], workspace, env, output / 'server.log'):
        base = f'http://127.0.0.1:{port}'
        wait_url(base + '/api/system/status')
        run([shutil.which('node'), str(Path(__file__).with_suffix('.mjs')), base, str(workspace), str(output), sys.executable], ROOT, env, output, 'helper')
print(str(output))

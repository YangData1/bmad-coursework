"""独立评审反例：重置失效的旧浏览器仍应能使用公共找回入口。仅新虚构副本。"""
import json
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'scripts'))
from verify_password_reset_runtime import prepare, serve, checked_workspace, sanitize_environment
from verify_runtime import free_port, run, server, wait_url
from verify_bootstrap_runtime import clean_env


def main():
    sanitize_environment()
    output = Path(sys.argv[2]).resolve()
    output.mkdir(parents=True, exist_ok=False)
    with TemporaryDirectory(prefix='review-isolated-public-recovery-', dir=ROOT / '.analysis') as folder:
        workspace = Path(folder) / 'review-isolated-app'
        prepare(workspace, output)
        env = clean_env()
        env['REVIEW_TEST_PASSWORD'] = json.loads((workspace / 'private-login.json').read_text('utf-8'))['password']
        env['PASSWORD_RESET_TEST_NEW_PASSWORD'] = json.loads((workspace / 'private-reset-password.json').read_text('utf-8'))['new_password']
        port = free_port()
        command = [sys.executable, str(Path(__file__).resolve()), '--serve', str(workspace), str(port)]
        with server(command, workspace, env, output / 'server.log'):
            wait_url(f'http://127.0.0.1:{port}/api/system/status')
            run([shutil.which('node'), str(Path(__file__).with_name('probe-public-recovery.mjs')),
                 f'http://127.0.0.1:{port}', str(output), str(workspace)], ROOT, env, output, 'edge')


if __name__ == '__main__':
    if sys.argv[1] == '--serve':
        serve(checked_workspace(Path(sys.argv[2])), 'demo', int(sys.argv[3]))
    else:
        main()

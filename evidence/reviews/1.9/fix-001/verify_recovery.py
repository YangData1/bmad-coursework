"""S19-R1-001开发复测：两模式/旧Cookie关闭/公共P03各步骤切回，仅新虚构库。"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'scripts'))
from verify_password_reset_runtime import prepare, serve, checked_workspace, state, sanitize_environment
from verify_runtime import free_port, run, server, wait_url
from verify_bootstrap_runtime import clean_env


def verify(output):
    sanitize_environment()
    output.mkdir(parents=True, exist_ok=False)
    results = []
    for mode in ['demo', 'development']:
        local = output / mode; local.mkdir()
        with TemporaryDirectory(prefix='review-isolated-reset-fix-', dir=ROOT / '.analysis') as folder:
            workspace = Path(folder) / 'review-isolated-app'
            prepare(workspace, local)
            before = state(workspace)
            env = clean_env()
            env['REVIEW_TEST_PASSWORD'] = json.loads((workspace / 'private-login.json').read_text('utf-8'))['password']
            env['PASSWORD_RESET_TEST_NEW_PASSWORD'] = json.loads((workspace / 'private-reset-password.json').read_text('utf-8'))['new_password']
            port = free_port()
            command = [sys.executable, str(Path(__file__).resolve()), '--serve', str(workspace), mode, str(port)]
            with server(command, workspace, env, local / 'server.log'):
                base = f'http://127.0.0.1:{port}'; wait_url(base + '/api/system/status')
                args = [shutil.which('node'), str(Path(__file__).with_name('verify-recovery.mjs'))]
                if mode == 'development':
                    vite = free_port(); env['BACKEND_PORT'] = str(port)
                    with server([shutil.which('npm.cmd'), '--prefix', 'frontend', 'run', 'dev', '--', '--port', str(vite)], ROOT, env, local / 'vite.log'):
                        browser = f'http://127.0.0.1:{vite}'; wait_url(browser)
                        run(args + [browser, str(local / 'edge'), str(workspace)], ROOT, env, local, 'edge')
                else:
                    run(args + [base, str(local / 'edge'), str(workspace)], ROOT, env, local, 'edge')
            after = state(workspace)
            assert before['head'] == after['head'] and before['profiles'] == after['profiles'] and before['applications'] == after['applications']
            assert [a['auth_version'] for a in after['accounts']] == [1,3,1,1,1]
            assert len(after['grants']) == 2 and all(g['consumed_at'] is not None for g in after['grants'])
            results.append(dict(mode=mode, before=before, after=after, normal_flow_completed_after_real_60s_gate=True))
    (output / 'results.json').write_text(json.dumps(dict(observed_at=datetime.now(timezone.utc).isoformat(),
        finding='S19-R1-001', modes=results, baseline_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        source_hashes={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ['frontend/src/auth.js','frontend/tests/auth.test.js']},
        personal_config_or_database_read=False, real_mail_attempts=0, independent_recheck=False, human_acceptance=None),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('S19-R1-001两模式：原旧Cookie关闭后P03重开/切回、验证码在途/新密码步骤及再次正常重置通过；真实60秒规则保持。')


if __name__ == '__main__':
    if sys.argv[1] == '--serve':
        serve(checked_workspace(Path(sys.argv[2])), sys.argv[3], int(sys.argv[4]))
    else:
        p = argparse.ArgumentParser(description=__doc__); p.add_argument('--output', required=True)
        verify(Path(p.parse_args().output).resolve())

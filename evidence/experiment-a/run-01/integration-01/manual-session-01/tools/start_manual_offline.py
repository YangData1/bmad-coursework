"""语法核查后隐藏启动本次页面故障辅助器；不读取密码/验证码/配置。"""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import json
import os
import shutil
import subprocess
import sys
import time

root = Path(__file__).resolve().parents[1]
run_id = sys.argv[1]
if len(run_id) != 11 or not run_id.startswith('identity-') or not run_id[-2:].isdigit():
    raise RuntimeError('只允许identity-两位数字编号')
state_file = root / f'evidence/manual-session-01/offline-{run_id}.json'
launch_file = root / f'evidence/manual-session-01/offline-{run_id}-launch.json'
if state_file.exists() or launch_file.exists():
    raise RuntimeError('同编号运行已存在，不重复启动')
node = shutil.which('node')
if not node:
    raise RuntimeError('缺少现有Node，不自动安装')
env = os.environ.copy()
for key in list(env):
    if key.startswith('SMTP_') or key in {'APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY', 'DB_BUSY_TIMEOUT_MS', 'COOKIE_SECURE', 'PYTHONPATH', 'PYTHONHOME', 'NODE_OPTIONS', 'NODE_PATH', 'HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY'}:
        env.pop(key, None)
env.update(NODE_USE_ENV_PROXY='0')
syntax_log = root / f'runtime/offline-{run_id}-syntax.log'
with syntax_log.open('xb') as stream:
    checked = subprocess.run([node, '--check', 'tools/manual_offline.mjs'], cwd=root, env=env, stdout=stream, stderr=subprocess.STDOUT, timeout=15)
if checked.returncode:
    raise RuntimeError('辅助器语法核查未通过，故障未启动，保留日志')
command = [node, 'tools/manual_offline.mjs', run_id]
with (root / f'runtime/offline-{run_id}-stdout.log').open('xb') as stdout, (root / f'runtime/offline-{run_id}-stderr.log').open('xb') as stderr:
    process = subprocess.Popen(command, cwd=root, env=env, stdout=stdout, stderr=stderr, creationflags=subprocess.CREATE_NO_WINDOW)
record = {'started_at': datetime.now(timezone(timedelta(hours=8))).isoformat(), 'pid': process.pid, 'command': command, 'cwd': str(root), 'hidden': True, 'syntax_check_exit': checked.returncode, 'state_file': str(state_file), 'restore_control': str(root / f'runtime/offline-{run_id}-restore.json'), 'human_result': None}
launch_file.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
for attempt in range(24):
    if state_file.exists():
        state = json.loads(state_file.read_text(encoding='utf-8'))
        if state['status'] != 'preparing':
            print(json.dumps({'launcher': record, 'state': state}, ensure_ascii=False, indent=2))
            if state['status'] != 'active':
                sys.exit(1)
            break
    if process.poll() is not None:
        raise RuntimeError('辅助器提前退出，请核对本次状态与日志；不猜故障已生效')
    time.sleep(0.25)
else:
    (root / f'runtime/offline-{run_id}-restore.json').write_text(json.dumps({'reason': 'startup_status_timeout'}), encoding='utf-8')
    raise RuntimeError('启动状态未就绪，已发恢复控制，保留记录')

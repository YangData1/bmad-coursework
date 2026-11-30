"""打开本次虚构环境的独立成员浏览器；不替用户登录。"""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import json
import os
import socket
import subprocess
import time
import urllib.request

root = Path(__file__).resolve().parents[1]
runtime = root / 'runtime'
profile = runtime / 'browser-member'
if profile.exists():
    raise RuntimeError('成员专用目录已存在，停止；不覆盖或删除。')
with socket.socket() as probe:
    if probe.connect_ex(('127.0.0.1', 9242)) == 0:
        raise RuntimeError('9242已有监听，不操作未知进程。')
env = os.environ.copy()
for key in list(env):
    if key.startswith('SMTP_') or key in {'APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY', 'DB_BUSY_TIMEOUT_MS', 'COOKIE_SECURE', 'PYTHONPATH', 'PYTHONHOME'}:
        env.pop(key, None)
command = [r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe', f'--user-data-dir={profile}', '--no-first-run', '--disable-sync', '--disable-background-networking', '--disable-component-update', '--no-default-browser-check', '--remote-debugging-port=9242', '--remote-debugging-address=127.0.0.1', '--new-window', '--window-size=1280,720', '--window-position=80,40', 'http://127.0.0.1:8041/login']
process = subprocess.Popen(command, cwd=root, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
record = {'started_at': datetime.now(timezone(timedelta(hours=8))).isoformat(), 'launch_pid': process.pid, 'command': command, 'profile': str(profile), 'headed': True, 'human_login_performed_by_assistant': False, 'human_check': None, 'manager_profile_reused': False, 'isolation_limit': '独立user-data-dir隔开浏览器登录存储，不构成OS级强隔离。'}
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
for attempt in range(20):
    try:
        with opener.open('http://127.0.0.1:9242/json/list', timeout=2) as response:
            targets = json.load(response)
        record['pages'] = [{'url': t.get('url'), 'title': t.get('title')} for t in targets if t.get('type') == 'page']
        break
    except OSError:
        time.sleep(0.3)
else:
    record['debug_endpoint_observation'] = '未就绪；不能据此断定窗口未打开。'
(root / 'evidence/manual-session-01/member-window-launch.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(record, ensure_ascii=False, indent=2))

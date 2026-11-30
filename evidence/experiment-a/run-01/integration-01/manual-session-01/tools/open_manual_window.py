"""仅为本轮虚构人工检查打开额外专用可见Edge；不自动登录。"""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request

root = Path(__file__).resolve().parents[1]
options = {
    'member-second': {'directory': 'browser-member-second', 'port': 9243, 'route': '/login', 'position': '110,60'},
    'password-reset': {'directory': 'browser-password-reset', 'port': 9244, 'route': '/password-reset', 'position': '160,80'},
}
kind = sys.argv[1]
if kind not in options:
    raise RuntimeError('仅允许本轮明确的备用成员或找回窗口')
option = options[kind]
profile = root / 'runtime' / option['directory']
out = root / f'evidence/manual-session-01/extra-window-{kind}-launch.json'
if profile.exists() or out.exists():
    raise RuntimeError('本次专用目录/启动记录已存在，不覆盖或删除旧运行')
with socket.socket() as probe:
    if probe.connect_ex(('127.0.0.1', option['port'])) == 0:
        raise RuntimeError('预定调试端口已有监听，不操作未知进程')
env = os.environ.copy()
for key in list(env):
    if key.startswith('SMTP_') or key in {'APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY', 'DB_BUSY_TIMEOUT_MS', 'COOKIE_SECURE', 'PYTHONPATH', 'PYTHONHOME'}:
        env.pop(key, None)
url = 'http://127.0.0.1:8041' + option['route']
command = [r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe', f'--user-data-dir={profile}', '--no-first-run', '--disable-sync', '--disable-background-networking', '--disable-component-update', '--no-default-browser-check', f"--remote-debugging-port={option['port']}", '--remote-debugging-address=127.0.0.1', '--new-window', '--window-size=1280,720', f"--window-position={option['position']}", url]
process = subprocess.Popen(command, cwd=root, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
record = {'kind': kind, 'started_at': datetime.now(timezone(timedelta(hours=8))).isoformat(), 'launch_pid': process.pid, 'command': command, 'profile': str(profile), 'debug_port': option['port'], 'headed': True, 'assistant_logged_in': False, 'existing_profiles_reused': False, 'human_result': None, 'viewport_not_claimed_as_exact_css_size': True, 'isolation_limit': '独立浏览器存储目录，不构成OS/平台上下文强隔离。'}
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
for attempt in range(20):
    try:
        with opener.open(f"http://127.0.0.1:{option['port']}/json/list", timeout=2) as response:
            targets = json.load(response)
        record['pages'] = [{'url': t.get('url'), 'title': t.get('title')} for t in targets if t.get('type') == 'page']
        with opener.open(f"http://127.0.0.1:{option['port']}/json/version", timeout=2) as response:
            record['browser_version_from_debug_endpoint'] = json.load(response).get('Browser')
        break
    except OSError:
        time.sleep(0.25)
else:
    record['debug_endpoint_status'] = '未确认，不能据此猜窗口已打开或有用户登录'
out.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(record, ensure_ascii=False, indent=2))

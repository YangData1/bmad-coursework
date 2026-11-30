"""启动本次全新虚构人工检查环境；不执行用户验收操作。"""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import hashlib
import json
import os
import socket
import subprocess
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / 'runtime'
OUT = ROOT / 'evidence/manual-session-01'

def now():
    return datetime.now(timezone(timedelta(hours=8))).isoformat()

record = {'started_at': now(), 'human_results': None, 'human_acceptance': None}
checks = {}
for name in ['PRODUCT-MANIFEST.json', 'STANDARD-MANIFEST.json']:
    entries = json.loads((ROOT / name).read_text(encoding='utf-8-sig'))
    mismatches = []
    for item in entries:
        path = (ROOT / item['path']).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file():
            mismatches.append(item['path'])
            continue
        content = path.read_bytes()
        if hashlib.sha256(content).hexdigest() != item['sha256'] or ('bytes' in item and len(content) != item['bytes']):
            mismatches.append(item['path'])
    checks[name] = {'count': len(entries), 'mismatches': mismatches}
    if mismatches:
        raise RuntimeError('指纹不符，停止启动。')
record['fingerprint_checks'] = checks

for port in [8041, 5041, 5141, 9241]:
    with socket.socket() as probe:
        probe.settimeout(0.3)
        if probe.connect_ex(('127.0.0.1', port)) == 0:
            raise RuntimeError(f'{port}已有监听；不终止未知进程。')
record['ports_free_before_start'] = [8041, 5041, 5141, 9241]

initial = json.loads((RUNTIME / 'initial-state.json').read_text(encoding='utf-8'))
assert len(initial['accounts']) == 8 and len(initial['head']) == 1 and initial['servers'] == []
assert initial['head'][0]['account_id'] == 1
target = next(p for p in initial['profiles'] if p['account_id'] == 2)
assert target['platform_account'] == 'FictionalPlatform1' and target['version'] == 1
record['initial_state'] = {'fictional_accounts': 8, 'unique_head': True, 'servers': 0, 'target_profile_version': 1}

env = os.environ.copy()
for key in list(env):
    if key.startswith('SMTP_') or key in {'APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY', 'DB_BUSY_TIMEOUT_MS', 'COOKIE_SECURE', 'PYTHONPATH', 'PYTHONHOME'}:
        env.pop(key, None)
env.update(PYTHONUTF8='1', PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1')
command = [str(ROOT / '.venv/Scripts/python.exe'), 'tools/lab_runtime.py', 'serve', '--mode', 'demo', '--port', '8041']
with (RUNTIME / 'server-stdout.log').open('ab') as stdout, (RUNTIME / 'server-stderr.log').open('ab') as stderr:
    server = subprocess.Popen(command, cwd=ROOT, env=env, stdout=stdout, stderr=stderr, creationflags=subprocess.CREATE_NO_WINDOW)
record['server'] = {'pid': server.pid, 'command': command, 'cwd': str(ROOT), 'started_at': now()}
(RUNTIME / 'server-process.json').write_text(json.dumps(record['server'], ensure_ascii=False, indent=2), encoding='utf-8')
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
for attempt in range(30):
    if server.poll() is not None:
        raise RuntimeError('专用服务提前退出，请保留日志。')
    try:
        with opener.open('http://127.0.0.1:8041/login', timeout=2) as response:
            html = response.read().decode('utf-8')
            assert response.status == 200 and '<div id="app">' in html
            record['liveness'] = {'http_status': response.status, 'vue_shell_present': True, 'checked_at': now(), 'human_check': False}
        break
    except OSError:
        time.sleep(0.3)
else:
    raise RuntimeError('本地存活检查未通过，保留服务及日志供核查。')

edge = Path(r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe')
profile = RUNTIME / 'browser-manager'
if profile.exists():
    raise RuntimeError('本次浏览器目录已存在，禁止当作全新配置重新创建。')
browser_command = [str(edge), f'--user-data-dir={profile}', '--no-first-run', '--disable-sync', '--disable-background-networking', '--disable-component-update', '--no-default-browser-check', '--remote-debugging-port=9241', '--remote-debugging-address=127.0.0.1', '--new-window', '--window-size=1280,720', '--window-position=0,0', 'http://127.0.0.1:8041/login']
browser = subprocess.Popen(browser_command, cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
record['browser'] = {'launch_pid': browser.pid, 'command': browser_command, 'profile': str(profile), 'headed': True, 'started_at': now(), 'version_from_executable': '158.0.4370.45'}
record['ended_at'] = now()
record['limitations'] = ['Full access不是操作系统级隔离。', '依赖安装和HTTP存活检查不是人工通过。', '没有替用户登录或操作业务功能。']
(OUT / 'environment-preparation.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(record, ensure_ascii=False, indent=2))

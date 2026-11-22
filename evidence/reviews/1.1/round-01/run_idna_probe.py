"""虚构IDNA输入的浏览器/API对照；复用已检查的MockSMTP专用worker。"""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'backend'))
from verify_runtime import free_port, server, wait_url
from app.data.database import opened
from app.services.registration_inputs import email_address

destination = HERE / 'idna-probe'
destination.mkdir(exist_ok=False)
env = {k: v for k, v in os.environ.items() if not k.startswith('SMTP_') and k not in {'APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY'}}
env['PYTHONIOENCODING'] = 'utf-8'
with TemporaryDirectory(prefix='review-1-1-idna-db-') as directory:
    database = Path(directory) / 'probe.sqlite3'
    clock = Path(directory) / 'clock.txt'
    clock.write_text('1800000000000', encoding='utf-8')
    port = free_port()
    command = [sys.executable, str(ROOT / 'scripts/verify_registration_runtime.py'), '--worker', '--database', str(database), '--clock', str(clock), '--port', str(port)]
    with server(command, ROOT, env, destination / 'server.log'):
        wait_url(f'http://127.0.0.1:{port}/api/system/status')
        result = subprocess.run([shutil.which('node'), str(HERE / 'probe-idna.mjs'), f'http://127.0.0.1:{port}', str(destination)], cwd=ROOT, env=env, capture_output=True, encoding='utf-8', timeout=60)
        (destination / 'browser.log').write_text(result.stdout + result.stderr, encoding='utf-8')
        assert result.returncode == 0, '浏览器探针失败，检查browser.log'
    with opened(database) as db:
        flows = [dict(row) for row in db.execute('SELECT target_email,target_email_key,current_generation FROM email_flows ORDER BY id')]
        assert db.execute('SELECT count(*) FROM accounts').fetchone()[0] == 0
        assert len(flows) == 2
    report = {
        'recorded_at': datetime.now(timezone(timedelta(hours=8))).isoformat(),
        'observed_defect': True,
        'backend_parser': [{'input': address, 'key': email_address(address)[1]} for address in ['Test@例子。中国', 'Test@例子．中国', 'Test@例子｡中国', 'Test@例子.中国']],
        'third_connection': {'account_count': 0, 'flows': flows},
        'expected': '合法IDNA域分隔符与普通点号应可进入发码/验证步骤',
        'actual': '三种IDNA分隔符均被页面拒绝且无start请求；直接API接受；ASCII点号对照进入第二步',
        'scope': '真实Edge页面及CSRF/API；临时文件库；强制MockSMTP；无真实发信',
    }
    (destination / 'result.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))

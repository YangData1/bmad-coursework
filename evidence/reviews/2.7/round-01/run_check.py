"""独立评审验证包装：新日志、干净应用环境，不操作Git索引或个人配置。"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from datetime import datetime, timezone, timedelta

sys.stdout.reconfigure(encoding='utf-8')
ROOT = Path(__file__).resolve().parents[4]
OUTPUT = Path(__file__).resolve().parent
label, *command = sys.argv[1:]
log, record = OUTPUT / (label + '.log'), OUTPUT / (label + '-command.json')
if log.exists() or record.exists():
    raise RuntimeError('拒绝覆盖已有评审日志')
env = {k: v for k, v in os.environ.items() if not k.startswith('SMTP_') and k not in {
    'APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY', 'PYTHONPATH', 'DB_BUSY_TIMEOUT_MS', 'COOKIE_SECURE'}}
env['PYTHONIOENCODING'] = 'utf-8'
config = OUTPUT / 'empty-npm-config'
config.mkdir(exist_ok=True)
for name in ['user.npmrc', 'global.npmrc']:
    (config / name).touch(exist_ok=True)
env.update(NPM_CONFIG_USERCONFIG=str(config / 'user.npmrc'), NPM_CONFIG_GLOBALCONFIG=str(config / 'global.npmrc'),
           NPM_CONFIG_CACHE=str(ROOT / '.analysis/review-2-7-npm-cache'))
if command[0] == 'python':
    command[0] = sys.executable
elif command[0] == 'npm':
    command[0] = shutil.which('npm.cmd')
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
manifest = json.loads((ROOT / 'evidence/acceptance/2.7/delivery/manifest.json').read_text(encoding='utf-8'))
before = {e['path']: sha(ROOT / e['path']) for e in manifest['source_files']}
started = datetime.now(timezone(timedelta(hours=8))).isoformat()
with log.open('w', encoding='utf-8') as stream:
    result = subprocess.run(command, cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT,
                            creationflags=subprocess.CREATE_NO_WINDOW)
record.write_text(json.dumps(dict(started_at=started, ended_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
    command=command, cwd=str(ROOT), returncode=result.returncode, source_fingerprints=before,
    baseline=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()), ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(dict(label=label, returncode=result.returncode, log=str(log)), ensure_ascii=False))
print(log.read_text(encoding='utf-8')[-4000:])
raise SystemExit(result.returncode)

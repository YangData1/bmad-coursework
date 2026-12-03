"""Sequential independent-review verification, fresh logs and empty npm config."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent

def main():
    label, *command = sys.argv[1:]
    if command[:1] == ['--']:
        command = command[1:]
    log, record = OUT / (label + '.log'), OUT / (label + '-command.json')
    assert not log.exists() and not record.exists(), 'Use a new label; preserve failures.'
    env = {k: v for k, v in os.environ.items() if not k.startswith(('SMTP_', 'NPM_CONFIG_', 'npm_config_'))
           and k not in {'APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY', 'PYTHONPATH', 'DB_BUSY_TIMEOUT_MS', 'COOKIE_SECURE'}}
    config = OUT / 'empty-npm-config'
    config.mkdir(exist_ok=True)
    for name in ['user.npmrc', 'global.npmrc']:
        (config / name).write_text('', encoding='utf-8')
    env.update(PYTHONUTF8='1', PYTHONIOENCODING='utf-8', NPM_CONFIG_USERCONFIG=str(config / 'user.npmrc'),
               NPM_CONFIG_GLOBALCONFIG=str(config / 'global.npmrc'), NPM_CONFIG_CACHE=str(config / 'cache'))
    if command[0] == 'python':
        command[0] = sys.executable
    elif command[0] == 'npm':
        command[0] = shutil.which('npm.cmd')
    manifest = json.loads((ROOT / 'evidence/acceptance/2.6/repair-01/delivery/manifest.json').read_text(encoding='utf-8'))
    fingerprints = {e['path']: hashlib.sha256((ROOT / e['path']).read_bytes()).hexdigest() for e in manifest['source_files']}
    start = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat()
    with log.open('w', encoding='utf-8') as stream:
        result = subprocess.run(command, cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT,
                                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
    data = dict(started_at=start, ended_at=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),
                cwd=str(ROOT), command=command, returncode=result.returncode, source_fingerprints=fingerprints)
    record.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in data.items() if k != 'source_fingerprints'}, ensure_ascii=False))
    print(log.read_text(encoding='utf-8')[-4200:])
    raise SystemExit(result.returncode)

if __name__ == '__main__':
    main()

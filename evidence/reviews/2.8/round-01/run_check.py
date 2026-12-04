"""Record independent commands with isolated app and empty npm configuration."""
from datetime import datetime, timezone, timedelta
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
    sys.stdout.reconfigure(encoding='utf-8')
    label, *command = sys.argv[1:]
    log = OUT/(label+'.log'); record = OUT/(label+'-command.json')
    assert not log.exists() and not record.exists()
    env = dict(os.environ)
    for key in list(env):
        if key.startswith('SMTP_') or key in {'APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY','PYTHONPATH','DB_BUSY_TIMEOUT_MS','COOKIE_SECURE'}: env.pop(key)
    config = OUT/'empty-npm-config'; config.mkdir(exist_ok=True)
    for name in ['user.npmrc','global.npmrc']: (config/name).touch(exist_ok=True)
    env.update(PYTHONIOENCODING='utf-8', NPM_CONFIG_USERCONFIG=str(config/'user.npmrc'), NPM_CONFIG_GLOBALCONFIG=str(config/'global.npmrc'), NPM_CONFIG_CACHE=str(ROOT/'.analysis/independent-2-8-npm-cache'))
    if command[0] == 'python': command[0] = sys.executable
    if command[0] == 'npm': command[0] = shutil.which('npm.cmd')
    now = lambda: datetime.now(timezone(timedelta(hours=8))).isoformat()
    def fingerprints():
        m = json.loads((ROOT/'evidence/acceptance/2.8/delivery/manifest.json').read_text(encoding='utf-8'))
        return {e['path']:hashlib.sha256((ROOT/e['path']).read_bytes()).hexdigest() for e in m['source_files']+m['build_files']}
    start = now(); before = fingerprints()
    with log.open('w',encoding='utf-8') as stream:
        result = subprocess.run(command, cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
    record.write_text(json.dumps(dict(command=command,cwd=str(ROOT),started_at=start,ended_at=now(),returncode=result.returncode,before=before,after=fingerprints(),personal_environment_cleared=True,empty_npm_config=True),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(label=label,returncode=result.returncode,log=str(log))))
    print(log.read_text(encoding='utf-8')[-3500:])
    raise SystemExit(result.returncode)
if __name__ == '__main__': main()

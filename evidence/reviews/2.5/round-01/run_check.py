"""Independent review runner: new logs only, sanitized environment, no Git mutation."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from datetime import datetime, timezone, timedelta

ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent
def main():
    label,*command=sys.argv[1:]
    log=OUT/(label+'.log'); record=OUT/(label+'-command.json')
    assert not log.exists() and not record.exists(), 'Preserve prior runs'
    assert not any('test_git_checkout' in s and not s.startswith('--ignore=') for s in command)
    if command[0]=='python':command[0]=sys.executable
    if command[0]=='npm':command[0]=shutil.which('npm.cmd')
    env={k:v for k,v in os.environ.items() if not k.startswith(('SMTP_','NPM_CONFIG_')) and k not in {'APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY','PYTHONPATH','DB_BUSY_TIMEOUT_MS','COOKIE_SECURE'}}
    config=ROOT/'.analysis/independent-2-5-empty-npm';config.mkdir(parents=True,exist_ok=True)
    for name in ['user.npmrc','global.npmrc']:(config/name).touch()
    env.update(PYTHONIOENCODING='utf-8',NPM_CONFIG_USERCONFIG=str(config/'user.npmrc'),NPM_CONFIG_GLOBALCONFIG=str(config/'global.npmrc'),NPM_CONFIG_CACHE=str(config/'cache'))
    started=datetime.now(timezone(timedelta(hours=8))).isoformat()
    with log.open('w',encoding='utf-8') as stream:
        result=subprocess.run(command,cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT,timeout=1200,creationflags=subprocess.CREATE_NO_WINDOW)
    record.write_text(json.dumps(dict(started_at=started,ended_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),command=command,cwd=str(ROOT),returncode=result.returncode,excluded='backend/tests/test_git_checkout.py (six cases)',source_manifest_sha256=hashlib.sha256((ROOT/'evidence/acceptance/2.5/delivery/manifest.json').read_bytes()).hexdigest()),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    sys.stdout.reconfigure(encoding='utf-8')
    print(log.read_text(encoding='utf-8')[-2500:]);sys.exit(result.returncode)
if __name__=='__main__':main()

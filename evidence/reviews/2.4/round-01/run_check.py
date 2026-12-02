"""Independent checks, UTF-8 logs, empty npm configuration, no personal app config."""
from pathlib import Path
import os
import sys
import subprocess
import json
import shutil
from datetime import datetime, timezone, timedelta
ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
label = sys.argv[1]
env = {k:v for k,v in os.environ.items() if not k.startswith(('SMTP_', 'NPM_CONFIG_', 'npm_config_')) and k not in {'APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY','PYTHONPATH'}}
env['PYTHONIOENCODING'] = 'utf-8'
config = OUT/'empty-npm-config'
config.mkdir(exist_ok=True)
for name in ['user.npmrc', 'global.npmrc']:
    (config/name).write_text('', encoding='utf-8')
env.update(NPM_CONFIG_USERCONFIG=str(config/'user.npmrc'), NPM_CONFIG_GLOBALCONFIG=str(config/'global.npmrc'), NPM_CONFIG_CACHE=str(config/'cache'))
commands = {
    'backend': [sys.executable,'-m','pytest','--ignore=backend/tests/test_git_checkout.py','-q','-s'],
    'frontend': [shutil.which('npm.cmd'),'--prefix','frontend','test'],
    'build': [shutil.which('npm.cmd'),'--prefix','frontend','run','build'],
    'runtime': [sys.executable,'scripts/verify_end_registration_runtime.py','--output',str(OUT/'runtime-01')],
}
start = datetime.now(timezone(timedelta(hours=8))).isoformat()
with (OUT/(label+'.log')).open('x',encoding='utf-8') as log:
    result = subprocess.run(commands[label],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
record = dict(label=label,command=commands[label],started_at=start,finished_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),exit_code=result.returncode)
(OUT/(label+'-command.json')).write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(record,ensure_ascii=False))
raise SystemExit(result.returncode)

"""2.5本人验收准备留证：新日志、UTF-8、空npm配置、仅虚构隔离环境。"""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import json
import os
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
label, *command = sys.argv[1:]
if not command: raise SystemExit('指定日志标签和完整命令')
env = {k:v for k,v in os.environ.items() if not k.startswith(('SMTP_', 'NPM_CONFIG_', 'npm_config_'))
       and k not in {'APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY','PYTHONPATH'}}
env['PYTHONIOENCODING'] = 'utf-8'
config = ROOT/'.analysis/update-manual-session-01-empty-npm'
config.mkdir(exist_ok=True, parents=True)
for name in ['user.npmrc','global.npmrc']: (config/name).write_text('',encoding='utf-8')
env.update(NPM_CONFIG_USERCONFIG=str(config/'user.npmrc'), NPM_CONFIG_GLOBALCONFIG=str(config/'global.npmrc'), NPM_CONFIG_CACHE=str(config/'cache'))
command[0] = sys.executable if command[0] == 'python' else shutil.which(command[0]) or command[0]
start = datetime.now(timezone(timedelta(hours=8))).isoformat()
with (OUT/(label+'.log')).open('x',encoding='utf-8') as log:
    result = subprocess.run(command,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
record = dict(command=command, started_at=start,finished_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),exit_code=result.returncode)
(OUT/(label+'-command.json')).write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(record,ensure_ascii=False))
raise SystemExit(result.returncode)

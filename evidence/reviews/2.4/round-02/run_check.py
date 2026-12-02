"""New independent UTF-8 logs and empty npm configuration. No product mutations."""
from pathlib import Path
from datetime import datetime,timezone,timedelta
import os,sys,json,subprocess,shutil
ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent
label,*cmd=sys.argv[1:]
env={k:v for k,v in os.environ.items() if not k.startswith(('SMTP_','NPM_CONFIG_','npm_config_')) and k not in {'APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY','PYTHONPATH'}}
env['PYTHONIOENCODING']='utf-8'
config=ROOT/'.analysis/end-independent-round-02-npm'
config.mkdir(parents=True,exist_ok=True)
for n in ['user.npmrc','global.npmrc']:(config/n).write_text('',encoding='utf-8')
env.update(NPM_CONFIG_USERCONFIG=str(config/'user.npmrc'),NPM_CONFIG_GLOBALCONFIG=str(config/'global.npmrc'),NPM_CONFIG_CACHE=str(config/'cache'))
cmd[0]=sys.executable if cmd[0]=='python' else shutil.which(cmd[0]) or cmd[0]
start=datetime.now(timezone(timedelta(hours=8))).isoformat()
with (OUT/(label+'.log')).open('x',encoding='utf-8') as log:r=subprocess.run(cmd,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
v=dict(command=cmd,started_at=start,finished_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),exit_code=r.returncode)
(OUT/(label+'-command.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(v,ensure_ascii=False));raise SystemExit(r.returncode)

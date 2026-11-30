"""本人检查新环境顺序命令留证；不输出继承环境或秘密。"""
from pathlib import Path
from datetime import datetime,timezone,timedelta
import json,os,subprocess,sys
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'evidence/manual-session-01/commands';OUT.mkdir(parents=True,exist_ok=True)
RUNTIME=ROOT/'runtime';RUNTIME.mkdir(exist_ok=True)
label,where,*command=sys.argv[1:]
env=os.environ.copy()
for k in list(env):
 if k.startswith('SMTP_') or k in {'APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY','DB_BUSY_TIMEOUT_MS','COOKIE_SECURE','PYTHONPATH','PYTHONHOME'}:env.pop(k,None)
for name in ['empty-user.npmrc','empty-global.npmrc']:
 p=RUNTIME/name
 if not p.exists():p.write_text('',encoding='utf-8')
env.update(PYTHONUTF8='1',PYTHONIOENCODING='utf-8',PYTHONDONTWRITEBYTECODE='1',UV_CACHE_DIR=str(RUNTIME/'uv-cache'),UV_NO_PROGRESS='1',NPM_CONFIG_CACHE=str(RUNTIME/'npm-cache'),NPM_CONFIG_USERCONFIG=str(RUNTIME/'empty-user.npmrc'),NPM_CONFIG_GLOBALCONFIG=str(RUNTIME/'empty-global.npmrc'))
stamp=datetime.now(timezone(timedelta(hours=8))).strftime('%Y%m%dT%H%M%S%f')
started=datetime.now(timezone(timedelta(hours=8))).isoformat()
with (OUT/(stamp+'-'+label+'.log')).open('wb') as stream:result=subprocess.run(command,cwd=ROOT/where,env=env,stdout=stream,stderr=subprocess.STDOUT)
record=dict(label=label,cwd=str(ROOT/where),command=command,started_at=started,ended_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),exit_code=result.returncode,log=stamp+'-'+label+'.log',human_check_passed=None)
(OUT/(stamp+'-'+label+'.json')).write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(record,ensure_ascii=False));print((OUT/record['log']).read_text(encoding='utf-8',errors='replace')[-3500:])
sys.exit(result.returncode)

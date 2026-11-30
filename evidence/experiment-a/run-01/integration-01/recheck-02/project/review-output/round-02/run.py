import sys,os,json,subprocess
from pathlib import Path
from datetime import datetime
ROOT=Path(__file__).resolve().parents[2]/'runtime/round-02-execution';OUT=Path(__file__).resolve().parent
label,where,*args=sys.argv[1:];cwd=(ROOT/where).resolve();assert cwd.is_relative_to(ROOT)
env=os.environ.copy()
for k in list(env):
 if k.startswith('SMTP_') or k in {'APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY','DB_BUSY_TIMEOUT_MS','COOKIE_SECURE','PYTHONPATH','PYTHONHOME','PYTEST_ADDOPTS','PYTEST_PLUGINS'}:env.pop(k,None)
cache=ROOT/'runtime/int-r1-f01-cache';cache.mkdir(parents=True,exist_ok=True)
for f in ['npmrc','npm-globalrc']:
 p=cache/f
 if not p.exists():p.write_text('',encoding='utf-8')
temp=ROOT/'runtime/int-r1-f01-temp';temp.mkdir(exist_ok=True)
env.update(PYTHONUTF8='1',PYTHONIOENCODING='utf-8',PYTHONDONTWRITEBYTECODE='1',UV_NO_CONFIG='1',UV_PYTHON_DOWNLOADS='never',UV_CACHE_DIR=str(cache/'uv'),NPM_CONFIG_USERCONFIG=str(cache/'npmrc'),NPM_CONFIG_GLOBALCONFIG=str(cache/'npm-globalrc'),NPM_CONFIG_CACHE=str(cache/'npm'),NPM_CONFIG_UPDATE_NOTIFIER='false',PIP_CONFIG_FILE=os.devnull,TEMP=str(temp),TMP=str(temp),PYTEST_DISABLE_PLUGIN_AUTOLOAD='1')
if args[0].startswith('.venv/'):
 args[0]=str(ROOT/args[0])
log=OUT/(label+'.log');assert not log.exists()
record={'label':label,'started_at':datetime.now().astimezone().isoformat(),'cwd':str(cwd),'argv':args,'stage':'round-02新运行技术复验（独立性保留）'}
with log.open('w',encoding='utf-8') as stream:result=subprocess.run(args,cwd=cwd,env=env,stdout=stream,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
record.update(ended_at=datetime.now().astimezone().isoformat(),exit_code=result.returncode)
with (OUT/'commands.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(record,ensure_ascii=False)+'\n')
print(log.read_text(encoding='utf-8',errors='replace'));sys.exit(result.returncode)

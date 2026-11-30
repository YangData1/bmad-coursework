from pathlib import Path
import os,sys,subprocess,json,datetime,time
root=Path.cwd(); out=root/'review-output/round-03'; work=root/'runtime/round03/project'; aux=root/'runtime/round03'
assert work.is_relative_to(root) and work.is_dir()
env={k:v for k,v in os.environ.items() if not (k.startswith(('SMTP_','UV_','PIP_','NPM_CONFIG_','npm_config_')) or k in {'APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY','PYTHONPATH','PYTHONHOME','VIRTUAL_ENV'})}
env.update(PYTHONNOUSERSITE='1',PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1',TEMP=str(aux/'temp'),TMP=str(aux/'temp'),UV_CACHE_DIR=str(aux/'uv-cache'),npm_config_cache=str(aux/'npm-cache'),npm_config_userconfig=str(aux/'npm-user-empty.npmrc'),npm_config_globalconfig=str(aux/'npm-global-empty.npmrc'),npm_config_registry='https://registry.npmjs.org',npm_config_audit='false',npm_config_fund='false')
py=str(work/'.venv/Scripts/python.exe'); action=sys.argv[1]
commands={
 'install-python':['uv','--no-config','sync','--frozen','--no-python-downloads','--python',sys.executable],
 'install-frontend':['npm.cmd','--prefix','frontend','ci','--ignore-scripts','--no-audit','--no-fund'],
 'frontend-focused':['node','--test','frontend/tests/member-profile.test.js','frontend/tests/member-profile-preflight.test.js'],
 'frontend-all':['npm.cmd','--prefix','frontend','test'],
 'build':['npm.cmd','--prefix','frontend','run','build'],
 'prepare':[py,'-B','tools/lab_runtime.py','prepare'],
 'smoke':[py,'-B','tools/lab_runtime.py','smoke'],
}
for mode in ('demo','development'):
 for tool,file in [('f01','f01_edge.py'),('extra','extra_edge.py'),('integration','integration_edge.py')]: commands[tool+'-'+mode]=[py,'-B','tools/'+file,'--mode',mode]
command=commands[action];started=datetime.datetime.now().astimezone().isoformat(); log=out/(action+'.log')
if log.exists(): raise RuntimeError('Refusing to overwrite previous command output')
with log.open('wb') as stream:
 process=subprocess.Popen(command,cwd=work,env=env,stdout=stream,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
 rc=process.wait()
record=dict(action=action,started_at=started,finished_at=datetime.datetime.now().astimezone().isoformat(),explicit_workdir=str(work),invoking_workdir=str(root),command=command,exit_code=rc,log=log.name,environment='New empty npm configs and dedicated empty caches/temp; no inherited application/SMTP/Python path/uv/pip/npm config overrides; no environment secrets logged')
with (out/'commands.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(record,ensure_ascii=False)+'\n')
print(json.dumps(record,ensure_ascii=False));print(log.read_text(encoding='utf-8',errors='replace')[-2400:]);sys.exit(rc)

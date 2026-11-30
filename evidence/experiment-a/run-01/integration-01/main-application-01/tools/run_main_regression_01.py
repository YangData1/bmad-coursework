"""应用后主线134项导出副本，按锁全新依赖与约定回归；仅本轮虚构运行物。"""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import hashlib
import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

LAB=Path(__file__).resolve().parent.parent
AREA=LAB/'main-application-01'
ROOT=AREA/'validation/project'
RUNTIME=ROOT/'runtime'
PUBLIC=Path('D:/UserData/Documents/ChatGPT/软件工程项目/evidence/experiment-a/run-01/integration-01/main-application-01')
OUT=PUBLIC/'regression';OUT.mkdir(exist_ok=False)
RUNTIME.mkdir(exist_ok=True)
def now():return datetime.now(timezone(timedelta(hours=8))).isoformat()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def verify():
    entries=json.loads((ROOT/'PRODUCT-MANIFEST.json').read_text(encoding='utf-8-sig'))
    for x in entries:
        for base in [ROOT,Path('D:/UserData/Documents/ChatGPT/软件工程项目')]:
            p=(base/x['path']).resolve();assert p.is_relative_to(base.resolve())
            b=p.read_bytes();assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256'],str(p)
    return len(entries)
verify()
cleanhome=RUNTIME/'clean-home'
for p in [cleanhome,cleanhome/'AppData/Roaming',cleanhome/'AppData/Local',RUNTIME/'temp',RUNTIME/'npm-cache',RUNTIME/'uv-cache']:
    p.mkdir(parents=True,exist_ok=True)
for name in ['empty-user.npmrc','empty-global.npmrc']:(RUNTIME/name).write_text('',encoding='utf-8')
env={k:os.environ[k] for k in ['SystemRoot','WINDIR','COMSPEC','PATHEXT'] if k in os.environ}
env.update(PATH=r'D:\nodejs;D:\experiments\python3145;C:\Windows\System32;C:\Windows',
           HOME=str(cleanhome),USERPROFILE=str(cleanhome),APPDATA=str(cleanhome/'AppData/Roaming'),LOCALAPPDATA=str(cleanhome/'AppData/Local'),
           TEMP=str(RUNTIME/'temp'),TMP=str(RUNTIME/'temp'),PYTHONUTF8='1',PYTHONIOENCODING='utf-8',PYTHONDONTWRITEBYTECODE='1',
           PYTEST_DISABLE_PLUGIN_AUTOLOAD='1',UV_NO_CONFIG='1',UV_CACHE_DIR=str(RUNTIME/'uv-cache'),UV_NO_PROGRESS='1',
           NPM_CONFIG_USERCONFIG=str(RUNTIME/'empty-user.npmrc'),NPM_CONFIG_GLOBALCONFIG=str(RUNTIME/'empty-global.npmrc'),
           NPM_CONFIG_CACHE=str(RUNTIME/'npm-cache'),NPM_CONFIG_UPDATE_NOTIFIER='false')
write(OUT/'environment-policy.json',dict(environment_inherited=False,allowed_os_keys=['SystemRoot','WINDIR','COMSPEC','PATHEXT'],
      app_smtp_secret_proxy_node_options_not_inherited=True,home_npm_uv_cache_temp_all_in_new_runtime=True,
      public_pytest_isolation='backend/tests/conftest.py',personal_config_or_database_used=False,
      actual_project=str(ROOT),source='应用后主线134项原字节导出',tests_are_new_execution=True))
commands=[]
def run(label,args,cwd=ROOT,timeout=600):
    entry=dict(label=label,command=[str(x) for x in args],cwd=str(cwd),started_at=now(),environment_inherited=False)
    with (OUT/(label+'.log')).open('xb') as f:
        p=subprocess.run(entry['command'],cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=timeout)
    entry.update(ended_at=now(),exit_code=p.returncode,log=label+'.log')
    commands.append(entry);write(OUT/'commands.json',commands)
    print(json.dumps(dict(label=label,exit_code=p.returncode,ended_at=entry['ended_at']),ensure_ascii=False),flush=True)
    if p.returncode:raise RuntimeError('回归命令失败，保留原日志，不能标done：'+label)
    return (OUT/(label+'.log')).read_text(encoding='utf-8',errors='replace')

run('python-install',[r'C:\Users\A\.local\bin\uv.exe','--no-config','sync','--frozen','--python',r'D:\experiments\python3145\python.exe','--project',str(ROOT)],timeout=240)
python=ROOT/'.venv/Scripts/python.exe'
run('versions-python',[python,'-c',"import sys,sqlite3,importlib.metadata as m;print(sys.version);print('SQLite',sqlite3.sqlite_version);print({k:m.version(k) for k in ['Flask','Werkzeug','Flask-WTF','waitress','pytest']})"])
npm=[r'D:\nodejs\node.exe',r'D:\nodejs\node_modules\npm\bin\npm-cli.js']
run('frontend-install',npm+['ci','--ignore-scripts','--no-audit','--no-fund'],ROOT/'frontend',timeout=180)
run('versions-node',[r'D:\nodejs\node.exe','--version'])
run('backend', [python,'-m','pytest','backend/tests','-q','--ignore=backend/tests/test_git_checkout.py',
       '--deselect=backend/tests/test_registration_migration.py::test_real_0001_database_upgrade_backup_and_registration_constraints',
       '--junitxml='+str(OUT/'backend-junit.xml')],timeout=600)
testlog=run('frontend',npm+['test'],ROOT/'frontend',timeout=180)
run('frontend-build',npm+['run','build'],ROOT/'frontend',timeout=180)
run('prepare-fictional-runtime',[python,'tools/lab_runtime.py','prepare'],timeout=120)
xml=ET.parse(OUT/'backend-junit.xml').getroot()
suites=list(xml.iter('testsuite'))
backend={k:sum(int(s.attrib.get(k,0)) for s in suites) for k in ['tests','errors','failures','skipped']}
frontend={k:int(re.search(r'^(?:#|ℹ)\s+'+k+r'\s+(\d+)\s*$',testlog,re.M).group(1)) for k in ['tests','pass','fail','skipped']}
assert backend['tests']>0 and backend['errors']==backend['failures']==0
assert frontend['tests']==frontend['pass']==292 and frontend['fail']==frontend['skipped']==0
dist=ROOT/'frontend/dist'
build=[]
for p in sorted(dist.rglob('*')):
    if p.is_file():
        b=p.read_bytes();build.append(dict(path=p.relative_to(dist).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
write(OUT/'build-manifest.json',build)
result=dict(completed_at=now(),source_product_files_verified=verify(),backend=backend,frontend=frontend,build_exit_code=0,
       backend_exclusions=['--ignore=backend/tests/test_git_checkout.py','--deselect=backend/tests/test_registration_migration.py::test_real_0001_database_upgrade_backup_and_registration_constraints'],
       all_backend_claimed=False,public_test_isolation_active=True,new_fictional_database_prepared=True,
       http_and_restart_check='pending',story_status='review',accepted_points=58,personal_database_used=False,real_mail_sent=0,git_write=False)
write(OUT/'regression-result.json',result)
print(json.dumps(result,ensure_ascii=False,indent=2),flush=True)

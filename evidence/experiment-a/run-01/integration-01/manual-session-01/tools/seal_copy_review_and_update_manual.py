"""核验封存独立文案复核，并更新同一个外部虚构人工环境；不操作主项目产品。"""
from pathlib import Path
from datetime import datetime, timezone, timedelta
from contextlib import closing
import hashlib
import json
import os
import re
import socket
import sqlite3
import subprocess
import time
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
REVIEW = ROOT / 'integration-copy-review/project'
OUT = REVIEW / 'review-output/copy-round-01'
MANUAL = ROOT / 'integration/manual-session-01'
DELIVERY = ROOT / 'integration/project/evidence/integration/copy-closeout-01'
PUBLIC = Path('D:/UserData/Documents/ChatGPT/软件工程项目/evidence/experiment-a/run-01/integration-01')
PREP = ROOT / 'coordinator/copy-review-seal-and-manual-update-01'
TARGET = 'frontend/src/views/AccountView.vue'

def now():
    return datetime.now(timezone(timedelta(hours=8))).isoformat()

def load(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))

def write(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')

def sha(data):
    return hashlib.sha256(data).hexdigest()

def path_in(root, name):
    root=root.resolve(); p=(root/name).resolve()
    assert p.is_relative_to(root) and p != root, name
    current=p
    while current != root:
        assert not current.is_symlink() and not current.is_junction(), str(current)
        current=current.parent
    return p

def verify(root, item):
    b=path_in(root,item['path']).read_bytes()
    assert sha(b)==item['sha256'], item['path']
    if 'bytes' in item: assert len(b)==item['bytes'],item['path']
    return b

def copy(source, dest, expected=None):
    data=source.read_bytes()
    if expected:
        assert sha(data)==expected['sha256']
        if 'bytes' in expected: assert len(data)==expected['bytes']
    if dest.exists():
        assert dest.read_bytes()==data, '保留不同字节的已有封存：'+str(dest)
        return
    dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
    assert dest.read_bytes()==data

def manifest(root, names):
    result=[]
    for name in sorted(names):
        b=path_in(root,name).read_bytes()
        result.append(dict(path=name,bytes=len(b),sha256=sha(b)))
    return result

def powershell(script):
    # 输出只限当前虚构服务的PID、命令和监听，不读取环境变量或个人配置。
    r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=30)
    if r.returncode: raise RuntimeError('服务身份核验/停止命令失败：'+r.stderr)
    return r.stdout.strip()

def public_state():
    dbpath=(MANUAL/'runtime/baseline.sqlite3').resolve()
    assert dbpath.is_relative_to((MANUAL/'runtime').resolve()) and dbpath.is_file()
    with closing(sqlite3.connect(dbpath.as_uri()+'?mode=ro', uri=True)) as db:
        db.row_factory=sqlite3.Row
        assert db.execute('PRAGMA foreign_key_check').fetchall()==[]
        def rows(sql):return [dict(r) for r in db.execute(sql)]
        return {
            'accounts_public':rows('SELECT id,login_name,email,auth_version,membership_status,management_role FROM accounts ORDER BY id'),
            'target_email_public_state':rows('SELECT id,email,email_version,auth_version FROM accounts WHERE id=3')[0],
            'profiles':rows('SELECT * FROM verified_profiles ORDER BY account_id'),
            'applications':rows('SELECT account_id,status,version,proposed_platform_account,proposed_research_group,submitted_at,reviewed_at FROM membership_applications ORDER BY account_id'),
            'head':rows('SELECT * FROM administration_head'),
            'servers':rows('SELECT * FROM servers ORDER BY id')}

if PREP.exists():
    assert {p.name for p in PREP.iterdir()} <= {'review-seal-receipt.json','seal_copy_review_and_update_manual.initial.py','coordinator-update-tool-error-01.json'}, '仅恢复已知停服前工具错误；拒绝重复运行更新'
PREP.mkdir(parents=True,exist_ok=True)
summary={'started_at':now(),'human_results':None,'human_acceptance':None,'accepted_points':58,'main_product_applied':False,'git_write':False}
input_bytes=(REVIEW/'REVIEW-INPUTS.json').read_bytes()
inputs=json.loads(input_bytes)
assert sha(input_bytes)=='05f72d8a731776278cf340cc7228029c584676873f43216d34d5e44ebfeffa88'
assert len(inputs['files'])==481
for x in inputs['files']:verify(REVIEW,x)
output_bytes=(OUT/'outputs-manifest.json').read_bytes()
side=(OUT/'outputs-manifest.sha256').read_text(encoding='utf-8-sig').strip().split()
assert side[0]==sha(output_bytes) and side[-1]=='outputs-manifest.json'
outputs=json.loads(output_bytes)
assert len(outputs['files'])==outputs['file_count']==48
assert len({x['path'].casefold() for x in outputs['files']})==48
for x in outputs['files']:verify(OUT,x)
findings=load(OUT/'findings.json')
assert findings['conclusion']=='通过' and findings['product_findings']==[] and findings['blocking_findings']==0
assert load(OUT/'frontend-test-summary.json')['summary']['pass']=='292'
assert load(OUT/'frontend-build.json')['exit_code']==0
all_output_names=[x['path'] for x in outputs['files']]+['outputs-manifest.json','outputs-manifest.sha256']
for dest in [ROOT/'coordinator/frozen/integration/copy-review-round-01',PUBLIC/'copy-review-round-01']:
    for name in all_output_names:copy(path_in(OUT,name),path_in(dest,name))
receipt=dict(checked_at=now(),conclusion='通过',scope='两段账号页能力说明同步及其前端影响',new_product_findings=0,
             protected_files_verified=481,review_inputs_sha256=sha(input_bytes),output_files_verified=48,archived_files=50,
             outputs_manifest_sha256=sha(output_bytes),side_sha_matches=True,reviewer_independence='操作者新建确认及新聊天可见记录；不声称可核实平台完整谱系',
             frontend_independent_pass=292,frontend_independent_build_exit_code=0,human_acceptance=None,accepted_points=58,
             original_xy_and_integration_history_unchanged=True,main_product_applied=False,git_write=False)
write(PREP/'review-seal-receipt.json',receipt)
write(PUBLIC/'copy-review-round-01-seal-receipt.json',receipt)

old=load(MANUAL/'PRODUCT-MANIFEST.json');new=load(DELIVERY/'product-manifest.json')
assert len(old)==len(new)==134
assert [x['path'] for x in old]==[x['path'] for x in new]
assert [a['path'] for a,b in zip(old,new) if a!=b]==[TARGET]
for x in old:verify(MANUAL,x)
for x in new:verify(DELIVERY/'product-snapshot',x)
standards=load(MANUAL/'STANDARD-MANIFEST.json')
for x in standards:verify(MANUAL,x)
before=public_state()
assert len(before['servers'])==4 and all(x['version']==1 for x in before['servers'])
assert next(x for x in before['profiles'] if x['account_id']==2)['version']==7
assert before['target_email_public_state']['auth_version']==2
prior=load(MANUAL/'evidence/manual-session-01/after-password-reset-public-state.json')
for key in before:
    if isinstance(before[key],list):
        assert len(before[key])==len(prior[key]),key
        assert [{k:row[k] for k in old_row} for row,old_row in zip(before[key],prior[key])]==prior[key], '历史已记录字段发生变化，暂停核清：'+key
    else:
        assert before[key]==prior[key], '人工终态出现新变化，暂停核清：'+key
write(PREP/'before-restart-public-state.json',before)
copy(MANUAL/'PRODUCT-MANIFEST.json',PREP/'before-PRODUCT-MANIFEST.json')
copy(MANUAL/TARGET,PREP/'before'/TARGET)
old_dist_files=[p.relative_to(MANUAL/'frontend/dist').as_posix() for p in (MANUAL/'frontend/dist').rglob('*') if p.is_file()]
old_dist_manifest=manifest(MANUAL/'frontend/dist',old_dist_files)
write(PREP/'before-build-manifest.json',old_dist_manifest)
for x in old_dist_manifest:copy(path_in(MANUAL/'frontend/dist',x['path']),path_in(PREP/'before-dist',x['path']),x)

# 动态核实监听者及其父进程，精确限定为本人工环境；不盲杀缓存PID。
identity_script=r'''
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new($false)
$labListeners=@(Get-NetTCPConnection -LocalPort 8041 -State Listen)
if($labListeners.Count -ne 1 -or $labListeners[0].LocalAddress -ne '127.0.0.1'){throw 'Unexpected listener'}
$labChild=Get-CimInstance Win32_Process -Filter ('ProcessId='+$labListeners[0].OwningProcess)
$labParent=Get-CimInstance Win32_Process -Filter ('ProcessId='+$labChild.ParentProcessId)
$labExpected='D:\CourseLabs\ExperimentA\run-01\integration\manual-session-01\.venv\Scripts\python.exe tools/lab_runtime.py serve --mode demo --port 8041'
if($labChild.CommandLine -ne $labExpected -or $labParent.CommandLine -ne $labExpected){throw 'Service identity mismatch'}
@($labChild,$labParent)|Select-Object ProcessId,ParentProcessId,ExecutablePath,CommandLine|ConvertTo-Json -Depth 3
'''
identities=json.loads(powershell(identity_script))
write(PREP/'old-service-identity.json',identities)
assert len(identities)==2
for ident in identities:
    pid=int(ident['ProcessId'])
    # 每次停止前再次核实命令；进程自行退出则不操作。
    stop_script=f"""
$ErrorActionPreference='Stop'
$labProc=Get-CimInstance Win32_Process -Filter 'ProcessId={pid}'
if($null -ne $labProc){{
 if($labProc.CommandLine -ne 'D:\\CourseLabs\\ExperimentA\\run-01\\integration\\manual-session-01\\.venv\\Scripts\\python.exe tools/lab_runtime.py serve --mode demo --port 8041'){{throw 'PID identity changed'}}
 Stop-Process -Id {pid} -ErrorAction Stop
}}
"""
    powershell(stop_script)
for attempt in range(30):
    with socket.socket() as s:
        if s.connect_ex(('127.0.0.1',8041))!=0:break
    time.sleep(.1)
else:raise RuntimeError('8041仍有监听，保留现场，不继续更新')
summary['old_service_stopped_at']=now()

# 备份只保存在本虚构runtime内，不归档数据库或私有配置/凭据。
backup_dir=MANUAL/'runtime/copy-closeout-01';backup_dir.mkdir(exist_ok=False)
with closing(sqlite3.connect((MANUAL/'runtime/baseline.sqlite3').resolve().as_uri()+'?mode=ro',uri=True)) as source:
    with closing(sqlite3.connect(backup_dir/'before-restart.sqlite3')) as dest:source.backup(dest)
copy(MANUAL/'runtime/server-process.json',backup_dir/'before-server-process.json')
new_target=next(x for x in new if x['path']==TARGET)
(MANUAL/TARGET).write_bytes(verify(DELIVERY/'product-snapshot',new_target))
write(MANUAL/'PRODUCT-MANIFEST.json',new)
build=load(OUT/'build-manifest.json')
for x in build['files']:
    data=verify(OUT,x)
    rel=x['path'].removeprefix('build-artifacts/')
    assert rel != x['path']
    dest=path_in(MANUAL/'frontend/dist',rel);dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
    assert dest.read_bytes()==data
for x in new:verify(MANUAL,x)
for x in standards:verify(MANUAL,x)
assert public_state()==before

env=os.environ.copy()
for k in list(env):
    if k.upper().startswith('SMTP_') or k.upper() in {'APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY','DB_BUSY_TIMEOUT_MS','COOKIE_SECURE','PYTHONPATH','PYTHONHOME'}:
        env.pop(k,None)
env.update(PYTHONUTF8='1',PYTHONIOENCODING='utf-8',PYTHONDONTWRITEBYTECODE='1')
cmd=[str(MANUAL/'.venv/Scripts/python.exe'),'tools/lab_runtime.py','serve','--mode','demo','--port','8041']
with (backup_dir/'server-stdout.log').open('xb') as stdout,(backup_dir/'server-stderr.log').open('xb') as stderr:
    server=subprocess.Popen(cmd,cwd=MANUAL,env=env,stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW)
server_record=dict(pid=server.pid,command=cmd,cwd=str(MANUAL),started_at=now())
write(MANUAL/'runtime/server-process.json',server_record)
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
for attempt in range(40):
    assert server.poll() is None,'新虚构服务提前退出，请保留本次runtime日志'
    try:
        with opener.open('http://127.0.0.1:8041/account',timeout=2) as response:
            html=response.read().decode('utf-8')
            assert response.status==200
        break
    except OSError:time.sleep(.2)
else:raise RuntimeError('新虚构服务存活检查超时')
served=[]
for x in build['files']:
    rel=x['path'].removeprefix('build-artifacts/')
    url='http://127.0.0.1:8041/'+('account' if rel=='index.html' else rel)
    with opener.open(url,timeout=3) as response:data=response.read()
    assert len(data)==x['bytes'] and sha(data)==x['sha256'],rel
    served.append(dict(path=rel,bytes=len(data),sha256=sha(data),matches_independent_build=True))
after=public_state();assert after==before
write(PREP/'after-restart-public-state.json',after)
summary.update(completed_at=now(),server=server_record,source_product_count=134,source_changed_paths=[TARGET],other_product_files_unchanged=133,
               standards_unchanged=202,old_build_files_preserved=len(old_dist_manifest),build_source='独立文案复核copy-round-01/build-artifacts',
               reused_independent_build=True,tests_or_build_repeated=False,served_assets=served,
               public_database_state_equal=True,database_backup='仅本人工runtime/copy-closeout-01/before-restart.sqlite3，不归档',
               existing_runtime_config_and_passwords_preserved=True,browser_profiles_untouched=True,
               manual_environment_updated=True,prior_65_checks_remain_previous_product_evidence=True,new_manual_checks_pending=True,
               human_pass_count=65,seven_day_observation_started=False)
write(PREP/'manual-update-result.json',summary)
copy(MANUAL/'PRODUCT-MANIFEST.json',PREP/'after-PRODUCT-MANIFEST.json')
update_names=[p.relative_to(PREP).as_posix() for p in PREP.rglob('*') if p.is_file()]
update_manifest=manifest(PREP,update_names)
write(PREP/'update-evidence-manifest.json',dict(files=update_manifest,private_runtime_copied=False))
for dest in [PUBLIC/'manual-session-01/environment/copy-update-01',ROOT/'coordinator/frozen/integration/manual-copy-update-01']:
    assert not dest.exists()
    for x in update_manifest:copy(path_in(PREP,x['path']),path_in(dest,x['path']),x)
    copy(PREP/'update-evidence-manifest.json',dest/'update-evidence-manifest.json')
print(json.dumps({k:summary[k] for k in ['completed_at','source_product_count','source_changed_paths','standards_unchanged','reused_independent_build','public_database_state_equal','manual_environment_updated','human_pass_count','new_manual_checks_pending','main_product_applied']},ensure_ascii=False,indent=2))

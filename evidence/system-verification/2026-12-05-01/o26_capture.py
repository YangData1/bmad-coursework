"""O26-01新虚构副本取证；不改业务/旧证据，不推定历史根因。"""
from datetime import datetime, timezone, timedelta
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import uuid

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[2]
for key in list(os.environ):
    if key.startswith('SMTP_') or key in {'APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY','DB_BUSY_TIMEOUT_MS','COOKIE_SECURE','PYTHONPATH'}:
        os.environ.pop(key,None)
os.environ['PYTHONIOENCODING']='utf-8'
sys.path.insert(0,str(ROOT/'scripts'))
from verify_runtime import free_port,server,wait_url,run
from verify_server_correction_runtime import prepare,state
from verify_bootstrap_runtime import clean_env


def save(path,data):path.write_text(json.dumps(data,ensure_ascii=True,indent=2)+'\n',encoding='utf-8')


def main():
    label=sys.argv[1] if len(sys.argv)>1 else 'o26-capture-02'
    if not label.startswith('o26-capture-') or Path(label).name!=label:raise RuntimeError('须指定新的本轮取证label')
    capture=OUT/label
    capture.mkdir(exist_ok=False)
    records=[]
    for mode in ['demo','development']:
        local=capture/mode
        local.mkdir()
        workspace=(ROOT/'.analysis'/('review-isolated-o26-'+uuid.uuid4().hex[:12])).resolve()
        if not workspace.is_relative_to(ROOT/'.analysis') or workspace.exists():raise RuntimeError('隔离路径不符')
        record=dict(mode=mode,workspace=str(workspace),verified_before_creation=True,started_at=datetime.now(timezone(timedelta(hours=8))).isoformat())
        save(local/'command.json',record)
        prepare(workspace,local)
        before=state(workspace)
        env=clean_env()
        env['O26_TEST_PASSWORD']=json.loads((workspace/'private-login.json').read_text(encoding='utf-8'))['password']
        port=free_port()
        command=[sys.executable,str(ROOT/'scripts/verify_server_correction_runtime.py'),'--serve','--workspace',str(workspace),'--mode',mode,'--port',str(port)]
        edge=[shutil.which('node'),str(OUT/'o26_edge.mjs')]
        (local/'edge').mkdir()
        try:
            with server(command,workspace,env,local/'normal.log'):
                base=f'http://127.0.0.1:{port}'
                wait_url(base+'/api/system/status')
                if mode=='development':
                    vite_port=free_port();env['BACKEND_PORT']=str(port)
                    with server([shutil.which('npm.cmd'),'--prefix','frontend','run','dev','--','--port',str(vite_port)],ROOT,env,local/'vite.log'):
                        base=f'http://127.0.0.1:{vite_port}';wait_url(base)
                        run(edge+[base,str(local/'edge'),str(workspace)],ROOT,env,local,'edge')
                else:run(edge+[base,str(local/'edge'),str(workspace)],ROOT,env,local,'edge')
            after=state(workspace)
            assert before['registrations']==after['registrations'] and before['profiles']==after['profiles'] and before['head']==after['head']
            assert before['accounts']==after['accounts']
            sid=before['servers'][0]['id']
            expected=[dict(r) for r in before['servers']]
            actual=[dict(r) for r in after['servers']]
            for old,new in zip(expected,actual):
                if old['id']==sid:
                    assert new['version']==old['version']+1 and new['description']=='O26明确虚构一次保存'
                    for key in ['description','version','updated_at']:old.pop(key);new.pop(key)
                assert old==new
            record.update(passed=True,third_connection=True,registrations_profiles_head_accounts_unchanged=True,
                only_explicit_server_patch=True,source={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ['frontend/src/api.js','frontend/src/auth.js','frontend/src/App.vue']},
                edge=json.loads((local/'edge/results.json').read_text(encoding='utf-8')))
        except Exception as error:
            record.update(passed=False,error_type=type(error).__name__)
            save(local/'command.json',record)
            raise
        finally:
            record['services_context_closed']=True
            save(local/'command.json',record)
        records.append(record)
    save(capture/'results.json',dict(baseline=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        modes=records,status='open/root-cause-unknown',personal_material_used=False,real_mail_attempts=0,autodl_operations=0,
        independent_review=False,human_acceptance=None))
    print('O26采集完成，两模式结果分别保留；原根因未知，继续open。')


if __name__=='__main__':main()

"""2.6新虚构环境真实API/CLI前置、两模式Edge、第三连接及同库重启。"""
import argparse
from contextlib import closing
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import re
import secrets
import shutil
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from verify_runtime import ROOT,free_port,run,server,wait_url
from verify_bootstrap_runtime import clean_env
from verify_review_runtime import clone,isolated_app,checked_workspace,NAMES,fixture
from verify_usage_registration_runtime import state as base_state,serve
from verify_shared_server_plans_runtime import actor


def state(workspace):
    result=base_state(workspace)
    with closing(sqlite3.connect(checked_workspace(workspace)/'instance/app.sqlite3')) as db:
        db.row_factory=sqlite3.Row
        result['profiles']=[dict(r) for r in db.execute('SELECT * FROM verified_profiles ORDER BY account_id')]
    return result


def setup_extra(workspace):
    app=isolated_app(workspace,'development')
    private=json.loads((workspace/'private-login.json').read_text(encoding='utf-8'));password=private['password']
    head,post=actor(app,NAMES[0],password)
    for account in private['accounts'][1:]:post(f'management/members/applications/{account["account_id"]}/review',dict(decision='approved',expected_version=1,reason=''))
    names=['虚构原完整服务器 <script>window.badCorrection=true</script> A  B '+'长完整名称'*20,
           '虚构另一服务器原名','虚构未知结果核对服务器','虚构读取失败目标']
    targets=[post('management/servers',dict(name=name,description='2.6明确虚构清单，不连接AutoDL'))['server'] for name in names]
    owner,owner_post=actor(app,NAMES[1],password)
    sid=targets[0]['id']
    old=owner_post(f'servers/{sid}/registrations',dict(estimate_kind='unknown',expected_end_at=None))['registration']
    owner_post(f'registrations/{old["id"]}/end',{})
    own=owner_post(f'servers/{sid}/registrations',dict(estimate_kind='unknown',expected_end_at=None))['registration']
    token=owner.get('/api/auth/csrf').json['data']['csrf_token']
    response=owner.patch(f'/api/registrations/{own["id"]}',json=dict(estimate_kind='at',expected_end_at='2090-01-02T20:00+08:00',change_note='2.6修正前真实更新计划',expected_version=1),headers={'X-CSRFToken':token})
    assert response.status_code==200
    for name in NAMES[2:4]:
        _,other_post=actor(app,name,password);other_post(f'servers/{sid}/registrations',dict(estimate_kind='unknown',expected_end_at=None))
    post(f'management/members/{private["accounts"][2]["account_id"]}/revoke',{})
    (workspace/'correction-targets.json').write_text(json.dumps(dict(servers=targets,old=old,own=response.json['data']['registration']),ensure_ascii=False),encoding='utf-8')
    print('2.6真实API前置：多人创建/更新/self结束/撤销遗留，原head由真实CLI引导；真实邮件0。')


def reset_head(workspace):
    app=isolated_app(workspace,'development');client=app.test_client()
    private_path=workspace/'private-login.json';private=json.loads(private_path.read_text(encoding='utf-8'))
    def post(action,body):
        token=client.get('/api/auth/csrf').json['data']['csrf_token']
        r=client.post('/api/auth/password-reset/'+action,json=body,headers={'X-CSRFToken':token});assert r.status_code==200,r.json['code'];return r.json['data']
    flow=post('start',dict(email='review-fictional-0@example.org'))
    code=re.search(r'验证码：([0-9]{6})',app.extensions['mail'].deliveries[-1]['body']).group(1)
    capability=post('verify',{k:flow[k] for k in ['flow_id','flow_token','generation','submission_version','email']}|dict(code=code))
    password=secrets.token_urlsafe(24)
    post('complete',dict(reset_grant=capability['reset_grant'],password=password))
    private['head_password']=password;private_path.write_text(json.dumps(private,ensure_ascii=False),encoding='utf-8')
    print('真实1.9 Mock找回使head旧会话失效，未输出口令，真实邮件0。')


def prepare(workspace,output):
    clone(workspace,output)
    run([sys.executable,str(Path(__file__).resolve()),'--setup-extra','--workspace',str(workspace)],workspace,clean_env(),output,'correction-extra-apis')


def verify(output):
    output.mkdir(parents=True,exist_ok=False);(ROOT/'.analysis').mkdir(exist_ok=True);results=[]
    for mode in ['demo','development']:
        with TemporaryDirectory(prefix='review-isolated-correction-',dir=ROOT/'.analysis') as temporary:
            workspace=Path(temporary)/'review-isolated-app';local=output/mode;local.mkdir();prepare(workspace,local)
            env=clean_env();env['CORRECTION_TEST_PASSWORD']=json.loads((workspace/'private-login.json').read_text(encoding='utf-8'))['password']
            port=free_port();command=[sys.executable,str(Path(__file__).resolve()),'--serve','--workspace',str(workspace),'--mode',mode,'--port',str(port)]
            before=state(workspace)
            edge=[shutil.which('node'),'scripts/verify_server_correction_edge.mjs'];args=[str(local/'edge'),str(workspace),sys.executable]
            with server(command,workspace,env,local/'normal.log'):
                base=f'http://127.0.0.1:{port}';wait_url(base+'/api/system/status')
                if mode=='development':
                    vite_port=free_port();env['BACKEND_PORT']=str(port)
                    with server([shutil.which('npm.cmd'),'--prefix','frontend','run','dev','--','--port',str(vite_port)],ROOT,env,local/'vite.log'):
                        vite=f'http://127.0.0.1:{vite_port}';wait_url(vite);run(edge+[vite]+args,ROOT,env,local,'edge')
                else:run(edge+[base]+args,ROOT,env,local,'edge')
            after=state(workspace)
            assert after['head']==before['head'] and after['profiles']==before['profiles']
            saved_only=json.loads((local/'edge/after-correction.json').read_text(encoding='utf-8'))
            assert saved_only['registrations']==before['registrations'] and saved_only['head']==before['head']
            assert len(after['servers'])==len(before['servers']) and [r['id'] for r in after['servers']]==[r['id'] for r in before['servers']]
            assert [r['enabled'] for r in after['servers']]==[r['enabled'] for r in before['servers']]
            assert after['registrations'][0]==before['registrations'][0] and after['registrations'][2:4]==before['registrations'][2:4]
            with server(command,workspace,env,local/'restart.log'):
                wait_url(base+'/api/system/status');run(edge+[base]+args+['--restart'],ROOT,env,local,'edge-restart')
                assert state(workspace)==after
            results.append(dict(mode=mode,before=before,after=after,third_connection_checked=True,restart_persistent=True,edge=json.loads((local/'edge/result.json').read_text(encoding='utf-8'))))
    (output/'results.json').write_text(json.dumps(dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
        baseline=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),python=sys.version,sqlite=sqlite3.sqlite_version,
        locks={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ['uv.lock','frontend/package-lock.json']},modes=results,
        personal_database_used=False,real_mail_attempts=0,autodl_operations=0,independent_review=False,human_acceptance=None),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('2.6两模式Edge、第三连接保持及同库重启通过。')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path);p.add_argument('--workspace',type=Path)
    p.add_argument('--setup-extra',action='store_true');p.add_argument('--serve',action='store_true');p.add_argument('--snapshot-output',type=Path)
    p.add_argument('--role',choices=['promote','demote']);p.add_argument('--reset-head',action='store_true')
    p.add_argument('--mode',choices=['demo','development'],default='demo');p.add_argument('--port',type=int,default=8026)
    a=p.parse_args()
    if a.workspace is not None:a.workspace=checked_workspace(a.workspace)
    if a.setup_extra:setup_extra(a.workspace)
    elif a.serve:serve(a.workspace,a.mode,a.port)
    elif a.snapshot_output:a.snapshot_output.write_text(json.dumps(state(a.workspace),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    elif a.role:fixture(a.workspace,a.role)
    elif a.reset_head:reset_head(a.workspace)
    elif a.output:verify(a.output.resolve())
    else:p.error('指定--output新证据目录或虚构worker参数')

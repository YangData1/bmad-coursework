"""2.7虚构真实API/CLI前置，两模式Edge、第三连接及同库重启。"""
import argparse
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from verify_runtime import ROOT, free_port, run, server, wait_url
from verify_bootstrap_runtime import clean_env
from verify_review_runtime import checked_workspace, isolated_app, NAMES, fixture, clone
from verify_server_correction_runtime import state, reset_head
from verify_usage_registration_runtime import serve
from verify_shared_server_plans_runtime import actor


def setup_extra(workspace):
    app=isolated_app(workspace,'development')
    password=json.loads((workspace/'private-login.json').read_text(encoding='utf-8'))['password']
    head,post=actor(app,NAMES[0],password)
    private=json.loads((workspace/'private-login.json').read_text(encoding='utf-8'))
    for account in private['accounts'][1:]:post(f'management/members/applications/{account["account_id"]}/review',dict(decision='approved',expected_version=1,reason=''))
    names=['虚构2.7原完整服务器 <script>window.badDisabling=true</script> A  B '+'长完整名称'*20,
           '虚构2.7其他服务器保持','虚构2.7未知结果核对服务器','虚构2.7读取失败目标']
    servers=[post('management/servers',dict(name=name,description='2.7明确虚构清单，不连接AutoDL'))['server'] for name in names]
    sid=servers[0]['id'];tid=servers[1]['id']
    owner,own=actor(app,NAMES[1],password)
    old=own(f'servers/{sid}/registrations',dict(estimate_kind='unknown',expected_end_at=None))['registration']
    own(f'registrations/{old["id"]}/end',{})
    registration=own(f'servers/{sid}/registrations',dict(estimate_kind='unknown',expected_end_at=None))['registration']
    token=owner.get('/api/auth/csrf').json['data']['csrf_token']
    response=owner.patch(f'/api/registrations/{registration["id"]}',json=dict(estimate_kind='at',expected_end_at='2090-01-02T20:00+08:00',change_note='2.7真实更新计划',expected_version=1),headers={'X-CSRFToken':token})
    assert response.status_code==200
    for name in NAMES[2:4]:
        _,member_post=actor(app,name,password);member_post(f'servers/{sid}/registrations',dict(estimate_kind='unknown',expected_end_at=None))
    post(f'management/members/{private["accounts"][2]["account_id"]}/revoke',{})
    post(f'servers/{sid}/registrations',dict(estimate_kind='unknown',expected_end_at=None))
    own(f'servers/{tid}/registrations',dict(estimate_kind='unknown',expected_end_at=None))
    targets=dict(servers=servers,old=old,own=response.json['data']['registration'])
    (workspace/'disabling-targets.json').write_text(json.dumps(targets,ensure_ascii=False),encoding='utf-8')
    print('2.7新增真实API前置：S含head本人、多人/更新/撤销遗留/self；T有未结束对照。真实邮件/AutoDL 0。')


def prepare(workspace,output):
    clone(workspace,output)
    run([sys.executable,str(Path(__file__).resolve()),'--setup-extra','--workspace',str(workspace)],workspace,clean_env(),output,'disabling-extra-apis')


def verify(output):
    output.mkdir(parents=True,exist_ok=False);(ROOT/'.analysis').mkdir(exist_ok=True);modes=[]
    for mode in ['demo','development']:
        with TemporaryDirectory(prefix='review-isolated-disabling-',dir=ROOT/'.analysis') as temporary:
            workspace=Path(temporary)/'review-isolated-app';local=output/mode;local.mkdir();prepare(workspace,local)
            env=clean_env();port=free_port()
            command=[sys.executable,str(Path(__file__).resolve()),'--serve','--workspace',str(workspace),'--mode',mode,'--port',str(port)]
            before=state(workspace)
            edge=[shutil.which('node'),'scripts/verify_server_disabling_edge.mjs'];args=[str(local/'edge'),str(workspace),sys.executable]
            with server(command,workspace,env,local/'normal.log'):
                base=f'http://127.0.0.1:{port}';wait_url(base+'/api/system/status')
                if mode=='development':
                    vite_port=free_port();env['BACKEND_PORT']=str(port)
                    with server([shutil.which('npm.cmd'),'--prefix','frontend','run','dev','--','--port',str(vite_port)],ROOT,env,local/'vite.log'):
                        vite=f'http://127.0.0.1:{vite_port}';wait_url(vite);run(edge+[vite]+args,ROOT,env,local,'edge')
                else:run(edge+[base]+args,ROOT,env,local,'edge')
            after=state(workspace)
            assert after['head']==before['head'] and after['profiles']==before['profiles']
            assert after['registrations'][0]==before['registrations'][0]
            assert after['servers'][1]==before['servers'][1] and after['registrations'][5]==before['registrations'][5]
            with server(command,workspace,env,local/'restart.log'):
                wait_url(base+'/api/system/status');run(edge+[base]+args+['--restart'],ROOT,env,local,'edge-restart')
                assert state(workspace)==after
            modes.append(dict(mode=mode,before=before,after=after,third_connection_checked=True,restart_persistent=True,
                              edge=json.loads((local/'edge/result.json').read_text(encoding='utf-8'))))
    (output/'results.json').write_text(json.dumps(dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
        baseline=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),python=sys.version,sqlite=sqlite3.sqlite_version,
        locks={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ['uv.lock','frontend/package-lock.json']},modes=modes,
        personal_database_used=False,real_mail_attempts=0,autodl_operations=0,independent_review=False,human_acceptance=None),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('2.7两模式Edge、第三连接及同库重启通过。')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path);p.add_argument('--workspace',type=Path)
    p.add_argument('--setup-extra',action='store_true');p.add_argument('--serve',action='store_true');p.add_argument('--snapshot-output',type=Path)
    p.add_argument('--role',choices=['promote','demote']);p.add_argument('--reset-head',action='store_true')
    p.add_argument('--mode',choices=['demo','development'],default='demo');p.add_argument('--port',type=int,default=8027)
    a=p.parse_args()
    if a.workspace is not None:a.workspace=checked_workspace(a.workspace)
    if a.setup_extra:setup_extra(a.workspace)
    elif a.serve:serve(a.workspace,a.mode,a.port)
    elif a.snapshot_output:a.snapshot_output.write_text(json.dumps(state(a.workspace),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    elif a.role:fixture(a.workspace,a.role)
    elif a.reset_head:reset_head(a.workspace)
    elif a.output:verify(a.output.resolve())
    else:p.error('指定--output新证据目录或虚构worker参数')

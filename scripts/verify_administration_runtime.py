"""3.1：新虚构API/CLI前置、真实Edge任命/原会话管理、两模式与同库重启。"""
import argparse
from datetime import datetime,timezone,timedelta
import hashlib,json,shutil,sqlite3,subprocess,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from verify_runtime import ROOT,free_port,run,server,wait_url
from verify_bootstrap_runtime import clean_env
from verify_review_runtime import clone,isolated_app,checked_workspace,NAMES
from verify_shared_server_plans_runtime import actor
from verify_server_correction_runtime import state,reset_head
from verify_usage_registration_runtime import serve


def setup_extra(workspace):
    app=isolated_app(workspace,'development');private=json.loads((workspace/'private-login.json').read_text(encoding='utf-8'))
    head,post=actor(app,NAMES[0],private['password'])
    # 甲、长资料、另一候选获批；乙保留pending供甲真实任命后审核。
    for i in [1,3,4]:post(f'management/members/applications/{private["accounts"][i]["account_id"]}/review',dict(decision='approved',expected_version=1,reason=''))
    servers=[post('management/servers',dict(name=name,description='3.1明确虚构，不连接AutoDL'))['server'] for name in ['虚构3.1原服务器','虚构3.1其他服务器']]
    sid=servers[0]['id'];_,own=actor(app,NAMES[1],private['password'])
    old=own(f'servers/{sid}/registrations',dict(estimate_kind='unknown',expected_end_at=None))['registration'];own(f'registrations/{old["id"]}/end',{})
    closed=own(f'servers/{sid}/registrations',dict(estimate_kind='unknown',expected_end_at=None))['registration']
    post(f'management/servers/{sid}/disable',dict(expected_version=1));post(f'management/servers/{sid}/enable',dict(expected_version=2))
    current=own(f'servers/{sid}/registrations',dict(estimate_kind='unknown',expected_end_at=None))['registration']
    _,other=actor(app,NAMES[3],private['password']);other(f'servers/{sid}/registrations',dict(estimate_kind='unknown',expected_end_at=None))
    (workspace/'administration-targets.json').write_text(json.dumps(dict(accounts=private['accounts'],servers=servers,old=old,closed=closed,current=current),ensure_ascii=False,indent=2),encoding='utf-8')
    print('3.1虚构前置：原API五账号/真实CLI唯一head；三人获批、乙pending；真实self/停用关闭/启用后新登记/多人共享，尚无任命。')


def prepare(workspace,output):
    clone(workspace,output)
    run([sys.executable,str(Path(__file__).resolve()),'--setup-extra','--workspace',str(workspace)],workspace,clean_env(),output,'administration-extra-apis')


def verify(output):
    output.mkdir(parents=True,exist_ok=False);results=[]
    for mode in ['demo','development']:
        with TemporaryDirectory(prefix='review-isolated-administration-',dir=ROOT/'.analysis') as temporary:
            workspace=Path(temporary)/'review-isolated-app';local=output/mode;local.mkdir();prepare(workspace,local)
            env=clean_env();port=free_port();command=[sys.executable,str(Path(__file__).resolve()),'--serve','--workspace',str(workspace),'--mode',mode,'--port',str(port)]
            before=state(workspace);edge=[shutil.which('node'),'scripts/verify_administration_edge.mjs'];args=[str(local/'edge'),str(workspace),sys.executable]
            def browser_round(base,restart=False):run(edge+[base]+args+(['--restart'] if restart else []),ROOT,env,local,'edge-restart' if restart else 'edge')
            with server(command,workspace,env,local/'normal.log'):
                base=f'http://127.0.0.1:{port}';wait_url(base+'/api/system/status')
                if mode=='development':
                    vite_port=free_port();env['BACKEND_PORT']=str(port)
                    with server([shutil.which('npm.cmd'),'--prefix','frontend','run','dev','--','--port',str(vite_port)],ROOT,env,local/'vite.log'):
                        vite=f'http://127.0.0.1:{vite_port}';wait_url(vite);browser_round(vite)
                else:browser_round(base)
            after=state(workspace)
            assert before['head']==after['head'] and after['accounts'][1]['management_role']=='admin'
            with server(command,workspace,env,local/'restart.log'):
                base=f'http://127.0.0.1:{port}';wait_url(base+'/api/system/status')
                if mode=='development':
                    with server([shutil.which('npm.cmd'),'--prefix','frontend','run','dev','--','--port',str(vite_port)],ROOT,env,local/'vite-restart.log'):
                        wait_url(vite);browser_round(vite,True)
                else:browser_round(base,True)
            assert state(workspace)==after
            results.append(dict(mode=mode,head_unchanged=True,real_appointment=True,original_member_session=True,restart_persistent=True,before=before,after=after))
    sha=lambda p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
    (output/'results.json').write_text(json.dumps(dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
        baseline=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),python=sys.version,sqlite=sqlite3.sqlite_version,
        locks={p:sha(p) for p in ['uv.lock','frontend/package-lock.json']},modes=results,personal_database_used=False,real_mail_attempts=0,
        normal_role_setup='真实P12确认任命；不使用角色fixture',independent_review=None,human_acceptance=None),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('3.1两模式Edge/原会话分担管理/在途异常/重启完成；人工结果留空。')


if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8');p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path);p.add_argument('--workspace',type=Path);p.add_argument('--setup-extra',action='store_true');p.add_argument('--serve',action='store_true')
    p.add_argument('--mode',choices=['demo','development'],default='demo');p.add_argument('--port',type=int);p.add_argument('--reset-head',action='store_true');p.add_argument('--snapshot-output',type=Path)
    a=p.parse_args()
    if a.setup_extra:setup_extra(checked_workspace(a.workspace))
    elif a.serve:serve(checked_workspace(a.workspace),a.mode,a.port)
    elif a.reset_head:reset_head(checked_workspace(a.workspace))
    elif a.snapshot_output:a.snapshot_output.write_text(json.dumps(state(checked_workspace(a.workspace)),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    elif a.output:verify(a.output.resolve())
    else:p.error('指定新--output或明确隔离worker参数')

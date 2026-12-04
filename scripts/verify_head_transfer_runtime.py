"""3.3新虚构副本：真实CLI/API、双方三类登记、两模式稳定Edge和最新head重启。"""
import argparse
from datetime import datetime,timezone,timedelta
import hashlib,json,shutil,sqlite3,subprocess,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from verify_runtime import ROOT,free_port,run,server,wait_url
from verify_bootstrap_runtime import clean_env
from verify_review_runtime import clone,isolated_app,checked_workspace,NAMES
from verify_shared_server_plans_runtime import actor
from verify_usage_registration_runtime import serve
from verify_administration_demotion_runtime import state


def setup_extra(workspace):
    app=isolated_app(workspace,'development');private=json.loads((workspace/'private-login.json').read_text(encoding='utf-8'))
    head,post=actor(app,NAMES[0],private['password'])
    for i in [1,3,4]:post(f'management/members/applications/{private["accounts"][i]["account_id"]}/review',dict(decision='approved',expected_version=1,reason=''))
    servers=[post('management/servers',dict(name=name,description='3.3明确虚构，不连接AutoDL'))['server'] for name in ['虚构3.3交接服务器','虚构3.3其他服务器']]
    sid=servers[0]['id'];_,own=actor(app,NAMES[1],private['password']);records={}
    for label,write in [('head',post),('target',own)]:
        ended=write(f'servers/{sid}/registrations',dict(estimate_kind='unknown',expected_end_at=None))['registration'];write(f'registrations/{ended["id"]}/end',{})
        closed=write(f'servers/{sid}/registrations',dict(estimate_kind='unknown',expected_end_at=None))['registration'];records[label]={'self':ended,'server_disabled':closed}
    post(f'management/servers/{sid}/disable',dict(expected_version=1));post(f'management/servers/{sid}/enable',dict(expected_version=2))
    for label,write in [('head',post),('target',own)]:records[label]['open']=write(f'servers/{sid}/registrations',dict(estimate_kind='unknown',expected_end_at=None))['registration']
    (workspace/'transfer-targets.json').write_text(json.dumps(dict(accounts=private['accounts'],servers=servers,records=records),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('3.3新虚构前置：真实注册/申请、CLI唯一head、审核/清单/双方三类登记；尚未任命或交接。')


def prepare(workspace,output):
    clone(workspace,output)
    run([sys.executable,str(Path(__file__).resolve()),'--setup-extra','--workspace',str(workspace)],workspace,clean_env(),output,'transfer-extra-apis')


def verify(output):
    output.mkdir(parents=True,exist_ok=False);results=[]
    for mode in ['demo','development']:
        local=output/mode;local.mkdir()
        with TemporaryDirectory(prefix='review-isolated-transfer-',dir=ROOT/'.analysis') as temporary:
            workspace=Path(temporary)/'review-isolated-app';prepare(workspace,local)
            env=clean_env();port=free_port();command=[sys.executable,str(Path(__file__).resolve()),'--serve','--workspace',str(workspace),'--mode',mode,'--port',str(port)]
            before=state(workspace);edge=[shutil.which('node'),str(ROOT/'scripts/verify_head_transfer_edge.mjs')]
            for restarting in [False,True]:
                if restarting:after=state(workspace)
                with server(command,workspace,env,local/('restart.log' if restarting else 'normal.log')):
                    base=f'http://127.0.0.1:{port}';wait_url(base+'/api/system/status')
                    def browser_round(url):
                        run(edge+[url,str(local/'edge'),str(workspace),sys.executable]+(['--restart'] if restarting else []),ROOT,env,local,'edge-restart' if restarting else 'edge')
                    if mode=='development':
                        vite_port=free_port();env['BACKEND_PORT']=str(port)
                        with server([shutil.which('npm.cmd'),'--prefix','frontend','run','dev','--','--port',str(vite_port)],ROOT,env,local/('vite-restart.log' if restarting else 'vite.log')):
                            base=f'http://127.0.0.1:{vite_port}';wait_url(base);browser_round(base)
                    else:browser_round(base)
                if restarting:assert state(workspace)==after
            results.append(dict(mode=mode,before=before,after=after,restart_persistent=True,edge=json.loads((local/'edge/results.json').read_text(encoding='utf-8'))))
    result=dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),baseline=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),python=sys.version,sqlite=sqlite3.sqlite_version,
        locks={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ['uv.lock','frontend/package-lock.json']},modes=results,real_mail_attempts=0,personal_database_used=False,human_acceptance=None,independent_review=None)
    (output/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('3.3两模式真实交接/归属周期/原会话/旧响应及焦点、最新head同库重启通过。')


if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8');p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path);p.add_argument('--workspace',type=Path);p.add_argument('--setup-extra',action='store_true');p.add_argument('--serve',action='store_true')
    p.add_argument('--mode',choices=['demo','development'],default='demo');p.add_argument('--port',type=int);p.add_argument('--snapshot-output',type=Path)
    a=p.parse_args()
    if a.setup_extra:setup_extra(checked_workspace(a.workspace))
    elif a.serve:serve(checked_workspace(a.workspace),a.mode,a.port)
    elif a.snapshot_output:a.snapshot_output.write_text(json.dumps(state(checked_workspace(a.workspace)),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    elif a.output:verify(a.output.resolve())
    else:p.error('指定新输出或隔离worker参数')

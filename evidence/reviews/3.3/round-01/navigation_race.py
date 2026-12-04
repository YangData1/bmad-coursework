"""Run independent race probes sequentially in new fictional databases only."""
import sys, json, shutil
from pathlib import Path
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'scripts'))
from verify_runtime import free_port,run,server,wait_url
from verify_bootstrap_runtime import clean_env
from verify_head_transfer_runtime import prepare,state
OUT=Path(__file__).resolve().parent/'navigation-race-01'
def main():
    OUT.mkdir(exist_ok=False);results=[]
    for mode in ['demo','development']:
        for kind in ['demoted','revoked']:
            local=OUT/(mode+'-'+kind);local.mkdir()
            with TemporaryDirectory(prefix='review-isolated-33-independent-',dir=ROOT/'.analysis') as directory:
                workspace=Path(directory)/'review-isolated-app';prepare(workspace,local)
                before=state(workspace);env=clean_env();port=free_port()
                command=[sys.executable,str(ROOT/'scripts/verify_head_transfer_runtime.py'),'--serve','--workspace',str(workspace),'--mode',mode,'--port',str(port)]
                def browser(base):
                    run([shutil.which('node'),str(Path(__file__).with_name('navigation-race-edge.mjs')),base,str(local/'edge'),str(workspace),kind],ROOT,env,local,'edge')
                with server(command,workspace,env,local/'server.log'):
                    base=f'http://127.0.0.1:{port}';wait_url(base+'/api/system/status')
                    if mode=='development':
                        vp=free_port();env['BACKEND_PORT']=str(port);base=f'http://127.0.0.1:{vp}'
                        with server([shutil.which('npm.cmd'),'--prefix','frontend','run','dev','--','--port',str(vp)],ROOT,env,local/'vite.log'):
                            wait_url(base);browser(base)
                    else:browser(base)
                after=state(workspace)
                assert after['registrations']==before['registrations'] and after['profiles']==before['profiles'] and after['servers']==before['servers']
                assert len(after['head'])==1 and after['head'][0]['account_id']==2 and after['head'][0]['version']==2
                assert after['accounts'][0]['management_role']=='member'
                assert after['accounts'][0]['membership_status']==('revoked' if kind=='revoked' else 'active')
                (local/'third-connection.json').write_text(json.dumps(dict(before=before,after=after),ensure_ascii=False,indent=2),encoding='utf-8')
                results.append(dict(mode=mode,kind=kind,third_connection_checked=True,**json.loads((local/'edge/results.json').read_text(encoding='utf-8'))))
    (OUT/'results.json').write_text(json.dumps(dict(passed=True,scenarios=results,real_mail_attempts=0),ensure_ascii=False,indent=2),encoding='utf-8')
    print('Four independent navigation race scenarios passed, including demotion-only member continuation.')
if __name__=='__main__':main()

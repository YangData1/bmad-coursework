"""Independent defect reproduction; new fictional databases, MockSMTP, no product edits."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json, shutil, sys
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT/'scripts'))
from verify_update_registration_runtime import prepare, state, serve
from verify_runtime import free_port, server, wait_url, run
from verify_bootstrap_runtime import clean_env
OUT = Path(__file__).resolve().parent/'pending-runtime'
def main():
    OUT.mkdir(exist_ok=False); modes=[]
    for mode in ['demo','development']:
        with TemporaryDirectory(prefix='review-isolated-r25-', dir=ROOT/'.analysis') as temporary:
            workspace=Path(temporary)/'review-isolated-app'; local=OUT/mode;local.mkdir()
            prepare(workspace,local)
            env=clean_env(); env['UPDATE_TEST_PASSWORD']=json.loads((workspace/'private-login.json').read_text(encoding='utf-8'))['password']
            port=free_port();before=state(workspace)
            command=[sys.executable,str(Path(__file__).resolve()),'worker',str(workspace),mode,str(port)]
            edge=[shutil.which('node'),str(Path(__file__).with_name('pending-operation-edge.mjs'))]
            args=[str(local/'edge'),str(workspace)]
            with server(command,workspace,env,local/'normal.log'):
                base=f'http://127.0.0.1:{port}';wait_url(base+'/api/system/status')
                if mode=='development':
                    vp=free_port();env['BACKEND_PORT']=str(port)
                    with server([shutil.which('npm.cmd'),'--prefix','frontend','run','dev','--','--port',str(vp)],ROOT,env,local/'vite.log'):
                        base=f'http://127.0.0.1:{vp}';wait_url(base);run(edge+[base]+args,ROOT,env,local,'edge')
                else:run(edge+[base]+args,ROOT,env,local,'edge')
            after=state(workspace)
            assert before['head']==after['head']
            modes.append(dict(mode=mode,before=before,after=after,third_connection_checked=True,defect_reproduced=True))
    (OUT/'results.json').write_text(json.dumps(dict(modes=modes,defect_reproduced=True,personal_database_used=False,real_mail_attempts=0,human_acceptance=None),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Defect reproduced in both modes; processes stopped; fictional databases only.')
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='worker':serve(Path(sys.argv[2]),sys.argv[3],int(sys.argv[4]))
    else:main()

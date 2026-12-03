"""Independent browser reproducer; new isolated databases and explicit MockSMTP only."""
from pathlib import Path
import sys
import json
import shutil
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'scripts'))
from verify_update_registration_runtime import prepare
from verify_runtime import free_port,run,server,wait_url
from verify_bootstrap_runtime import clean_env

def main():
    output=Path(__file__).resolve().parent/'pending-edge-01'
    output.mkdir(exist_ok=False)
    for mode in ['demo','development']:
        local=output/mode;local.mkdir()
        with TemporaryDirectory(prefix='review-isolated-independent-25-',dir=ROOT/'.analysis') as temporary:
            workspace=Path(temporary)/'review-isolated-app'
            prepare(workspace,local)
            env=clean_env();env['UPDATE_TEST_PASSWORD']=json.loads((workspace/'private-login.json').read_text(encoding='utf-8'))['password']
            port=free_port()
            command=[sys.executable,str(ROOT/'scripts/verify_update_registration_runtime.py'),'--serve','--workspace',str(workspace),'--mode',mode,'--port',str(port)]
            edge=[shutil.which('node'),str(Path(__file__).resolve().parent/'pending-target-edge.mjs')]
            with server(command,workspace,env,local/'normal.log'):
                base=f'http://127.0.0.1:{port}';wait_url(base+'/api/system/status')
                if mode=='development':
                    vite_port=free_port();env['BACKEND_PORT']=str(port)
                    with server([shutil.which('npm.cmd'),'--prefix','frontend','run','dev','--','--port',str(vite_port)],ROOT,env,local/'vite.log'):
                        base=f'http://127.0.0.1:{vite_port}';wait_url(base)
                        run(edge+[base,str(local),str(workspace)],ROOT,env,local,'probe')
                else:run(edge+[base,str(local),str(workspace)],ROOT,env,local,'probe')
    print('Independent Edge probe completed in both modes; confirmed blocking while old response is held. This is a reproduced product defect, not a pass.')
if __name__=='__main__':main()

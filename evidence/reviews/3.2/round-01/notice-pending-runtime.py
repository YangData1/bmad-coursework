"""New fictitious libraries only; reproduce pending notice through real Edge."""
import json
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'scripts'))
from verify_administration_demotion_runtime import prepare
from verify_runtime import free_port, run, server, wait_url
from verify_bootstrap_runtime import clean_env
OUT = Path(__file__).resolve().parent/'notice-pending-edge-01'
OUT.mkdir(exist_ok=False)
for mode in ['demo','development']:
    local=OUT/mode;local.mkdir()
    with TemporaryDirectory(prefix='review-isolated-notice-pending-',dir=ROOT/'.analysis') as directory:
        workspace=Path(directory)/'review-isolated-app';prepare(workspace,local)
        env=clean_env();port=free_port()
        command=[sys.executable,str(ROOT/'scripts/verify_administration_demotion_runtime.py'),'--serve','--workspace',str(workspace),'--mode',mode,'--port',str(port)]
        def browser(base):
            run([shutil.which('node'),str(Path(__file__).with_name('notice-pending-edge.mjs')),base,str(local),str(workspace)],ROOT,env,local,'probe')
        with server(command,workspace,env,local/'normal.log'):
            base=f'http://127.0.0.1:{port}';wait_url(base+'/api/system/status')
            if mode=='development':
                vp=free_port();env['BACKEND_PORT']=str(port)
                with server([shutil.which('npm.cmd'),'--prefix','frontend','run','dev','--','--port',str(vp)],ROOT,env,local/'vite.log'):
                    wait_url(f'http://127.0.0.1:{vp}');browser(f'http://127.0.0.1:{vp}')
            else:browser(base)
print('Both modes reproduced the pending acknowledgement defect; no product code modified.')

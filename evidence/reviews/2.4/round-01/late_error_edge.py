"""Independent browser reproducer using only a new fictional clone."""
from pathlib import Path
import sys
import json
import shutil
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'scripts'))
from verify_end_registration_runtime import prepare, state
from verify_bootstrap_runtime import clean_env
from verify_runtime import server,wait_url,free_port,run
OUT=Path(__file__).resolve().parent/'late-error-edge-01'
OUT.mkdir(exist_ok=False)
with TemporaryDirectory(prefix='review-isolated-end-independent-',dir=ROOT/'.analysis') as temporary:
    workspace=Path(temporary)/'review-isolated-app'
    prepare(workspace,OUT)
    env=clean_env()
    env['END_TEST_PASSWORD']=json.loads((workspace/'private-login.json').read_text(encoding='utf-8'))['password']
    port=free_port()
    command=[sys.executable,'scripts/verify_end_registration_runtime.py','--serve','--workspace',str(workspace),'--mode','demo','--port',str(port)]
    command[1]=str(ROOT/command[1])
    with server(command,workspace,env,OUT/'normal.log'):
        base=f'http://127.0.0.1:{port}';wait_url(base+'/api/system/status')
        run([shutil.which('node'),str(Path(__file__).with_name('late-error-edge.mjs')),base,str(OUT/'edge'),str(workspace)],ROOT,env,OUT,'edge')
        (OUT/'third-connection.json').write_text(json.dumps(state(workspace),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Independent Edge late-error reproduction complete; fictional clone removed, services stopped.')

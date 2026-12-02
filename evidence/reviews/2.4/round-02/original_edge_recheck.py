"""Rerun original browser trigger in a new fictional clone, preserving first-review files."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys,json,shutil
ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent/'original-edge-01'
sys.path.insert(0,str(ROOT/'scripts'))
from verify_end_registration_runtime import prepare,state
from verify_bootstrap_runtime import clean_env
from verify_runtime import server,wait_url,free_port,run
OUT.mkdir(exist_ok=False)
with TemporaryDirectory(prefix='review-isolated-end-original-recheck-',dir=ROOT/'.analysis') as temporary:
    workspace=Path(temporary)/'review-isolated-app';prepare(workspace,OUT)
    env=clean_env();env['END_TEST_PASSWORD']=json.loads((workspace/'private-login.json').read_text(encoding='utf-8'))['password']
    port=free_port();cmd=[sys.executable,str(ROOT/'scripts/verify_end_registration_runtime.py'),'--serve','--workspace',str(workspace),'--mode','demo','--port',str(port)]
    with server(cmd,workspace,env,OUT/'normal.log'):
        base=f'http://127.0.0.1:{port}';wait_url(base+'/api/system/status')
        try:run([shutil.which('node'),str(Path(__file__).with_name('original-edge-recheck.mjs')),base,str(OUT/'edge'),str(workspace)],ROOT,env,OUT,'edge')
        finally:(OUT/'third-connection.json').write_text(json.dumps(state(workspace),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Original browser trigger rechecked; historical evidence untouched; isolated services stopped.')

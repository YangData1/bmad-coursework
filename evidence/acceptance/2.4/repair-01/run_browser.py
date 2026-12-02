"""R24-01：原脚本修前复现/新增矩阵两模式复测，仅新虚构副本。"""
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime, timezone, timedelta
import argparse
import hashlib
import json
import shutil
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'scripts'))
from verify_end_registration_runtime import prepare, state
from verify_bootstrap_runtime import clean_env
from verify_runtime import server, wait_url, free_port, run

p=argparse.ArgumentParser()
p.add_argument('--output',type=Path,required=True)
p.add_argument('--original-repro',action='store_true')
a=p.parse_args(); out=a.output.resolve(); out.mkdir(exist_ok=False,parents=True)
results=[]
for mode in (['demo'] if a.original_repro else ['demo','development']):
    local=out/mode;local.mkdir()
    with TemporaryDirectory(prefix='review-isolated-end-repair-',dir=ROOT/'.analysis') as temporary:
        workspace=Path(temporary)/'review-isolated-app';prepare(workspace,local)
        env=clean_env()
        # npm运行时也使用调用者传入的新空配置。
        env['END_TEST_PASSWORD']=json.loads((workspace/'private-login.json').read_text(encoding='utf-8'))['password']
        port=free_port()
        command=[sys.executable,str(ROOT/'scripts/verify_end_registration_runtime.py'),'--serve','--workspace',str(workspace),'--mode',mode,'--port',str(port)]
        script=ROOT/('evidence/reviews/2.4/round-01/late-error-edge.mjs' if a.original_repro else 'scripts/verify_end_registration_late_error_edge.mjs')
        before=state(workspace)
        snapshot={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ['frontend/src/usage-registrations.js','frontend/dist/index.html']}
        with server(command,workspace,env,local/'normal.log'):
            base=f'http://127.0.0.1:{port}';wait_url(base+'/api/system/status')
            args=[str(local/'edge'),str(workspace)]
            try:
                if mode=='development':
                    vite_port=free_port();env['BACKEND_PORT']=str(port)
                    with server([shutil.which('npm.cmd'),'--prefix','frontend','run','dev','--','--port',str(vite_port)],ROOT,env,local/'vite.log'):
                        vite=f'http://127.0.0.1:{vite_port}';wait_url(vite)
                        run([shutil.which('node'),str(script),vite]+args,ROOT,env,local,'edge')
                else:run([shutil.which('node'),str(script),base]+args,ROOT,env,local,'edge')
            finally:
                after=state(workspace)
                (local/'third-connection.json').write_text(json.dumps(after,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        assert before['head']==after['head']
        result=json.loads((local/'edge/result.json').read_text(encoding='utf-8'))
        if not a.original_repro:
            assert result['passed']
            by_id={r['id']:r for r in after['registrations']}
            for item in result['checks']:
                assert by_id[item['rid']]['end_kind']=='self'
                if item.get('nid') is not None:
                    assert by_id[item['nid']]['end_kind']=='self' and by_id[item['nid']]['version']==2
        results.append(dict(mode=mode,before=before,after=after,source_build=snapshot,result=result))
(out/'results.json').write_text(json.dumps(dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
    original_reproduction=a.original_repro,modes=results,personal_database_used=False,real_mail_attempts=0,autodl_operations=0,
    human_acceptance=None,review_issue_closed=False),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('原脚本缺陷复现完成（非产品通过）' if a.original_repro else '修复后晚异常矩阵两模式通过（不关闭评审问题）')

"""R31-01真实页面焦点：新虚构库，顺序demo/development，保持原首评探针只读。"""
import argparse
from datetime import datetime,timezone,timedelta
import json,shutil,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from verify_runtime import ROOT,free_port,run,server,wait_url
from verify_bootstrap_runtime import clean_env
from verify_administration_runtime import prepare


def main():
    sys.stdout.reconfigure(encoding='utf-8');p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',required=True,type=Path)
    p.add_argument('--probe',type=Path,default=ROOT/'scripts/verify_administration_focus_edge.mjs')
    a=p.parse_args();output=a.output.resolve();output.mkdir(parents=True,exist_ok=False);results=[]
    for mode in ['demo','development']:
        local=output/mode;local.mkdir()
        with TemporaryDirectory(prefix='review-isolated-r31-focus-',dir=ROOT/'.analysis') as temporary:
            workspace=Path(temporary)/'review-isolated-app';prepare(workspace,local)
            env=clean_env();port=free_port()
            command=[sys.executable,str(ROOT/'scripts/verify_administration_runtime.py'),'--serve','--workspace',str(workspace),'--mode',mode,'--port',str(port)]
            probe=[shutil.which('node'),str(a.probe.resolve())]
            with server(command,workspace,env,local/'normal.log'):
                base=f'http://127.0.0.1:{port}';wait_url(base+'/api/system/status')
                if mode=='development':
                    vite_port=free_port();env['BACKEND_PORT']=str(port);base=f'http://127.0.0.1:{vite_port}'
                    with server([shutil.which('npm.cmd'),'--prefix','frontend','run','dev','--','--port',str(vite_port)],ROOT,env,local/'vite.log'):
                        wait_url(base);run(probe+[base,str(workspace),str(local/'edge')],ROOT,env,local,'focus-edge')
                else:run(probe+[base,str(workspace),str(local/'edge')],ROOT,env,local,'focus-edge')
            value=json.loads((local/'edge/results.json').read_text(encoding='utf-8'));results.append(dict(mode=mode,**value))
    failures=[dict(mode=r['mode'],scenario=c['scenario']) for r in results for c in r['checks'] if c.get('focus_stolen') or c.get('passed') is False]
    (output/'results.json').write_text(json.dumps(dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),passed=not failures,
        probe=str(a.probe),modes=results,failures=failures,human_acceptance=None,independent_issue_closure=False),ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps(dict(passed=not failures,failures=failures,checks=sum(len(r['checks']) for r in results)),ensure_ascii=False))
    raise SystemExit(1 if failures else 0)


if __name__=='__main__':main()

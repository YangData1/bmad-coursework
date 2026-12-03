"""R26-01两模式真实DOM焦点检查；原复现与修后有效断言均留独立证据。"""
import argparse
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from verify_runtime import ROOT,free_port,run,server,wait_url
from verify_bootstrap_runtime import clean_env
from verify_server_correction_runtime import prepare,state


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--original',action='store_true');a=p.parse_args();output=a.output.resolve();output.mkdir(parents=True,exist_ok=False)
    results=[]
    for mode in ['demo','development']:
        local=output/mode;local.mkdir()
        with TemporaryDirectory(prefix='review-isolated-focus-repair-',dir=ROOT/'.analysis') as temporary:
            workspace=Path(temporary)/'review-isolated-app';prepare(workspace,local);before=state(workspace)
            env=clean_env();port=free_port();base=f'http://127.0.0.1:{port}'
            command=[sys.executable,str(ROOT/'scripts/verify_server_correction_runtime.py'),'--serve','--workspace',str(workspace),'--mode',mode,'--port',str(port)]
            script='evidence/reviews/2.6/round-01/focus-editable.mjs' if a.original else 'scripts/verify_server_correction_focus_edge.mjs'
            args=[str(local/'edge'),str(workspace)]
            with server(command,workspace,env,local/'normal.log'):
                wait_url(base+'/api/system/status')
                if mode=='development':
                    vite_port=free_port();env['BACKEND_PORT']=str(port)
                    with server([shutil.which('npm.cmd'),'--prefix','frontend','run','dev','--','--port',str(vite_port)],ROOT,env,local/'vite.log'):
                        vite=f'http://127.0.0.1:{vite_port}';wait_url(vite);run([shutil.which('node'),script,vite]+args,ROOT,env,local,'edge')
                else:run([shutil.which('node'),script,base]+args,ROOT,env,local,'edge')
            after=state(workspace);assert after['registrations']==before['registrations'] and after['head']==before['head']
            results.append(dict(mode=mode,before=before,after=after,edge=json.loads((local/'edge/result.json').read_text(encoding='utf-8'))))
    (output/'results.json').write_text(json.dumps(dict(original_reproduction=a.original,modes=results,independent_review=False,human_acceptance=None,real_mail_attempts=0,autodl_operations=0),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('原独立脚本两模式复现焦点缺陷，退出0代表观察完成。' if a.original else 'R26-01两模式DOM焦点、键盘及数据/busy保护通过。')


if __name__=='__main__':main()

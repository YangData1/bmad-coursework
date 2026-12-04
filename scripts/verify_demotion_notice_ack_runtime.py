"""R32-01：新虚构副本，两模式真实Edge；原探针修前复现或修后矩阵。"""
import argparse,json,shutil,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from verify_runtime import ROOT,free_port,run,server,wait_url
from verify_bootstrap_runtime import clean_env
from verify_administration_demotion_runtime import prepare,state


def main():
    sys.stdout.reconfigure(encoding='utf-8');p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',required=True,type=Path)
    p.add_argument('--probe',type=Path,default=ROOT/'scripts/verify_demotion_notice_ack_edge.mjs')
    a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);results=[]
    for mode in ['demo','development']:
        local=out/mode;local.mkdir()
        with TemporaryDirectory(prefix='review-isolated-notice-ack-fix-',dir=ROOT/'.analysis') as directory:
            workspace=Path(directory)/'review-isolated-app';prepare(workspace,local);before=state(workspace)
            env=clean_env();port=free_port()
            cmd=[sys.executable,str(ROOT/'scripts/verify_administration_demotion_runtime.py'),'--serve','--workspace',str(workspace),'--mode',mode,'--port',str(port)]
            def browser(base):run([shutil.which('node'),str(a.probe.resolve()),base,str(local),str(workspace)],ROOT,env,local,'edge')
            with server(cmd,workspace,env,local/'normal.log'):
                base=f'http://127.0.0.1:{port}';wait_url(base+'/api/system/status')
                if mode=='development':
                    vp=free_port();env['BACKEND_PORT']=str(port);base=f'http://127.0.0.1:{vp}'
                    with server([shutil.which('npm.cmd'),'--prefix','frontend','run','dev','--','--port',str(vp)],ROOT,env,local/'vite.log'):
                        wait_url(base);browser(base)
                else:browser(base)
            after=state(workspace)
            for key in ['profiles','applications','head','servers','registrations']:assert after[key]==before[key],key
            result=json.loads((local/'results.json').read_text(encoding='utf-8'))
            results.append(dict(mode=mode,**result,head_and_business_unchanged=True))
    (out/'results.json').write_text(json.dumps(dict(modes=results,probe=str(a.probe),personal_database_used=False,real_mail_attempts=0,human_acceptance=None,independent_issue_closure=False),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(modes=len(results),checks=sum(len(r.get('checks',[])) for r in results),reproduced=all(r.get('reproduced') for r in results)),ensure_ascii=False))


if __name__=='__main__':main()

"""3.3最终版额外实际后退/前进及共享晚响应；顺序两模式，新虚构API前置。"""
import argparse,json,shutil,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from verify_runtime import ROOT,free_port,run,server,wait_url
from verify_bootstrap_runtime import clean_env
from verify_head_transfer_runtime import prepare,state


def main():
    sys.stdout.reconfigure(encoding='utf-8');p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    output=a.output.resolve();output.mkdir(parents=True,exist_ok=False);results=[]
    for mode in ['demo','development']:
        local=output/mode;local.mkdir()
        with TemporaryDirectory(prefix='review-isolated-transfer-back-',dir=ROOT/'.analysis') as temporary:
            workspace=Path(temporary)/'review-isolated-app';prepare(workspace,local);env=clean_env();port=free_port()
            command=[sys.executable,str(ROOT/'scripts/verify_head_transfer_runtime.py'),'--serve','--workspace',str(workspace),'--mode',mode,'--port',str(port)]
            before=state(workspace)
            def browser(base):run([shutil.which('node'),str(ROOT/'scripts/verify_head_transfer_back_edge.mjs'),base,str(local/'edge'),str(workspace)],ROOT,env,local,'edge')
            with server(command,workspace,env,local/'normal.log'):
                base=f'http://127.0.0.1:{port}';wait_url(base+'/api/system/status')
                if mode=='development':
                    vp=free_port();env['BACKEND_PORT']=str(port);base=f'http://127.0.0.1:{vp}'
                    with server([shutil.which('npm.cmd'),'--prefix','frontend','run','dev','--','--port',str(vp)],ROOT,env,local/'vite.log'):
                        wait_url(base);browser(base)
                else:browser(base)
            after=state(workspace);assert before['registrations']==after['registrations'] and before['servers']==after['servers'] and before['profiles']==after['profiles']
            assert len(after['head'])==1 and after['head'][0]['account_id']==2 and after['accounts'][0]['membership_status']=='revoked'
            results.append(dict(mode=mode,business_records_unchanged=True,**json.loads((local/'edge/results.json').read_text(encoding='utf-8'))))
    (output/'results.json').write_text(json.dumps(dict(passed=True,modes=results,human_acceptance=None,real_mail_attempts=0),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('两模式真实history后退/前进、交接降级撤销后的共享晚响应/焦点/no-store/空持久存储通过。')


if __name__=='__main__':main()

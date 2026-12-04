"""只读预检新人工副本：版本、初始身份、真实终态和Edge入口；不任命、不代填人工。"""
import argparse
import json,shutil,subprocess,sys
from pathlib import Path
from head_transfer_manual import workspace,own_process,fingerprint
from verify_head_transfer_runtime import state
from verify_bootstrap_runtime import clean_env
from verify_runtime import ROOT,flags


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    output=a.output.resolve();output.mkdir(parents=True,exist_ok=False)
    path=workspace();process=own_process(path)
    if not process:raise RuntimeError('先启动已核对的3.3人工副本')
    before=state(path)
    assert before['accounts'][1]['management_role']=='member' and len(before['head'])==1
    command=[shutil.which('node'),'scripts/verify_head_transfer_edge.mjs',f'http://127.0.0.1:{process["port"]}',str(output/'edge'),str(path),sys.executable,'--preflight']
    with (output/'command.log').open('w',encoding='utf-8') as stream:r=subprocess.run(command,cwd=ROOT,env=clean_env(),stdout=stream,stderr=subprocess.STDOUT,**flags())
    assert r.returncode==0,'详见独立command.log'
    assert state(path)==before
    (output/'results.json').write_text(json.dumps(dict(passed=True,workspace=str(path),business_unchanged=True,unappointed=True,
        fingerprints={folder:fingerprint(path,folder) for folder in ['backend/app','backend/migrations','frontend/dist']},
        human_checks=[],human_acceptance=None,real_mail_attempts=0),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('人工副本机器预检通过，版本一致，仍未任命/交接、乙待审、双方三类登记保持；本人检查结果空。')


if __name__=='__main__':main()

"""2.4人工验收前只读核对：复验指纹、既有虚构副本及限定进程，不读口令。"""
from datetime import datetime, timezone, timedelta
from pathlib import Path
import hashlib
import json
import socket
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'scripts'))
import end_registration_manual as manual
from verify_usage_registration_runtime import state

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads((ROOT/path).read_text(encoding='utf-8'))
def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT,text=True).strip()

def main():
    final=read('evidence/reviews/2.4/round-02/final-state.json')
    manifest=read('evidence/acceptance/2.4/repair-01/delivery/manifest.json')
    assert git('rev-parse','HEAD')==final['head']==manifest['baseline']
    assert git('branch','--show-current')==final['branch']=='main'
    index=Path(git('rev-parse','--git-path','index'))
    if not index.is_absolute():index=ROOT/index
    assert sha(index)==final['index_sha256'] and not git('diff','--cached','--name-only')
    verified={}
    for group in ['source_files','build_files','protected']:
        entries=manifest[group]
        assert all(sha(ROOT/e['path'])==e['sha256'] for e in entries),group
        assert all(e['matches'] for e in final['checks'][group]),'复验原结果不符：'+group
        verified[group]=len(entries)
    workspace=manual.workspace()  # 限定.analysis/review-isolated-*并逐文件比较app/迁移/dist。
    process=manual.own_process(workspace)
    assert process is None,'本故事副本已运行，请核对实际状态，不重复启动'
    business=state(workspace)
    assert len(business['servers'])==4 and all(s['enabled'] for s in business['servers'])
    assert len(business['accounts'])==5 and all(a['membership_status']=='active' for a in business['accounts'])
    assert len(business['head'])==1 and business['registrations']==[]
    with socket.socket() as probe:probe.bind(('127.0.0.1',8024))
    result=dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),head=final['head'],branch=final['branch'],
        review='evidence/reviews/2.4/round-02/report.md',review_result='R24-01由原评审复验关闭，无新增待修',
        review_report_sha256=sha(ROOT/'evidence/reviews/2.4/round-02/report.md'),
        review_final_state_sha256=sha(ROOT/'evidence/reviews/2.4/round-02/final-state.json'),
        source_build_manifest_sha256=sha(ROOT/'evidence/acceptance/2.4/repair-01/delivery/manifest.json'),
        verified=verified,index_sha256=sha(index),index_unchanged=True,workspace=str(workspace),reuse_existing_fictional_workspace=True,
        workspace_app_migrations_build_match=True,process=None,port=8024,port_bindable=True,business=business,
        private_login_file_read=False,personal_database_used=False,real_mail_attempts=0,autodl_operations=0,
        human_checks=[],human_acceptance=None,story_status='review',accepted_story_count=12,accepted_points=86)
    target=OUT/'preflight.json'
    if target.exists():raise RuntimeError('预检记录已存在，另存新轮，不能覆盖')
    target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(verified=verified,head=final['head'],workspace=str(workspace),reuse=True,registrations=0,
        accounts=5,servers=4,process=None,port_8024_available=True,human_checks=[]),ensure_ascii=False))

if __name__=='__main__':main()

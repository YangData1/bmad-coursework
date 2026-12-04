"""本人验收前版本/虚构前置准备；不代填本人结果、不读取个人凭据。"""
from pathlib import Path
from datetime import datetime,timezone,timedelta
import hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[4];OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'scripts'))
from verify_bootstrap_runtime import clean_env
from verify_runtime import flags
from administration_demotion_manual import LOCATION,workspace,own_process,fingerprint
from verify_administration_demotion_runtime import state
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def obj(p):return json.loads(p.read_text(encoding='utf-8'))
def write(name,value):(OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def command(label,args):
    path=OUT/(label+'.log');assert not path.exists()
    with path.open('w',encoding='utf-8') as f:r=subprocess.run(args,cwd=ROOT,env=clean_env(),stdout=f,stderr=subprocess.STDOUT,**flags())
    assert r.returncode==0,label

def main():
    assert not (OUT/'preparation.json').exists(),'保留已有会话，禁止覆盖'
    head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    branch=subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()
    assert head=='323820e704002d5b372215d0295cd0c61606a21c' and branch=='main'
    assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=ROOT,text=True).strip()
    review=ROOT/'evidence/reviews/3.2/round-02'
    findings=obj(review/'findings.json');assert not findings['new_findings']
    assert findings['findings'][0]['id']=='R32-01' and findings['findings'][0]['status']=='closed' and findings['findings'][0]['independently_closed']
    manifest=obj(ROOT/'evidence/reviews/3.2/fix-001/delivery/manifest.json')
    counts={}
    for key in ['source_files','build_files']:
        for e in manifest[key]:assert (ROOT/e['path']).stat().st_size==e['size'] and sha(ROOT/e['path'])==e['sha256'],e['path']
        counts[key]=len(manifest[key])
    review_fingerprints=obj(review/'build-01-command.json')['source_fingerprints']
    for name,digest in review_fingerprints.items():
        if name.startswith(('backend/app/','frontend/src/')):assert sha(ROOT/name)==digest,name
    index=Path(subprocess.check_output(['git','rev-parse','--git-path','index'],cwd=ROOT,text=True).strip());index=index if index.is_absolute() else ROOT/index
    assert sha(index)==manifest['git_index_sha256']
    protected={p.relative_to(ROOT).as_posix():sha(p) for folder in ['evidence/reviews/3.2/round-01','evidence/reviews/3.2/round-02','evidence/reviews/3.2/fix-001'] for p in (ROOT/folder).rglob('*') if p.is_file()}
    previous=None
    if LOCATION.exists():
        w=workspace(False);assert own_process(w) is None,'已有虚构服务运行，请先核对'
        previous=dict(workspace=str(w),database_sha256=sha(w/'instance/app.sqlite3'),source_and_build_match=all(fingerprint(ROOT,f)==fingerprint(w,f) for f in ['backend/app','backend/migrations','frontend/dist']))
    write('before.json',dict(head=head,branch=branch,git_index_sha256=sha(index),protected_review_files=protected,previous=previous,review_sources_and_build_matched=counts))
    command('prepare',[sys.executable,str(ROOT/'scripts/administration_demotion_manual.py'),'prepare'])
    w=workspace();assert previous is None or str(w)!=previous['workspace']
    before=state(w);database_before=sha(w/'instance/app.sqlite3')
    assert before['head']==[dict(slot=1,account_id=1,version=1)]
    assert all(a['membership_status']=='active' and a['management_role']=='member' and a['demotion_seq']==0 and a['auth_version']==1 for a in before['accounts'] if a['id'] in [2,4,5])
    assert next(a for a in before['applications'] if a['account_id']==3)['status']=='pending'
    targets=obj(w/'demotion-targets.json')
    assert targets['old']['id']!=targets['closed']['id']!=targets['current']['id']
    command('start',[sys.executable,str(ROOT/'scripts/administration_demotion_manual.py'),'start'])
    try:
        assert own_process(w)['port']==8032
        command('edge-preflight',['node',str(ROOT/'scripts/verify_administration_demotion_edge.mjs'),'http://127.0.0.1:8032',str(OUT/'edge'),str(w),sys.executable,'--preflight'])
        assert state(w)==before and sha(w/'instance/app.sqlite3')==database_before
    finally:command('stop',[sys.executable,str(ROOT/'scripts/administration_demotion_manual.py'),'stop'])
    assert own_process(w) is None
    if previous:assert sha(Path(previous['workspace'])/'instance/app.sqlite3')==previous['database_sha256']
    for name,digest in protected.items():assert sha(ROOT/name)==digest,name
    assert sha(index)==manifest['git_index_sha256']
    write('preparation.json',dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),head=head,branch=branch,
        review_report='evidence/reviews/3.2/round-02/report.md',independent_issue='R32-01 closed',review_sources_and_build_matched=counts,
        workspace=str(w),previous=previous,previous_database_unchanged=True,reason_for_new_copy='独立复验后采用新虚构副本和未使用的人工浏览器配置；旧副本同版本亦保留，不复用技术会话',
        source_and_build_match=True,database_before_sha256=database_before,preflight_changed_database=False,stopped=True,port=8032,state=before,
        targets=targets,git_index_sha256=sha(index),protected_review_files_unchanged=True,human_checks=[],human_acceptance=None,accepted_at=None,
        timing_tests='引用round-02/original-edge-01、ack-matrix-01和reset-pending-edge-01独立技术证据，不以本人普通点击冒充'))
    print(json.dumps(dict(prepared=True,source_files=counts['source_files'],build_files=counts['build_files'],workspace=str(w),old_copy_preserved=True,
        current_registration_id=targets['current']['id'],self_registration_id=targets['old']['id'],closed_registration_id=targets['closed']['id'],head_id=1,member_id=2,stopped=True,human_checks=0),ensure_ascii=True))

if __name__=='__main__':main()

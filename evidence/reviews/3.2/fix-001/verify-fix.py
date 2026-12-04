"""只读核对R32-01真实基线/增量/验证及旧证据保护；生成当前送审核对记录。"""
from pathlib import Path
from datetime import datetime,timezone,timedelta
import difflib,hashlib,json,re,subprocess,sys
ROOT=Path(__file__).resolve().parents[4];FIX=Path(__file__).resolve().parent;OUT=FIX/'delivery'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def obj(name):return json.loads((FIX/name).read_text(encoding='utf-8'))
def git(*a):return subprocess.check_output(['git','-c','core.quotepath=false',*a],cwd=ROOT,stderr=subprocess.PIPE)
def text(raw):return raw.decode('utf-8').replace('\r\n','\n').replace('\r','\n')
before=obj('before-state.json');manifest=obj('delivery/manifest.json')
assert git('rev-parse','HEAD').decode().strip()==before['head']==manifest['baseline']
assert git('branch','--show-current').decode().strip()==before['branch']=='main'
index=Path(git('rev-parse','--git-path','index').decode().strip());index=index if index.is_absolute() else ROOT/index
assert sha(index)==before['git_index_sha256']==manifest['git_index_sha256'] and not git('diff','--cached','--name-only').strip()
for name,digest in before['protected_files'].items():assert sha(ROOT/name)==digest,name
fix_sources={e['path'] for e in manifest['fix_sources']}
assert fix_sources=={'frontend/src/auth.js','frontend/tests/auth-notice-pending.test.js','scripts/run_demotion_notice_ack_check.py','scripts/capture_demotion_notice_ack_delivery.py','scripts/verify_demotion_notice_ack_runtime.py','scripts/verify_demotion_notice_ack_edge.mjs'}
for name,digest in before['source_fingerprints'].items():
    if name not in {e['path'] for e in manifest['fix_sources']+manifest['fix_documents']}:assert sha(ROOT/name)==digest,name
for e in manifest['source_files']+manifest['changes']+manifest['build_files']:
    assert (ROOT/e['path']).stat().st_size==e['size'] and sha(ROOT/e['path'])==e['sha256'],e['path']
for name,digest in manifest['patches'].items():assert sha(OUT/name)==digest,name
def patch(entries,fix=False):
    parts=[]
    for e in entries:
        name=e['path'];exists=name in before['source_fingerprints'] if fix else not e['new']
        if fix and exists:
            raw=(FIX/'before-source'/name).read_bytes();assert hashlib.sha256(raw).hexdigest()==before['source_fingerprints'][name];old=text(raw)
        else:old=text(git('show',before['head']+':'+name)) if exists else ''
        parts.append('diff --git a/'+name+' b/'+name+'\n')
        parts.extend(difflib.unified_diff(old.splitlines(keepends=True),text((ROOT/name).read_bytes()).splitlines(keepends=True),fromfile='a/'+name if exists else '/dev/null',tofile='b/'+name,n=3))
    return ''.join(parts)
sources=[e for e in manifest['changes'] if e['path'].startswith(('backend/','frontend/','scripts/'))];documents=[e for e in manifest['changes'] if e not in sources]
for name,entries,fix in [('source.patch',sources,False),('documents.patch',documents,False),('fix-only.patch',manifest['fix_sources'],True),('fix-documents.patch',manifest['fix_documents'],True)]:
    assert patch(entries,fix)==(OUT/name).read_text(encoding='utf-8'),name
assert Path(manifest['temp_complete_diff']).read_text(encoding='utf-8')==patch(sources)+patch(documents)
approval=json.loads((ROOT/'evidence/acceptance/3.2/spec-approval.json').read_text(encoding='utf-8'))
spec=(ROOT/approval['spec']).read_text(encoding='utf-8');assert hashlib.sha256(re.search(r'<frozen-after-approval[\s\S]*?</frozen-after-approval>',spec).group().encode()).hexdigest()==approval['frozen_block_sha256']
assert "status: 'in-review'" in spec
status=(ROOT/'_bmad-output/implementation-artifacts/sprint-status.yaml').read_text(encoding='utf-8')
assert '3-2-降级管理员并立即收回管理权-保留成员能力: review' in status and '3-3-向现有有效管理员移交唯一主管理员职责: backlog' in status
commands={}
for label,code in [('before-model-01',0),('before-edge-01',0),('before-tests-01',1),('followup-context-red-01',1),('frontend-final-02',0),('build-final-02',0),('ack-edge-final-02',0),('runtime-final-02',0),('password-regression-01',0),('manual-prepare-01',0),('manual-start-01',0),('manual-stop-01',0)]:
    v=obj(label+'-command.json');assert v['returncode']==code,label
    commands[label]={k:v[k] for k in ['command','started_at','ended_at','returncode','baseline']}
for label in ['frontend-final-02','build-final-02','ack-edge-final-02','runtime-final-02','password-regression-01']:
    v=obj(label+'-command.json')
    for name,digest in v['source_fingerprints'].items():
        if name.startswith(('backend/app/','frontend/src/','frontend/tests/','scripts/verify_demotion_notice_ack')):assert sha(ROOT/name)==digest,(label,name)
assert 'pass 583' in (FIX/'frontend-final-02.log').read_text(encoding='utf-8')
assert 'pass 0' in (FIX/'before-tests-01.log').read_text(encoding='utf-8') and 'fail 10' in (FIX/'before-tests-01.log').read_text(encoding='utf-8')
red=(FIX/'followup-context-red-01.log').read_text(encoding='utf-8');assert 'pass 10' in red and 'fail 1' in red
edge=obj('ack-edge-final-02/results.json');assert len(edge['modes'])==2 and all(m['passed'] and len(m['checks'])==9 and all(c['passed'] for c in m['checks']) for m in edge['modes'])
runtime=obj('runtime-final-02/results.json');assert len(runtime['modes'])==2 and all(m['restart_persistent'] and m['edge']['passed'] and len(m['edge']['checks'])==16 for m in runtime['modes'])
password=obj('password-regression-01/results.json');assert len(password['modes'])==2
assert '999 passed' in (ROOT/'evidence/reviews/3.2/round-01/backend-all-01.log').read_text(encoding='utf-8')
manual=obj('manual-preflight-01/result.json');assert manual['passed'] and manual['stopped'] and manual['source_and_build_match'] and not manual['preflight_changed_database'] and manual['human_checks']==[]
sys.path.insert(0,str(ROOT/'scripts'))
from administration_demotion_manual import workspace,own_process,fingerprint
w=workspace();assert own_process(w) is None and all(fingerprint(ROOT,f)==fingerprint(w,f) for f in ['backend/app','backend/migrations','frontend/dist'])
check=subprocess.run(['git','-c','core.whitespace=cr-at-eol','diff','--check'],cwd=ROOT,capture_output=True,text=True,encoding='utf-8',errors='replace');assert check.returncode==0,check.stdout
findings=json.loads((ROOT/'evidence/reviews/3.2/round-01/findings.json').read_text(encoding='utf-8'));assert findings['findings'][0]['status']=='open' and findings['verdict']=='需修改'
result=dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),passed=True,baseline=before['head'],branch=before['branch'],
    issue='R32-01',issue_status='open，开发修复自检通过待原评审独立复验',independently_closed=False,first_review_preserved=True,
    protected_files=len(before['protected_files']),protected_unchanged=True,index_unchanged=True,index_sha256=sha(index),staged_files=[],frozen_intent_unchanged=True,
    complete_story_source_files=len(sources),fix_source_files=len(fix_sources),fix_document_files=len(manifest['fix_documents']),all_four_patches_rebuilt=True,
    frontend_actual_passed=583,frontend_new_tests=11,backend_executed_this_fix=False,backend_reused_independent_run=999,git_tests_unexecuted=6,
    original_development_counts_preserved='995全套+64专项去重999，999最终仅收集；首评另实际999全量',
    before_model_and_two_modes_reproduced=True,before_new_tests_failed=10,intermediate_red='10通过/1失败；自己的补核实防双击边界',
    actual_edge_modes=2,ack_edge_checks_per_mode=9,original_demotion_checks_per_mode=16,original_restart_modes=2,password_reset_regression_modes=2,
    manual_stopped=True,manual_current_source_and_build=True,human_checks=0,human_checks_total=15,human_acceptance=None,
    story='review',spec='in-review',next_story='backlog',accepted_stories=18,accepted_points=136,
    experiment_observation_deadline='2026-12-07T19:56:03+08:00',diff_check_exit=check.returncode,commands=commands,
    source_patch_sha256=sha(OUT/'source.patch'),documents_patch_sha256=sha(OUT/'documents.patch'),fix_patch_sha256=sha(OUT/'fix-only.patch'))
(FIX/'final-checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k!='commands'},ensure_ascii=False))

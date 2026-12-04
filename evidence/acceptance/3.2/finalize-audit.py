"""交付只读核对：真实基线、完整差异、原字节/既有排除与停服；无Git写入。"""
from pathlib import Path
from datetime import datetime,timezone,timedelta
import difflib,hashlib,json,re,subprocess,sys

ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'evidence/acceptance/3.2'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args):return subprocess.check_output(['git','-c','core.quotepath=false',*args],cwd=ROOT,stderr=subprocess.PIPE)
def text(raw):return raw.decode('utf-8').replace('\r\n','\n').replace('\r','\n')
before=json.loads((OUT/'before-state.json').read_text(encoding='utf-8'))
manifest=json.loads((OUT/'delivery/manifest.json').read_text(encoding='utf-8'))
assert git('rev-parse','HEAD').decode().strip()==before['baseline_commit']==manifest['baseline']
assert git('branch','--show-current').decode().strip()=='main'
index=Path(git('rev-parse','--git-path','index').decode().strip());index=index if index.is_absolute() else ROOT/index
assert sha(index)==before['index_sha256']==manifest['git_index_sha256']
assert not git('diff','--cached','--name-only').strip()
for name,digest in (before['protected_files']|before['existing_untracked_sha256']).items():assert sha(ROOT/name)==digest,name
for item in manifest['source_files']+manifest['build_files']+manifest['changes']:
    p=ROOT/item['path'];assert p.stat().st_size==item['size'] and sha(p)==item['sha256'],item['path']
for name,digest in manifest['patches'].items():assert sha(OUT/'delivery'/name)==digest,name
for name in ['decision-log.md','evidence/sprints/sprint-2/progress.md']:
    assert (ROOT/name).read_bytes().startswith(git('show',before['baseline_commit']+':'+name)),name
def patch(paths):
    chunks=[]
    for item in paths:
        name=item['path'];old='' if item['new'] else text(git('show',before['baseline_commit']+':'+name));now=text((ROOT/name).read_bytes())
        chunks.append('diff --git a/'+name+' b/'+name+'\n')
        chunks.extend(difflib.unified_diff(old.splitlines(keepends=True),now.splitlines(keepends=True),fromfile='/dev/null' if item['new'] else 'a/'+name,tofile='b/'+name,n=3))
    return ''.join(chunks)
sources=[x for x in manifest['changes'] if x['path'].startswith(('backend/','frontend/','scripts/'))]
docs=[x for x in manifest['changes'] if x not in sources]
assert patch(sources)==(OUT/'delivery/source.patch').read_text(encoding='utf-8')
assert patch(docs)==(OUT/'delivery/documents.patch').read_text(encoding='utf-8')
assert Path(manifest['temp_complete_diff']).read_text(encoding='utf-8')==patch(sources)+patch(docs)
spec=(ROOT/'_bmad-output/implementation-artifacts/spec-3-2-demote-administrator.md').read_text(encoding='utf-8')
approval=json.loads((OUT/'spec-approval.json').read_text(encoding='utf-8'))
assert hashlib.sha256(re.search(r'<frozen-after-approval[\s\S]*?</frozen-after-approval>',spec).group().encode()).hexdigest()==approval['frozen_block_sha256']
assert "status: 'in-review'" in spec and '- [ ]' not in spec
status=(ROOT/'_bmad-output/implementation-artifacts/sprint-status.yaml').read_text(encoding='utf-8')
assert '3-2-降级管理员并立即收回管理权-保留成员能力: review' in status
assert '3-3-向现有有效管理员移交唯一主管理员职责: backlog' in status
summary=json.loads((OUT/'verification-summary.json').read_text(encoding='utf-8'))
assert summary['backend']['unique_covered']==999 and summary['frontend']['actual_final_passed']==572
assert summary['independent_review'] is None and summary['human_acceptance'] is None
sys.path.insert(0,str(ROOT/'scripts'))
from administration_demotion_manual import workspace,own_process,fingerprint
w=workspace();assert own_process(w) is None
assert all(fingerprint(ROOT,f)==fingerprint(w,f) for f in ['backend/app','backend/migrations','frontend/dist'])
check=subprocess.run(['git','-c','core.whitespace=cr-at-eol','diff','--check'],cwd=ROOT,capture_output=True,text=True,encoding='utf-8',errors='replace')
assert check.returncode==0,check.stdout
evidence_manifest=OUT/'delivery/evidence-manifest.json'
for item in json.loads(evidence_manifest.read_text(encoding='utf-8')):
    assert sha(ROOT/item['path'])==item['sha256'],item['path']
result=dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),passed=True,baseline=before['baseline_commit'],branch='main',
    source_changes=len(sources),new_sources=sum(x['new'] for x in sources),document_changes=len(docs),
    full_diff_verified=True,new_source_full_text_included=True,tracked_and_untracked_source_fingerprints_verified=True,build_verified=True,
    source_patch_sha256=sha(OUT/'delivery/source.patch'),documents_patch_sha256=sha(OUT/'delivery/documents.patch'),
    frozen_spec_unchanged=True,protected_and_excluded_unchanged=True,excluded_existing_files=len(before['existing_untracked_sha256']),
    git_index_unchanged=True,index_sha256=sha(index),staged_files=[],diff_check_exit=check.returncode,
    original_decision_and_progress_bytes_preserved=True,manual_stopped=True,manual_source_and_build_match=True,
    story='review',spec='in-review',next_story='backlog',accepted_stories=18,accepted_points=136,human_checks_completed=0,human_checks_total=15,
    independent_review=None,human_acceptance=None,experiment_observation_deadline='2026-12-07T19:56:03+08:00',git_operations_executed=False)
(OUT/'final-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result,ensure_ascii=True))

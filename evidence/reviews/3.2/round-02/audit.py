"""Read-only independent audit of cumulative and fix-only delivery."""
import difflib
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent
FIX=ROOT/'evidence/reviews/3.2/fix-001'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*a): return subprocess.check_output(['git','-c','core.quotepath=false',*a],cwd=ROOT,stderr=subprocess.PIPE)
def text(raw): return raw.decode('utf-8').replace('\r\n','\n').replace('\r','\n')
def main():
    m=json.loads((FIX/'delivery/manifest.json').read_text(encoding='utf-8'))
    b=json.loads((FIX/'before-state.json').read_text(encoding='utf-8'))
    old=json.loads((ROOT/'evidence/acceptance/3.2/delivery/manifest.json').read_text(encoding='utf-8'))
    result={'observed_at':datetime.now(timezone(timedelta(hours=8))).isoformat(),'head':git('rev-parse','HEAD').decode().strip(),'branch':git('branch','--show-current').decode().strip()}
    index=Path(git('rev-parse','--git-path','index').decode().strip())
    if not index.is_absolute(): index=ROOT/index
    result['index_sha256']=sha(index)
    assert result['head']==m['head']==m['baseline']==b['head']==old['baseline']
    assert result['branch']==m['branch']==b['branch']=='main'
    assert result['index_sha256']==m['git_index_sha256']==b['git_index_sha256']
    assert not git('diff','--cached','--name-only').strip()
    assert sha(FIX/'before-state.json')==m['before_state_sha256']
    groups={'sources':m['source_files'],'build':m['build_files'],'changes':m['changes'],'fix_sources':m['fix_sources'],'fix_documents':m['fix_documents'],'fix_evidence':json.loads((FIX/'delivery/evidence-manifest.json').read_text(encoding='utf-8'))}
    result['groups']={}
    for name,entries in groups.items():
        bad=[e['path'] for e in entries if not (ROOT/e['path']).is_file() or sha(ROOT/e['path'])!=e['sha256'] or (ROOT/e['path']).stat().st_size!=e['size']]
        result['groups'][name]={'count':len(entries),'mismatches':bad};assert not bad,(name,bad)
    for name,digests in [('before_protected',b['protected_files']),('preserved_prior',m['preserved_prior_files'])]:
        bad=[p for p,h in digests.items() if not (ROOT/p).is_file() or sha(ROOT/p)!=h]
        result['groups'][name]={'count':len(digests),'mismatches':bad};assert not bad,(name,bad)
    tracked=set(text(git('diff','--name-only',m['baseline'])).splitlines())
    untracked=set(text(git('ls-files','--others','--exclude-standard')).splitlines());changed=tracked|untracked
    sources=sorted(p for p in changed if p.startswith(('backend/','frontend/','scripts/')))
    docs=sorted(p for p in changed if p in ['README.md','decision-log.md','evidence/sprints/sprint-2/progress.md'] or p.startswith('_bmad-output/implementation-artifacts/'))
    fix_sources=[p for p in sources if sha(ROOT/p)!=b['source_fingerprints'].get(p)]
    fix_docs=[p for p in docs if sha(ROOT/p)!=b['source_fingerprints'].get(p)]
    def patch(paths,fix=False):
        chunks=[]
        for p in paths:
            exists=p in (b['source_fingerprints'] if fix else tracked)
            if fix and exists:
                raw=(FIX/'before-source'/p).read_bytes();assert hashlib.sha256(raw).hexdigest()==b['source_fingerprints'][p];prior=text(raw)
            else: prior=text(git('show',m['baseline']+':'+p)) if exists else ''
            chunks.append('diff --git a/'+p+' b/'+p+'\n')
            chunks.extend(difflib.unified_diff(prior.splitlines(keepends=True),text((ROOT/p).read_bytes()).splitlines(keepends=True),fromfile='a/'+p if exists else '/dev/null',tofile='b/'+p,n=3))
        return ''.join(chunks)
    result['patches']={}
    for name,body in [('source.patch',patch(sources)),('documents.patch',patch(docs)),('fix-only.patch',patch(fix_sources,True)),('fix-documents.patch',patch(fix_docs,True))]:
        p=FIX/'delivery'/name;assert sha(p)==m['patches'][name];assert text(p.read_bytes())==body
        result['patches'][name]={'sha256':sha(p),'rebuilt_equal':True,'lines':len(body.splitlines())}
    assert set(sources+docs)=={e['path'] for e in m['changes']}
    assert fix_sources==[e['path'] for e in m['fix_sources']]
    assert fix_docs==[e['path'] for e in m['fix_documents']]
    old_sources={e['path']:e['sha256'] for e in old['source_files']}
    result['source_changes_since_first_review']=[p for p,h in old_sources.items() if sha(ROOT/p)!=h]
    assert result['source_changes_since_first_review']==['frontend/src/auth.js']
    result['backend_files_reused']=sum(p.startswith('backend/') for p in old_sources)
    prior_command=json.loads((ROOT/'evidence/reviews/3.2/round-01/backend-all-01-command.json').read_text(encoding='utf-8'))
    assert prior_command['returncode']==0
    assert all(sha(ROOT/p)==h for p,h in prior_command['source_fingerprints'].items() if p.startswith('backend/'))
    assert '999 passed' in (ROOT/'evidence/reviews/3.2/round-01/backend-all-01.log').read_text(encoding='utf-8')
    result['backend_reused']='round-01/backend-all-01: actual 999 full execution; no backend rerun this round'
    approval=json.loads((ROOT/'evidence/acceptance/3.2/spec-approval.json').read_text(encoding='utf-8'))
    spec=(ROOT/approval['spec']).read_text(encoding='utf-8')
    frozen=re.search(r'<frozen-after-approval[\s\S]*?</frozen-after-approval>',spec).group()
    assert hashlib.sha256(frozen.encode()).hexdigest()==approval['frozen_block_sha256']
    assert "status: 'in-review'" in spec
    sprint=(ROOT/'_bmad-output/implementation-artifacts/sprint-status.yaml').read_text(encoding='utf-8')
    assert '3-2-降级管理员并立即收回管理权-保留成员能力: review' in sprint
    assert '3-3-向现有有效管理员移交唯一主管理员职责: backlog' in sprint
    result.update(source_files_changed=sources,fix_sources=fix_sources,fix_documents=fix_docs,frozen_intent_matches=True,story='review',spec='in-review',next_story='backlog',staged_diff_empty=True)
    exclusions=json.loads((ROOT/'evidence/acceptance/3.2/before-state.json').read_text(encoding='utf-8'))['existing_untracked_sha256']
    assert all(sha(ROOT/p)==h for p,h in exclusions.items())
    result['existing_exclusions_unchanged']=len(exclusions)
    result['other_changes']=sorted(changed-set(sources+docs)-set(exclusions)-{p for p in changed if p.startswith(('evidence/acceptance/3.2/','evidence/reviews/3.2/'))})
    assert not result['other_changes']
    result['passed']=True
    filename=sys.argv[1] if len(sys.argv)>1 else 'scope-audit.json'
    assert not (OUT/filename).exists()
    (OUT/filename).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='source_files_changed'},ensure_ascii=True,indent=2))
if __name__=='__main__':main()

"""Independent repair audit. Writes only round-02 evidence, never delivery or Git index."""
from pathlib import Path
from datetime import datetime, timezone
import difflib
import hashlib
import json
import subprocess

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).parent
REPAIR = ROOT / 'evidence/acceptance/2.2/repair-01'

def sha(raw): return hashlib.sha256(raw).hexdigest()
def git(*args):
    return subprocess.check_output(['git','-c','core.quotepath=false',*args],cwd=ROOT,stderr=subprocess.PIPE)
def load(path): return json.loads(path.read_text(encoding='utf-8'))
def entries_check(entries, base):
    checks=[]
    for x in entries:
        raw=(base/x['path']).read_bytes()
        checks.append(dict(path=x['path'], actual=sha(raw), matches=sha(raw)==x['sha256'] and len(raw)==x['size']))
    assert all(x['matches'] for x in checks), [x for x in checks if not x['matches']]
    return checks
def patch(paths, old_content):
    result=[]
    for name in paths:
        old=old_content(name)
        result.append('diff --git a/'+name+' b/'+name+'\n')
        result.extend(difflib.unified_diff((old or '').splitlines(keepends=True),
             (ROOT/name).read_text(encoding='utf-8').splitlines(keepends=True),
             fromfile='a/'+name if old is not None else '/dev/null',tofile='b/'+name))
    return ''.join(result).encode('utf-8')

def main():
    m=load(REPAIR/'delivery/manifest.json'); before=load(REPAIR/'preflight.json')
    old=load(ROOT/'evidence/acceptance/2.2/delivery/manifest.json')
    old_changed=load(ROOT/'evidence/acceptance/2.2/delivery/changed-files.json')
    changed=load(REPAIR/'delivery/changed-files.json')
    checks={k:entries_check(m[k],ROOT) for k in ['source_files','build_files']}
    checks['changed']=entries_check(changed,ROOT)
    checks['prior_evidence']=entries_check(before['protected_prior_evidence'],ROOT)
    checks['repair_evidence']=entries_check(load(REPAIR/'delivery/evidence-manifest.json'),REPAIR)
    assert before['source_files']==old['source_files'] and before['build_files']==old['build_files']
    prior={x['path']:x['sha256'] for x in before['source_files']}
    repair_paths=[x['path'] for x in m['source_files'] if prior.get(x['path'])!=x['sha256']]
    assert repair_paths==[x['path'] for x in m['repair_source_changes']]
    tracked=git('diff','--name-only',m['baseline']).decode('utf-8').splitlines()
    untracked=git('ls-files','--others','--exclude-standard').decode('utf-8').splitlines()
    source=sorted(p for p in set(tracked+untracked) if p.startswith(('backend/','frontend/','scripts/')))
    assert set(source)=={x['path'] for x in changed if x['path'].startswith(('backend/','frontend/','scripts/'))}
    document=sorted(x['path'] for x in changed if x['path'] not in source)
    def from_head(name):
        return git('show',m['baseline']+':'+name).decode('utf-8').replace('\r\n','\n') if name in tracked else None
    patch_checks={}
    for name, paths in [('source.patch',source),('documents.patch',document)]:
        saved=(REPAIR/'delivery'/name).read_bytes()
        assert patch(paths,from_head)==saved and sha(saved)==m['patches'][name]
        patch_checks[name]=dict(sha256=sha(saved), reconstructed_equal=True, lines=len(saved.splitlines()))
    repair_all=repair_paths+['README.md','decision-log.md','_bmad-output/implementation-artifacts/spec-2-2-create-own-registration.md']
    original_hashes=prior|{x['path']:x['sha256'] for x in old_changed}
    def from_snapshot(name):
        file=REPAIR/'before'/name
        if not file.exists():
            assert name not in prior
            return None
        assert sha(file.read_bytes())==original_hashes[name],name
        return file.read_text(encoding='utf-8')
    saved=(REPAIR/'delivery/repair.patch').read_bytes()
    assert patch(repair_all,from_snapshot)==saved and sha(saved)==m['patches']['repair.patch']
    patch_checks['repair.patch']=dict(sha256=sha(saved),reconstructed_equal=True,lines=len(saved.splitlines()))
    protected={p:git('show',m['baseline']+':'+p)==(ROOT/p).read_bytes() for p in m['protected_original_bytes']}
    assert all(protected.values())
    backend_unchanged=all(x['sha256']==prior[x['path']] for x in m['source_files'] if x['path'].startswith('backend/'))
    assert backend_unchanged
    index=sha((ROOT/'.git/index').read_bytes())
    assert index==before['index_sha256']==m['git_index_sha256']
    assert git('rev-parse','HEAD').decode().strip()==m['baseline'] and not git('diff','--cached','--name-only').strip()
    result=dict(observed_at=datetime.now(timezone.utc).isoformat(),baseline=m['baseline'],branch=git('branch','--show-current').decode().strip(),
      checks=checks,repair_source_paths=repair_paths,backend_unchanged=backend_unchanged,protected=protected,
      patches=patch_checks,changed_source_count=len(source),new_source_count=sum(p in untracked for p in source),index_sha256=index)
    target=OUT/('scope-final.json' if (OUT/'scope-initial.json').exists() else 'scope-initial.json')
    target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(counts={k:len(v) for k,v in checks.items()},repair_source_paths=repair_paths,
       backend_unchanged=backend_unchanged,patches=patch_checks,index_sha256=index),ensure_ascii=False,indent=2))

if __name__=='__main__': main()

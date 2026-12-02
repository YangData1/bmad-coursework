"""Independent repair scope check; product and historical evidence are read-only."""
from pathlib import Path
from datetime import datetime,timezone,timedelta
import difflib,hashlib,json,subprocess,tempfile
ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent
REPAIR=ROOT/'evidence/acceptance/2.4/repair-01'
BASE='4c299d5c5f1a3f4710e2971e3ed19a4945df6ece'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args):return subprocess.check_output(['git','-c','core.quotepath=false',*args],cwd=ROOT,stderr=subprocess.PIPE).decode('utf-8')
m=json.loads((REPAIR/'delivery/manifest.json').read_text(encoding='utf-8'))
pre=json.loads((REPAIR/'preflight.json').read_text(encoding='utf-8'))
ev=json.loads((REPAIR/'delivery/evidence-manifest.json').read_text(encoding='utf-8'))
checks={g:[dict(path=e['path'],matches=sha(ROOT/e['path'])==e['sha256']) for e in m[g]] for g in ['source_files','build_files','changes','repair_source_changes','repair_document_changes','protected']}
checks['original_evidence']=[dict(path=e['path'],matches=sha(ROOT/e['path'])==e['sha256']) for e in pre['original_evidence']]
checks['repair_evidence']=[dict(path=e['path'],matches=sha(ROOT/e['path'])==e['sha256']) for e in ev]
checks['patches']=[dict(path=n,matches=sha(REPAIR/'delivery'/n)==h) for n,h in m['patches'].items()]
oldhash={e['path']:e['sha256'] for e in pre['sources_before']}
for p in pre['before_files']:
    assert sha(REPAIR/'before'/p)==oldhash[p]
docs=json.loads((REPAIR/'documents-before.json').read_text(encoding='utf-8'))
assert all(sha(REPAIR/'before'/e['path'])==e['sha256'] for e in docs)
tracked=set(git('diff','--name-only',BASE).splitlines())
untracked=set(git('ls-files','--others','--exclude-standard').splitlines())
paths={
 'source.patch': sorted(p for p in tracked|untracked if p.startswith(('backend/','frontend/','scripts/'))),
 'documents.patch': sorted(p for p in tracked|untracked if p in ['README.md','evidence/sprints/sprint-2/progress.md'] or p.startswith('_bmad-output/implementation-artifacts/')),
 'source-increment.patch': [e['path'] for e in m['repair_source_changes']],
 'documents-increment.patch': [e['path'] for e in m['repair_document_changes']],
}
patch_match={}
for name,files in paths.items():
    result=[]
    for p in files:
        if 'increment' in name:
            prior=REPAIR/'before'/p;existed=prior.exists();old=prior.read_text(encoding='utf-8') if existed else ''
        else:
            existed=p in tracked;old=git('show',BASE+':'+p).replace('\r\n','\n') if existed else ''
        new=(ROOT/p).read_text(encoding='utf-8')
        result.append('diff --git a/'+p+' b/'+p+'\n')
        result.extend(difflib.unified_diff(old.splitlines(keepends=True),new.splitlines(keepends=True),fromfile='a/'+p if existed else '/dev/null',tofile='b/'+p,n=3))
    patch_match[name]=''.join(result)==(REPAIR/'delivery'/name).read_text(encoding='utf-8')
    if name=='source.patch':
        with tempfile.NamedTemporaryFile(prefix='independent-r24-recheck-',suffix='.patch',delete=False) as f:f.write(''.join(result).encode('utf-8'));temp_diff=f.name
index=Path(git('rev-parse','--git-path','index').strip())
if not index.is_absolute():index=ROOT/index
bad=[e for v in checks.values() for e in v if not e['matches']]
result=dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),head=git('rev-parse','HEAD').strip(),branch=git('branch','--show-current').strip(),title=git('show','-s','--format=%s','HEAD').strip(),
  index_sha256=sha(index),index_matches=sha(index)==pre['index_sha256']==m['git_index_sha256'],staged_files=git('diff','--cached','--name-only').splitlines(),
  counts={k:len(v) for k,v in checks.items()},checks=checks,mismatches=bad,patches_reconstructed_match=patch_match,
  repair_source_paths=paths['source-increment.patch'],full_source_paths=paths['source.patch'],full_source_lines=len((REPAIR/'delivery/source.patch').read_text(encoding='utf-8').splitlines()),temp_diff=temp_diff,
  initial_document_hashes={e['path']:e['sha256'] for e in m['changes'] if not e['path'].startswith(('backend/','frontend/','scripts/'))})
assert result['head']==BASE and not bad and all(patch_match.values()) and result['index_matches'] and not result['staged_files']
(OUT/'scope-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k not in ['checks','initial_document_hashes']},ensure_ascii=False,indent=2))

"""Final read-only product/development-evidence verification after review annotation."""
from pathlib import Path
import hashlib
import json
import subprocess
from datetime import datetime, timezone, timedelta
ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads((ROOT/'evidence/acceptance/2.4/delivery/manifest.json').read_text(encoding='utf-8'))
initial=json.loads((OUT/'scope-verification.json').read_text(encoding='utf-8'))
evidence=json.loads((ROOT/'evidence/acceptance/2.4/delivery/evidence-manifest.json').read_text(encoding='utf-8'))
groups={k:[dict(path=e['path'],matches=sha(ROOT/e['path'])==e['sha256']) for e in manifest[k]] for k in ['source_files','build_files','changes','protected']}
groups['development_evidence']=[dict(path=e['path'],matches=sha(ROOT/e['path'])==e['sha256']) for e in evidence]
spec='_bmad-output/implementation-artifacts/spec-2-4-end-own-registration.md'
mismatches=[e['path'] for entries in groups.values() for e in entries if not e['matches']]
assert mismatches==[spec],mismatches
patch=(ROOT/'evidence/acceptance/2.4/delivery/documents.patch').read_text(encoding='utf-8')
portion=patch.split('diff --git a/'+spec+' b/'+spec+'\n',1)[1].split('diff --git a/',1)[0]
original='\n'.join(line[1:] for line in portion.splitlines() if line.startswith('+') and not line.startswith('+++'))+'\n'
current=(ROOT/spec).read_text(encoding='utf-8')
def frozen(s):return s.split('<frozen-after-approval',1)[1].split('</frozen-after-approval>',1)[0]
assert frozen(original)==frozen(current)
def git(*args):return subprocess.check_output(['git','-c','core.quotepath=false',*args],cwd=ROOT).decode('utf-8').strip()
index=Path(git('rev-parse','--git-path','index'))
if not index.is_absolute():index=ROOT/index
assert sha(index)==initial['git_index_sha256']
assert not git('diff','--cached','--name-only')
status=git('status','--short','--branch')
(OUT/'final-status.txt').write_text(status+'\n',encoding='utf-8')
review_files=[dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p),size=p.stat().st_size) for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='final-state.json' and 'empty-npm-config' not in p.parts and '__pycache__' not in p.parts]
result=dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),head=git('rev-parse','HEAD'),branch=git('branch','--show-current'),title=git('show','-s','--format=%s','HEAD'),
    index_unchanged=True,git_index_sha256=sha(index),staged_files=[],checks=groups,
    intentional_existing_document_changes=[dict(path=spec,purpose='仅新增未冻结Review Findings；规格in-review保持',frozen_unchanged=True)],
    new_review_records=['evidence/reviews/2.4/round-01/','_bmad-output/implementation-artifacts/deferred-work.md'],
    product_source_unchanged=True,build_unchanged=True,protected_unchanged=True,development_evidence_unchanged=True,
    sprint_status_unchanged=True,story_status='review',human_acceptance=None,product_fixes=0,
    review_files=review_files)
(OUT/'final-state.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k not in ['checks','review_files']},ensure_ascii=False,indent=2))

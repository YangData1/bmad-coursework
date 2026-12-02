"""Verify current repair bytes, preserve all old evidence, and capture closure scope."""
from pathlib import Path
from datetime import datetime,timezone,timedelta
import hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent
REPAIR=ROOT/'evidence/acceptance/2.4/repair-01'
stage=sys.argv[1]
assert stage in ['preclosure','final']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args):return subprocess.check_output(['git','-c','core.quotepath=false',*args],cwd=ROOT,stderr=subprocess.PIPE).decode('utf-8').strip()
m=json.loads((REPAIR/'delivery/manifest.json').read_text(encoding='utf-8'))
pre=json.loads((REPAIR/'preflight.json').read_text(encoding='utf-8'))
ev=json.loads((REPAIR/'delivery/evidence-manifest.json').read_text(encoding='utf-8'))
old=json.loads((ROOT/'evidence/acceptance/2.4/delivery/manifest.json').read_text(encoding='utf-8'))
assert pre['sources_before']==old['source_files'] and pre['build_before']==old['build_files']
checks={g:[dict(path=e['path'],matches=sha(ROOT/e['path'])==e['sha256']) for e in m[g]] for g in ['source_files','build_files','changes','protected']}
checks['original_evidence']=[dict(path=e['path'],matches=sha(ROOT/e['path'])==e['sha256']) for e in pre['original_evidence']]
checks['repair_evidence']=[dict(path=e['path'],matches=sha(ROOT/e['path'])==e['sha256']) for e in ev]
mismatches=[e['path'] for group in checks.values() for e in group if not e['matches']]
spec='_bmad-output/implementation-artifacts/spec-2-4-end-own-registration.md'
assert mismatches==([] if stage=='preclosure' else [spec]),mismatches
before=(REPAIR/'before'/spec).read_text(encoding='utf-8');current=(ROOT/spec).read_text(encoding='utf-8')
frozen=lambda s:s.split('<frozen-after-approval',1)[1].split('</frozen-after-approval>',1)[0]
assert frozen(before)==frozen(current)
original_finding=next(l for l in before.splitlines() if l.startswith('- [ ] [Review][Patch] **R24-01'))
assert original_finding in current
index=Path(git('rev-parse','--git-path','index'))
if not index.is_absolute():index=ROOT/index
assert sha(index)==m['git_index_sha256'] and not git('diff','--cached','--name-only')
record=dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),head=git('rev-parse','HEAD'),branch=git('branch','--show-current'),
    index_unchanged=True,index_sha256=sha(index),staged_files=[],checks=checks,
    preflight_source_and_build_match_original_delivery=True,original_finding_text_preserved=True,frozen_unchanged=True,
    intentional_document_changes=[] if stage=='preclosure' else [spec],
    product_source_unchanged=True,repair_build_unchanged=True,original_and_repair_evidence_unchanged=True,
    protected_files_unchanged=True,sprint_status_unchanged=True,story_status='review',human_acceptance=None,product_fixes_by_reviewer=0)
if stage=='final':
    (OUT/'final-status.txt').write_text(git('status','--short','--branch')+'\n',encoding='utf-8')
    record['review_evidence']=[dict(path=p.relative_to(ROOT).as_posix(),size=p.stat().st_size,sha256=sha(p)) for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='final-state.json' and '__pycache__' not in p.parts]
name='preclosure-verification.json' if stage=='preclosure' else 'final-state.json'
(OUT/name).write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in record.items() if k not in ['checks','review_evidence']},ensure_ascii=False,indent=2))

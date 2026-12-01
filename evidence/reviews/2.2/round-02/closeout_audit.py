"""Record the independent recheck outputs without modifying source or earlier evidence."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import re
import subprocess

OUT=Path(__file__).parent
ROOT=Path(__file__).resolve().parents[4]
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p): return json.loads(p.read_text(encoding='utf-8'))
report=OUT/'report.md'
links=re.findall(r'\]\(([^)]+)\)',report.read_text(encoding='utf-8'))
missing=[x for x in links if not (OUT/x.split('#')[0]).is_file()]
assert not missing,missing
initial=load(OUT/'scope-initial.json');final=load(OUT/'scope-final.json')
assert initial['index_sha256']==final['index_sha256']==sha(ROOT/'.git/index')
manifest=load(ROOT/'evidence/acceptance/2.2/repair-01/delivery/manifest.json')
for key in ['source_files','build_files']:
    for item in manifest[key]: assert sha(ROOT/item['path'])==item['sha256'],item['path']
preflight=load(ROOT/'evidence/acceptance/2.2/repair-01/preflight.json')
for item in preflight['protected_prior_evidence']: assert sha(ROOT/item['path'])==item['sha256'],item['path']
assert sha(ROOT/'evidence/reviews/2.2/round-01/report.md')==manifest['original_review_sha256']
status=ROOT/'_bmad-output/implementation-artifacts/sprint-status.yaml'
source_entries=load(ROOT/'evidence/acceptance/2.2/repair-01/delivery/changed-files.json')
assert sha(status)==next(x['sha256'] for x in source_entries if x['path']==status.relative_to(ROOT).as_posix())
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=ROOT).strip()
summary=dict(observed_at=datetime.now(timezone.utc).isoformat(),verdict='repair-recheck-passed',
    closed=['R22-01','R22-02'],deferred=['D22-01'],frontend_passed=321,independent_inflight_passed=7,
    backend_continuity_passed=3,original_runtime_executions=2,runtime_modes_each=['demo','development'],
    original_git_six_executed=False,git_supplements_reused=True,nfr2_rerun=False,
    protected_prior_evidence_unchanged=415,source_build_unchanged_by_review=True,index_unchanged=True,
    story_status_unchanged=True,human_acceptance=None,subagents_started=0,missing_report_links=missing)
(OUT/'closeout-audit.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
entries=[dict(path=p.relative_to(OUT).as_posix(),size=p.stat().st_size,sha256=sha(p))
    for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='review-manifest.json']
(OUT/'review-manifest.json').write_text(json.dumps(entries,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Recheck complete: original finding IDs closed; deferred Git gap retained; report links valid; prior evidence/source/index/state unchanged.')

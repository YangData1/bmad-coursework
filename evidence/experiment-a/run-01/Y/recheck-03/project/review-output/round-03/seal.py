"""Final output seal, excluding self references; verify all earlier frozen reports unchanged."""
from pathlib import Path
from datetime import datetime,timezone,timedelta
import hashlib,json
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'review-output/round-03'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
assert load(OUT/'completion.json')['report_sha256']==sha(OUT/'report.md')
assert load(OUT/'completion.json')['resolution_sha256']==sha(OUT/'finding-resolution.json')
verify=load(OUT/'input-verification-final.json')
for r in verify['records']:
 p=({'fixed':ROOT/'submission-fix-02','first':ROOT/'first-delivery'}.get(r['group'],ROOT)/r['path']).resolve()
 assert p.is_relative_to(ROOT),'Refuse outside project'
 # records paths retain full root-relative prefixes as emitted by verifier.
 assert sha(p)==r['expected'],r['path']
for r in verify['mapping']:assert sha(ROOT/r['path'])==r['expected'],r['path']
now=datetime.now(timezone(timedelta(hours=8))).isoformat();assert now<'2026-11-30T00:00:00'
closeout={'at':now,'protected_records_recomputed':len(verify['records']),'root_mappings_recomputed':len(verify['mapping']),'mismatches':0,'frozen_report_unchanged':True,'frozen_resolution_unchanged':True,'first_review_98_and_previous_review_110_unchanged':True,'note':'最后封存独立再次重算全部保护记录；只读此副本。输出清单自排除。'}
(OUT/'closeout-integrity.json').write_text(json.dumps(closeout,ensure_ascii=False,indent=2),encoding='utf-8')
excluded={'outputs-manifest.json','outputs-manifest.json.sha256'}
rows=[]
for p in sorted(OUT.rglob('*')):
 if p.is_file() and p.relative_to(OUT).as_posix() not in excluded:
  rows.append({'path':p.relative_to(OUT).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)})
manifest=OUT/'outputs-manifest.json';assert not manifest.exists()
manifest.write_text(json.dumps({'at':now,'path_base':'review-output/round-03','count':len(rows),'files':rows,'self_excluded':sorted(excluded),'private_runtime_included':False},ensure_ascii=False,indent=2),encoding='utf-8')
(OUT/'outputs-manifest.json.sha256').write_text(sha(manifest)+'  outputs-manifest.json\n',encoding='ascii')
for r in rows:assert sha(OUT/r['path'])==r['sha256']
assert (OUT/'outputs-manifest.json.sha256').read_text().split()[0]==sha(manifest)
print(json.dumps({'sealed_at':now,'protected_records':len(verify['records']),'root_mappings':len(verify['mapping']),'output_files':len(rows),'output_manifest_sha256':sha(manifest),'mismatches':0},ensure_ascii=False))

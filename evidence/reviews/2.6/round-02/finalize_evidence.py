"""Verify this recheck and write a non-recursive evidence manifest."""
import datetime
import hashlib
import json
from pathlib import Path
import re
import subprocess

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[3]
def read(path):return path.read_text(encoding='utf-8')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
delivery=json.loads(read(ROOT/'evidence/acceptance/2.6/repair-01/delivery/manifest.json'))
pre=json.loads(read(ROOT/'evidence/acceptance/2.6/repair-01/preflight.json'))
for key in ['source_files','build_files','changes']:
    for entry in delivery[key]:
        path=ROOT/entry['path']
        assert path.stat().st_size==entry['size'] and sha(path)==entry['sha256'],entry['path']
for group in ['protected','original_evidence']:
    for name,digest in pre[group].items():assert sha(ROOT/name)==digest,name
for entry in json.loads(read(ROOT/'evidence/acceptance/2.6/repair-01/delivery/evidence-manifest.json')):
    assert sha(ROOT/entry['path'])==entry['sha256'],entry['path']
index=Path(subprocess.check_output(['git','rev-parse','--git-path','index'],cwd=ROOT).decode().strip())
if not index.is_absolute():index=ROOT/index
assert sha(index)==delivery['git_index_sha256']
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=ROOT).strip()
commands={}
for label in ['frontend','build','focus','main-runtime','end-runtime','original','extra-dom','recovery','whitespace']:
    command=json.loads(read(OUT/(label+'-command.json')))
    assert command['returncode']==0,label
    assert all(command['source_fingerprints'][e['path']]==e['sha256'] for e in delivery['source_files']),label
    commands[label]={k:command[k] for k in ['started_at','ended_at','returncode']}
for name,count in [('focus-runtime',14),('extra-runtime',6)]:
    result=json.loads(read(OUT/name/'results.json'))
    assert len(result['modes'])==2
    for mode in result['modes']:
        assert mode['edge']['passed'] and len(mode['edge']['checks'])==count
        assert mode['before']['registrations']==mode['after']['registrations']
for mode in ['demo','development']:
    original=json.loads(read(OUT/'original-runtime'/mode/'edge/result.json'))
    assert original['passed'] and original['keyboard_continues'] and not original['reproduced']
    assert original['before']==original['after']
for name in ['main-runtime','end-runtime']:
    result=json.loads(read(OUT/name/'results.json'))
    assert len(result['modes'])==2
    assert all(mode['restart_persistent'] for mode in result['modes'])
resolution=json.loads(read(OUT/'finding-resolution.json'))
assert resolution['product_findings'][0]['status']=='closed'
assert resolution['observations'][0]['status']=='open/root-cause-unknown'
observed=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat()
resolution['closure_recorded_at']=observed
(OUT/'finding-resolution.json').write_text(json.dumps(resolution,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
for target in re.findall(r'\]\(([^)]+)\)',read(OUT/'report.md')):
    if target=='manifest.json':continue
    assert (OUT/target).is_file(),target
summary=dict(observed_at=observed,conclusion='passed',closed=['R26-01'],new_product_findings=[],
             O26_01='open/root-cause-unknown',D22_01='medium/defer/open',git_tests_not_executed=6,
             all_current_delivery_fingerprints_match=True,original_history_unchanged=len(pre['original_evidence']),
             repair_evidence_unchanged=True,index_sha256=sha(index),staged_changes=False,
             frontend_passed=462,recovery_probes_passed=3,focus_matrix_passed=28,extra_dom_passed=12,
             original_counterexample_modes_passed=2,main_modes_and_restart=2,end_modes_and_restart=2,
             backend_788_rerun=False,human_acceptance=None,experiment_A_settled=False,commands=commands)
(OUT/'verification-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
entries=[]
for path in sorted(OUT.rglob('*')):
    if not path.is_file() or path.name=='manifest.json' or '__pycache__' in path.parts or path.is_relative_to(OUT/'empty-npm-config/cache'):
        continue
    entries.append(dict(path=path.relative_to(ROOT).as_posix(),size=path.stat().st_size,sha256=sha(path)))
manifest=dict(baseline=delivery['baseline'],report='evidence/reviews/2.6/round-02/report.md',
              excluded=['empty-npm-config/cache/','__pycache__/'],files=entries)
(OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(conclusion='passed',closed=['R26-01'],evidence_files=len(entries),
                     product_and_history_unchanged=True,index_unchanged=True),ensure_ascii=False))

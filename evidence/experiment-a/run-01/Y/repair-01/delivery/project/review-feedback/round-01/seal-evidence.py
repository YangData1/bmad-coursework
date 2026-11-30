"""只读核对已冻结结论并生成评审输出摘要；不覆盖首轮结论。"""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]; OUT=ROOT/'review-output/round-01'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(name):return json.loads((OUT/name).read_text(encoding='utf-8-sig'))
findings=read('findings.json')
assert findings['conclusion']=='需修改' and len(findings['findings'])==2
assert len(findings['ac_coverage'])==12
assert sum(x['status']=='失败' for x in findings['ac_coverage'])==4
assert findings['metrics']['chat_id'] is None
for line in (OUT/'first-conclusion.sha256').read_text(encoding='ascii').splitlines():
    expected,name=line.split('  ',1);assert sha(OUT/name)==expected, '冻结首轮内容变化'
for finding in findings['findings']:
    for evidence in finding['evidence']:
        assert (OUT/evidence.split('#',1)[0]).is_file(),evidence
    for location in finding['locations']:
        lines=(ROOT/location['path']).read_text(encoding='utf-8-sig').splitlines()
        assert 1<=location['start']<=location['end']<=len(lines)
for ac in findings['ac_coverage']:
    for evidence in ac['evidence']:assert (OUT/evidence).is_file(),evidence
successful=['edge-demo-attempt04.json','edge-identity.json','edge-process-restart.json','edge-development-attempt02.json','edge-native-lifecycle-attempt02.json']
edge_checks=0
for name in successful:
    data=read(name);assert not data.get('tool_failure') and data['failed_checks']==0
    edge_checks+=len(data['checks'])
assert edge_checks==36
assert all(p['listeners']==0 for p in read('service-stop-final.json')['ports'])
protected=read('input-verification-final.json');assert protected['mismatch_count']==protected['root_mapping_mismatch_count']==0
excluded={'outputs-manifest.json','outputs-manifest.json.sha256','seal-result.json'}
files=[]
for p in sorted(OUT.rglob('*')):
    if p.is_file() and p.name not in excluded:
        assert not p.is_symlink()
        files.append({'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)})
manifest={'sealed_at':datetime.now(timezone(timedelta(hours=8))).isoformat(),'scope':'review-output/round-01；相对project路径',
 'self_excluded':sorted(excluded),'files':files,'first_conclusion_hashes':(OUT/'first-conclusion.sha256').read_text(),
 'command':'runtime/.venv/Scripts/python.exe -I -B review-output/round-01/seal-evidence.py',
 'tools_log_note':'最后封存命令为避免日志自引用不通过Tee包装；本文件及本聊天工具记录保留命令。'}
(OUT/'outputs-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
digest=sha(OUT/'outputs-manifest.json')
(OUT/'outputs-manifest.json.sha256').write_text(digest+'  outputs-manifest.json\n',encoding='ascii')
for record in files:assert sha(ROOT/record['path'])==record['sha256']
result={'at':datetime.now(timezone(timedelta(hours=8))).isoformat(),'result':'sealed-and-verified','conclusion':'需修改',
 'findings':2,'pc_event_pairs':1,'adr_conflicts_in_checked_scope':0,'edge_successful_checks':edge_checks,
 'outputs_manifest_sha256':digest,'evidence_files_hashed':len(files),'first_conclusion_unchanged':True,
 'protected_input_mismatches':0,'services_stopped':True,'human_acceptance':None,'accepted_points':58,
 'chat_id':None,'personal_active_minutes':None,'personal_wait_minutes':None}
(OUT/'seal-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'result':'sealed-and-verified','evidence_files_hashed':len(files),'first_conclusion_unchanged':True,'all_local_review_ports_closed':True}))

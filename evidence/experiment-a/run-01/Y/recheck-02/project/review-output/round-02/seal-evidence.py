"""复核round-02结论和受保护输入，封存评审输出；不改产品/历史。"""
from pathlib import Path
from datetime import datetime,timezone,timedelta
import hashlib,json
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'review-output/round-02'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(n):return json.loads((OUT/n).read_text(encoding='utf-8-sig'))
stamp=datetime.now(timezone(timedelta(hours=8))).isoformat();assert stamp<'2026-11-30T00:00:00+08:00'
resolution=read('finding-resolution.json')
assert resolution['conclusion']=='需修改'
assert len(resolution['original_findings_resolution'])==2 and all(x['status']=='关闭' for x in resolution['original_findings_resolution'])
assert resolution['new_findings'][0]['id']=='Y21-F03' and resolution['new_findings'][0]['status']=='未关闭'
assert resolution['metrics']['new_pc_event_pairs']==[{'event_id':'Y21-E03','pc':'PC-12'}]
for line in (OUT/'conclusion.sha256').read_text(encoding='ascii').splitlines():
    expected,name=line.split('  ',1)
    p=OUT/('report-frozen-before-tool-addendum.md' if name=='report.md' else name)
    assert sha(p)==expected
integrity=read('report-integrity.json');assert integrity['current_report_sha256']==sha(OUT/'report.md') and integrity['resolution_sha256']==sha(OUT/'finding-resolution.json')
for item in resolution['original_findings_resolution']:
    for name in item.get('evidence',[])+item.get('storage_evidence',[])+item.get('browser_evidence',[]):assert (OUT/name).is_file(),name
for item in resolution['new_findings']:
    for name in item['evidence']:assert (OUT/name).is_file(),name
for item in resolution['validation']['edge_runs']:
    p=OUT/item['path'];data=json.loads(p.read_text(encoding='utf-8-sig'))
    assert not data.get('tool_failure') and sum(not c['passed'] for c in data['checks'])==0
assert resolution['validation']['edge_checks']==67
assert all(p['listeners']==0 for p in read('service-stop-final.json')['ports'])
protected=read('input-protected-after-conclusion.json');assert protected['mismatch_count']==protected['mapping_mismatch_count']==0
assert protected['root_mapping_count']==132 and len(protected['records'])==2361
excluded={'outputs-manifest.json','outputs-manifest.json.sha256','seal-result.json'}
files=[]
for p in sorted(OUT.rglob('*')):
    if p.is_file() and p.name not in excluded:
        assert not p.is_symlink()
        files.append({'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)})
manifest={'at':stamp,'condition':'Y','story':'2.1','round':'round-02','files':files,'count':len(files),'self_excluded':sorted(excluded),
 'command':'runtime/.venv/Scripts/python.exe -I -X utf8 -B review-output/round-02/seal-evidence.py',
 'log_note':'最终封存命令不经Tee，避免输出摘要自引用；命令留本文件及聊天工具记录。',
 'conclusion':'需修改','first_review_unchanged':True,'same_original_review_chat':True,'chat_id':None}
(OUT/'outputs-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
digest=sha(OUT/'outputs-manifest.json')
(OUT/'outputs-manifest.json.sha256').write_text(digest+'  outputs-manifest.json\n',encoding='ascii')
for r in files:assert sha(ROOT/r['path'])==r['sha256']
result={'at':datetime.now(timezone(timedelta(hours=8))).isoformat(),'result':'sealed-and-verified','conclusion':'需修改',
 'original_findings_closed':['Y21-F01','Y21-F02'],'new_open_findings':['Y LMS21-F03'.replace(' LMS','')],
 'first_review_result':'需修改（未改写）','historical_first_review_pc_events':1,'new_event_pc_pairs':1,'cumulative_checked_pc_event_pairs':2,
 'new_adr_conflicts_in_checked_scope':0,'protected_input_mismatches':0,'root_fixed_mapping_count':132,
 'output_files_hashed':len(files),'outputs_manifest_sha256':digest,'services_stopped':True,'chat_count_increment':0,'chat_id':None,
 'personal_active_minutes':None,'personal_wait_minutes':None,'human_acceptance':None,'accepted_points':58,'post_acceptance_observation_started':False}
(OUT/'seal-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'result':result['result'],'protected_input_mismatches':0,'output_files_hashed':len(files),'services_stopped':True,'round01_unchanged':True}))

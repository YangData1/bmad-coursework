"""只读核对本轮边界并写新指纹；manifest不散列自身。"""
import csv
from datetime import datetime, timezone, timedelta
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
PREFIX = OUT.relative_to(ROOT).as_posix() + '/'
env = os.environ.copy()
env['GIT_OPTIONAL_LOCKS'] = '0'
def git(*args):
    return subprocess.check_output(['git','-c','core.quotePath=false',*args],cwd=ROOT,env=env,stderr=subprocess.PIPE)
def split_paths(body):
    return {p.decode('utf-8') for p in body.split(b'\0') if p}
def fingerprint(path):
    body=(ROOT/path).read_bytes()
    return dict(path=path,bytes=len(body),sha256=hashlib.sha256(body).hexdigest())
def write_json(name, data):
    target=OUT/name
    assert not target.exists(), name
    target.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

audit=json.loads((OUT/'input-audit.json').read_text(encoding='utf-8'))
original=json.loads((ROOT/'evidence/reviews/1.4/delivery-01/manifest.json').read_text(encoding='utf-8'))
session=json.loads((OUT/'review-session.json').read_text(encoding='utf-8'))
allowed=set(session['allowed_review_document_changes'])
changed_original=[]
source_checks=[]
for entry in original['files']+original['derived']:
    current=fingerprint(entry['path'])
    matches=current['sha256']==entry['sha256'] and current['bytes']==entry['bytes']
    if not matches:
        changed_original.append(dict(path=entry['path'],before_sha256=entry['sha256'],after_sha256=current['sha256'],allowed_review_record=entry['path'] in allowed))
    if entry['path'] in original['source_paths']:
        source_checks.append(dict(**current,matches_reviewed_delivery=matches))
assert all(e['matches_reviewed_delivery'] for e in source_checks)
assert {e['path'] for e in changed_original}==allowed
assert fingerprint('evidence/reviews/1.4/delivery-01/manifest.json')['sha256']==audit['manifest_sha256']
assert git('rev-parse','HEAD').decode().strip()==audit['head']
assert git('branch','--show-current').decode().strip()=='main'
assert git('diff','--cached','--raw')==b''
git('diff','--check')
initial={e['path'] for e in audit['checks']}|{'evidence/reviews/1.4/delivery-01/manifest.json'}
changed=split_paths(git('diff','--name-only','-z','HEAD'))|split_paths(git('ls-files','--others','--exclude-standard','-z'))
unexpected=sorted(p for p in changed-initial if not p.startswith(PREFIX))
assert not unexpected, unexpected

status=(ROOT/'_bmad-output/implementation-artifacts/sprint-status.yaml').read_text(encoding='utf-8')
stories=re.findall(r'^  ([1-3]-[0-9]-[^:]+): (\S+)$',status,re.M)
counts={s:sum(v==s for _,v in stories) for s in ['done','review','backlog']}
assert counts==dict(done=3,review=1,backlog=16),counts
assert all(v=='backlog' for k,v in stories if k.startswith(('1-7-','2-1-')))
spec=(ROOT/'_bmad-output/implementation-artifacts/spec-1-4-membership-review.md').read_text(encoding='utf-8')
assert 'status: in-review' in spec and spec.count('- [ ] [Review][Patch]')==3
patch=(ROOT/'evidence/reviews/1.4/delivery-01/documents.patch').read_text(encoding='utf-8')
spec_hunk=patch.split('+++ b/_bmad-output/implementation-artifacts/spec-1-4-membership-review.md\n',1)[1].split('\ndiff --git ',1)[0]
oldspec='\n'.join(line[1:] for line in spec_hunk.splitlines() if line.startswith('+'))+'\n'
frozen=lambda text:re.search(r'<frozen-after-approval[\s\S]*?</frozen-after-approval>',text).group()
assert frozen(spec)==frozen(oldspec)
metric_rows=list(csv.DictReader((ROOT/'evidence/metrics.csv').open(encoding='utf-8',newline='')))
metric=next(r for r in metric_rows if r['story_id']=='1.4')
assert metric['session_count']=='2' and metric['first_review_result']=='需修改' and metric['pc_violation_count']=='6'
assert all(metric[k]=='' for k in ['accepted_at','message_count','active_minutes','external_wait_minutes','post_done_rework'])
issue_rows=list(csv.DictReader((ROOT/'evidence/issues.csv').open(encoding='utf-8',newline='')))
review_issues=[r for r in issue_rows if r['review_id']=='S14-ROUND-01' and r['issue_type']=='首轮独立评审产品问题']
assert len(review_issues)==3 and all(r['resolved_at']=='' for r in review_issues)
review_pc={tuple([r['event_id'],r['rule_or_adr_id']]) for r in review_issues if r['rule_or_adr_id']}
assert review_pc=={('S14-REVIEW-001','PC-13'),('S14-REVIEW-003','PC-14')}
all_pc={tuple([r['event_id'],r['rule_or_adr_id']]) for r in issue_rows if r['story_id']=='1.4' and r['rule_or_adr_id'].startswith('PC-')}
assert len(all_pc)==6

# 仅扫描本轮新文档/JSON的本地链接，不扫描历史归档。
broken=[]
for path in [OUT/'report.md',ROOT/'_bmad-output/implementation-artifacts/spec-1-4-membership-review.md']:
    for target in re.findall(r'\]\(([^)]+)\)',path.read_text(encoding='utf-8')):
        if target.startswith(('https://','http://','#')): continue
        part=target.split('#')[0]
        if part and not (path.parent/part).exists(): broken.append(dict(file=str(path.relative_to(ROOT)),target=target))
assert not broken,broken
incomplete_json=[]
for path in OUT.rglob('*.json'):
    # 首版Node被未捕获产品异常终止时，writeFile只创建了零字节结果；保留失败原件。
    if path.name=='frontend-counterexample.json' and path.stat().st_size==0:
        incomplete_json.append(path.relative_to(OUT).as_posix())
        continue
    json.loads(path.read_text(encoding='utf-8'))
checks=dict(recorded_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),head=audit['head'],branch='main',
 original_manifest_unchanged=True,reviewed_source_checks=source_checks,all_reviewed_source_bytes_unchanged=True,
 original_evidence_and_derived_unchanged=True,changed_original_inputs=changed_original,
 unexpected_new_paths_outside_review_directory=unexpected,git_index_staged_diff_empty=True,
 original_frozen_spec_contract_unchanged=True,protected_files_unchanged=json.loads((OUT/'protected-inputs.json').read_text(encoding='utf-8'))['all_match'],
 sprint_status=dict(counts=counts,accepted_business_points=23,spec='in-review',story='review',frozen_candidates_backlog=True),
 findings=dict(open=3,fixed=0,p2=1,p3=2,review_pc_pairs=2,total_pc_pairs=6,adr_conflicts=0),
 human_acceptance=None,accepted_at=None,personal_database_used=False,real_smtp_attempts=0,
 completed_json_parse_ok=True,expected_incomplete_json=incomplete_json,local_links_ok=True,git_diff_check_ok=True,
 scope_note='原交付271条先逐项核验；本轮后仅8份授权评审记录文档/CSV变化，source及原开发证据不变。未更改原生状态文件。')
write_json('final-checks.json',checks)

files=sorted(p for p in OUT.rglob('*') if p.is_file())
index=['# 故事1.4独立首轮证据索引','',
 '结论：需修改，3项open，产品修复0。实际聊天ID及完整基线见review-session.json；原输入271项核验见input-audit.json。',
 '','本轮manifest为current-manifest.json，列全部原输入、当前应用/测试/工具/锁输入以及本轮新文件的原字节大小和SHA-256；自身不自散列。',
 '','| 文件 | 字节 |','| --- | ---: |']
index += [f'| [{p.relative_to(OUT).as_posix()}]({p.relative_to(OUT).as_posix()}) | {p.stat().st_size} |' for p in files]
index += ['','current-manifest.json在本索引之后生成；文件大小见实际文件，不创建递归补丁/ZIP或历史证据副本。',
 '','edge-probes-01/02/03为保留的探针失败；edge-probes-04是真实503/输入丢失、未处理异常与导航的最终反例，不是产品通过。frontend-counterexample.log保留产品异常首次终止；*-02收集该异常后继续完成恢复路径观察。',
 '','正常业务复跑输出：runtime-01、idna-01、auth-context-01；原工具fixed independent_review:false标签保留，独立性由新聊天ID/本报告/新目录/指纹证明。']
(OUT/'evidence-index.md').write_text('\n'.join(index)+'\n',encoding='utf-8')

# 当前完整运行输入：只列指纹，不重复封存源码。
runtime_paths=set(original['source_paths'])|set(p['path'] for p in json.loads((OUT/'protected-inputs.json').read_text(encoding='utf-8'))['checks'])
for directory in ['backend/app','backend/tests','frontend/src','frontend/tests','scripts']:
    runtime_paths|={p.relative_to(ROOT).as_posix() for p in (ROOT/directory).rglob('*') if p.is_file() and p.suffix in {'.py','.js','.mjs','.vue','.css','.json'} and '__pycache__' not in p.parts}
runtime_paths|={'pyproject.toml','.python-version','frontend/package.json','frontend/vite.config.js','frontend/index.html'}
runtime_paths={p for p in runtime_paths if (ROOT/p).is_file()}
review_paths={p.relative_to(ROOT).as_posix() for p in OUT.rglob('*') if p.is_file()}
all_paths=initial|runtime_paths|review_paths
current=dict(recorded_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),baseline_commit=audit['head'],head=audit['head'],
 branch='main',code_state='main完整未提交工作区；评审不改源码；8份记录文档/CSV的当前指纹与原交付不同',
 original_delivery_manifest_sha256=audit['manifest_sha256'],original_delivery='evidence/reviews/1.4/delivery-01/manifest.json',
 files=[fingerprint(p) for p in sorted(all_paths)],runtime_input_paths=sorted(runtime_paths),
 authorized_review_document_changes=sorted(allowed),review_evidence_paths=sorted(review_paths),
 self_hash_exclusion=PREFIX+'current-manifest.json',archives_created=0,recursive_historical_copy=False)
write_json('current-manifest.json',current)
print(json.dumps(dict(original_checks=len(audit['checks']),source_paths=len(source_checks),source_unchanged=True,authorized_record_changes=len(changed_original),review_files=len(review_paths)+1,current_fingerprint_files=len(all_paths),status=counts,staged_diff_empty=True,findings_open=3),ensure_ascii=False,indent=2))

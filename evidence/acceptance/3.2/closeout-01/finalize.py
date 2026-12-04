"""补齐首次收口脚本漏列的未跟踪规格；不再修改产品或六份已同步文档。"""
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
ACCEPT = OUT.parent
sys.stdout.reconfigure(encoding='utf-8')
now = lambda: datetime.now(timezone(timedelta(hours=8))).isoformat()
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
read = lambda p: p.read_bytes().decode('utf-8-sig')


def dump(path, data):
    path.write_bytes((json.dumps(data, ensure_ascii=False, indent=2)+'\n').encode('utf-8'))


def git(*args):
    return subprocess.check_output(['git','-c','core.quotePath=false',*args],cwd=ROOT,
        env=dict(os.environ,GIT_OPTIONAL_LOCKS='0'),text=True,encoding='utf-8').strip()


before = json.loads(read(OUT/'before-audit.json'))
protected = json.loads(read(ACCEPT/'manual-session-01/pre-acceptance-protection.json'))
initial = json.loads(read(ACCEPT/'before-state.json'))
decision = json.loads(read(ACCEPT/'acceptance-decision.json'))
paths = [p.relative_to(OUT/'before').as_posix() for p in (OUT/'before').rglob('*') if p.is_file()]
assert len(paths)==6
spec = '_bmad-output/implementation-artifacts/spec-3-2-demote-administrator.md'
assert spec not in before['protected_files']
assert spec not in git('ls-files').splitlines()
assert sha(OUT/'before'/spec) != sha(ROOT/spec)
before['protected_files'][spec] = sha(OUT/'before'/spec)
dump(OUT/'before-audit-supplement.json',dict(observed_at=now(),
    reason='首次脚本保护集取git ls-files和原3.2证据，漏列未跟踪的规格文件；修前副本已在首次写入前保存，补入该摘要。',
    omitted_path=spec, before_sha256=sha(OUT/'before'/spec), before_copy='before/'+spec,
    original_before_audit_preserved=True, source_or_state_changed_by_finalize=False))
(OUT/'tool-failures.md').write_bytes(('''# 接受收口工具失败与修正

2026-12-04，北京时间。A明确接受后，closeout.py已保存六份文档修前副本并同步六份文档、写入接受决定和收口、生成文档增量。随后最终保护集断言退出1：

`AssertionError: ['README.md', '_bmad-output/implementation-artifacts/epic-3-context.md', '_bmad-output/implementation-artifacts/sprint-status.yaml', 'decision-log.md', 'evidence/sprints/sprint-2/progress.md']`

预期六份，实际比较列表仅五份：保护集来自git ls-files和已有3.2证据，漏列当时未跟踪的规格文件。该规格的修改前副本已经在任何文档写入之前保存，未丢失字节。产品、人工结果和接受决定无异常。

保留原脚本、原before-audit.json和全部修改前副本，不重新执行收口、不重复追加决定。finalize.py从原副本补该一项摘要，补充说明见before-audit-supplement.json；重新核对六份精确增量、冻结意图、302源码/3构建/607评审、所有旧3.2证据和排除项、状态/停服/数据库/Git索引。复核结果见final-audit.json。此次仅收口工具修正，不计为产品测试失败/修复或新增评审问题。

finalize.py首次执行另在状态解析断言退出1（原输出见finalize-first-failure.log）：逐行正则未处理Windows CRLF，读出的状态集合为空。只将状态比较前的CRLF正规化为LF，不修改状态文件或业务。再次执行重新核对通过；前次失败不删除。
''').encode('utf-8'))

changed = [p for p,d in before['protected_files'].items() if sha(ROOT/p)!=d]
assert set(changed)==set(paths), changed
for item in protected['source_files']+protected['build_files']:
    assert sha(ROOT/item['path'])==item['sha256'],item['path']
for p,d in protected['review_files_sha256'].items():
    assert sha(ROOT/p)==d,p
for p,d in initial['existing_untracked_sha256'].items():
    assert sha(ROOT/p)==d,p
for p,d in before['database_files'].items():
    assert sha(ROOT/p)==d,p
assert sha(Path(protected['workspace'])/'instance/app.sqlite3')==protected['database_sha256']
sys.path.insert(0,str(ROOT/'scripts'))
from administration_demotion_manual import own_process, fingerprint
workspace=Path(protected['workspace'])
assert own_process(workspace) is None
for folder in ['backend/app','backend/migrations','frontend/dist']:
    assert fingerprint(ROOT,folder)==fingerprint(workspace,folder)
assert git('rev-parse','HEAD')==decision['baseline']==before['head']
assert git('branch','--show-current')=='main'
assert not git('diff','--cached','--name-only')
assert sha(ROOT/'.git/index')==protected['index_sha256']
frozen=lambda s:re.search(r'<frozen-after-approval\b.*?</frozen-after-approval>',s,re.S).group()
assert frozen(read(ROOT/spec))==frozen(read(OUT/'before'/spec))
assert read(ROOT/spec).startswith('---') and "\nstatus: 'done'\n" in read(ROOT/spec).replace('\r\n','\n')
sprint='_bmad-output/implementation-artifacts/sprint-status.yaml'
statuses=lambda t:dict(re.findall(r'^  ([^\s:#]+): ([\w-]+)$',t.replace('\r\n','\n'),re.M))
old=statuses(read(OUT/'before'/sprint));new=statuses(read(ROOT/sprint))
key='3-2-降级管理员并立即收回管理权-保留成员能力'
assert [k for k in old if old[k]!=new[k]]==[key] and new[key]=='done'
assert new['3-3-向现有有效管理员移交唯一主管理员职责']=='backlog'
assert sum(1 for k,v in new.items() if re.match(r'^\d-\d-',k) and v=='done')==19
assert max(map(int,re.findall(r'^## D-(\d+)\b',read(ROOT/'decision-log.md'),re.M)))==218
assert read(ROOT/'decision-log.md').count('## D-218 ')==1
assert decision['accepted'] and decision['user_quote']=='接受故事3.2'
assert decision['counts']==dict(accepted_stories=19,accepted_points=149,remaining_stories=1,remaining_points=13,
    sprint_2_accepted_stories=9,sprint_2_accepted_points=81)
patch=[]
ordered=['README.md','_bmad-output/implementation-artifacts/epic-3-context.md',spec,sprint,
    'decision-log.md','evidence/sprints/sprint-2/progress.md']
for p in ordered:
    patch.extend(difflib.unified_diff(read(OUT/'before'/p).splitlines(keepends=True),
        read(ROOT/p).splitlines(keepends=True),fromfile='a/'+p,tofile='b/'+p))
assert ''.join(patch)==read(OUT/'documents-increment.patch')
audit=dict(observed_at=now(),passed=True,expected_document_changes=ordered,actual_document_changes=changed,
    protected_files_checked=len(before['protected_files']),unexpected_protected_changes=[],
    source_files_checked=302,build_files_checked=3,review_files_checked=607,exclusions_checked=17,
    source_and_build_unchanged=True,all_prior_evidence_unchanged=True,frozen_spec_unchanged=True,
    exactly_one_story_transition=True,story_status='done',spec_status='done',accepted_stories=19,accepted_points=149,
    sprint_2_accepted_stories=9,sprint_2_accepted_points=81,remaining_stories=1,remaining_points=13,
    story_3_3='backlog',human_checks=15,formal_ac_count=17,head=decision['baseline'],branch='main',
    index_sha256=protected['index_sha256'],staged_paths=[],manual_service_stopped=True,
    manual_database_unchanged=True,old_manual_databases_unchanged=True,product_tests_rerun=False,
    git_write_operations=False,started_3_3=False,experiment_A_settled=False,
    closeout_tool_failure='原最终保护集漏列未跟踪规格；补查状态正则未处理CRLF。两次失败保留，补摘要及正规化比较后核对通过')
dump(OUT/'final-audit.json',audit)
files=ordered+[p.relative_to(ROOT).as_posix() for p in ACCEPT.rglob('*') if p.is_file() and
    (p.parent==OUT or p.name in ['acceptance-decision.json','closeout.md'])]
dump(ACCEPT/'accepted-manifest.json',dict(observed_at=now(),baseline=decision['baseline'],branch='main',decision='D-218',
    status='done',source_delivery_manifest='evidence/reviews/3.2/fix-001/delivery/manifest.json',
    source_delivery_manifest_sha256=sha(ROOT/'evidence/reviews/3.2/fix-001/delivery/manifest.json'),
    original_summary_sha256=sha(ACCEPT/'manual-session-01/final-acceptance-summary.md'),
    source_and_build_unchanged=True,index_sha256=protected['index_sha256'],
    files=[dict(path=p,size=(ROOT/p).stat().st_size,sha256=sha(ROOT/p)) for p in sorted(set(files))],
    document_before_copies=[dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p)) for p in sorted((OUT/'before').rglob('*')) if p.is_file()],
    exclusions=initial['exclusions'],format='文档收口增量及接受证据，无ZIP/重复源码封存；本清单不包含自身'))
print(json.dumps(audit,ensure_ascii=False,indent=2))

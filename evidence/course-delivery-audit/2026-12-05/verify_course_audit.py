"""Check documentation, original excerpt provenance and protected files only."""
from pathlib import Path
import ast
import hashlib
import json
import re
import subprocess
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
before=json.loads((OUT/'documentation-before.json').read_text(encoding='utf-8'))
changes=[p for p,h in before['protected'].items() if sha(ROOT/p)!=h]
assert not changes,changes
stable_docs={p:h for p,h in before['existing_docs_sha256'].items() if p!='README.md'}
assert all(sha(ROOT/p)==h for p,h in stable_docs.items())
readme=(ROOT/'README.md').read_bytes()
old=(OUT/'before/README.md').read_bytes()
prefix=(OUT/'README-prefix.txt').read_bytes()
assert readme==prefix+b'\n'+old
index=Path(subprocess.check_output(['git','rev-parse','--git-path','index'],cwd=ROOT).decode().strip())
index=index if index.is_absolute() else ROOT/index
assert sha(index)==before['index_sha256']
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()==before['head']
assert subprocess.check_output(['git','branch','--show-current'],cwd=ROOT).decode().strip()==before['branch']
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=ROOT).strip()

provenance=[]
for export in (OUT/'conversation-evidence').glob('*.json'):
    if export.name=='index.json':continue
    obj=json.loads(export.read_text(encoding='utf-8'))
    source=Path(obj['source_path_local_only'])
    raw=source.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==obj['source_sha256_at_extraction']
    lines=raw.splitlines(keepends=True)
    meta=json.loads(lines[0])['payload']
    assert meta['id']==obj['thread_id']
    for msg in obj['messages']:
        line=lines[msg['line']-1]
        assert hashlib.sha256(line).hexdigest()==msg['raw_line_sha256_including_newline']
        original=json.loads(line)
        pay=original['payload']
        assert original['type']=='response_item' and pay['type']=='message'
        assert pay['role'] in ('user','assistant') and pay.get('channel') in (None,'commentary','final')
        assert msg['text']=='\n'.join(c['text'] for c in pay['content'])
        assert msg['recorded_at_utc']==original['timestamp']
    provenance.append({'export':export.relative_to(OUT).as_posix(),'messages':len(obj['messages']),'source_and_lines_match':True})
assert sum(x['messages'] for x in provenance)==19

xml=ROOT/'evidence/reviews/3.3/round-01/backend-full-independent.xml'
cases=list(ET.parse(xml).getroot().iter('testcase'))
names=['test_only_role_changes_original_session_management_and_readonly',
       'test_only_role_and_demotion_seq_saved_original_cookie_member_capabilities',
       'test_real_cycles_old_role_requests_ack_only_seen_snapshot']
extra={}
for name in names:
    matched=[c for c in cases if c.attrib['name']==name]
    assert matched and all(not any(c.find(n) is not None for n in ('failure','error','skipped')) for c in matched),name
    extra[name]=[dict(name=c.attrib['name'],classname=c.attrib.get('classname'),passed=True) for c in matched]

docs=[ROOT/'README.md',ROOT/'retrospective.md']+list(OUT.glob('*.md'))
# before/ is historical; conversation excerpts preserve verbatim code fences/links.
docs+=list((OUT/'conversation-evidence').glob('*.md'))
broken=[]
for p in docs:
    text=p.read_text(encoding='utf-8-sig')
    text=re.sub(r'^```[^\n]*\n.*?^```\s*$', '',text,flags=re.M|re.S)
    for link in re.findall(r'\]\(([^)]+)\)',text):
        if '://' in link or link.startswith('#'):continue
        target=link.split('#',1)[0].strip('<>')
        if target and not (p.parent/target).exists():broken.append({'file':p.relative_to(ROOT).as_posix(),'link':link})
assert not broken,broken
for p in OUT.glob('*.py'):ast.parse(p.read_text(encoding='utf-8-sig'))
assert sha(ROOT/'BMAD讲义+作业.pptx')=='434180b35bc83bf46ffe5c496a8d282de77348c4b63519d56a61b0051bc7ebd5'
assert (ROOT/'retrospective.md').exists()
assert '2026-12-07 19:56:03' in (ROOT/'retrospective.md').read_text(encoding='utf-8')
diff=subprocess.run(['git','diff','--check'],cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
assert diff.returncode==0,diff.stdout+diff.stderr

inventory_path=OUT/'inventory.json'
prior_inventory=json.loads(inventory_path.read_text(encoding='utf-8'))
if not (OUT/'before/inventory.json').exists():
    (OUT/'before/inventory.json').write_bytes(inventory_path.read_bytes())
prior_inventory.update(root_retrospective_exists=True,ai_statement_in_readme=True,
    human_change_facts_with_original_messages=5,recording_status='not-recorded',
    M1_M2='removed_from_current_requirements_per_user_statement_not_claimed_passed')
inventory_path.write_text(json.dumps(prior_inventory,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

audit_path=OUT/'audit-results.json'
previous=json.loads(audit_path.read_text(encoding='utf-8'))
if not (OUT/'before/audit-results.json').exists():
    (OUT/'before/audit-results.json').write_bytes(audit_path.read_bytes())
previous['matched_original_execution_testcases'].update(extra)
previous.update(human_change_facts_with_original_messages=5,original_visible_messages=19,
    full_sessions_exported=False,broken_links=[],
    original_reason_limitations={'D-027':'未另述','D-082':'未另述','D-056':'这样子更好'},
    five_human_change_requirement_fully_satisfied_claimed=False,
    generated_reports={p.name:sha(p) for p in OUT.glob('*.md')},
    passed_semantics='文件/来源/原始测试日志核对通过，不代表课程要求全部满足或教师验收通过。')
audit_path.write_text(json.dumps(previous,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

result={'passed':True,'scope':'documentation_and_original_evidence_only',
    'head':before['head'],'branch':before['branch'],
    'protected_files_checked':len(before['protected']),'protected_changes':changes,
    'existing_state_acceptance_metrics_decision_docs_unchanged':True,
    'readme_historical_bytes_preserved':True,'index_unchanged':True,'index_sha256':sha(index),
    'source_PPTX_unchanged':True,'original_conversation_verification':provenance,
    'new_requirement_status':'M1/M2按用户说明不列待办；未声称原课件取消或课堂通过。',
    'additional_actual_xml_testcases':extra,'broken_links':broken,'git_diff_check_passed':True,
    'product_tests_rerun':False,'stage_commit_push':False,
    'course_all_requirements_satisfied':False,'experiment_A_closed':False,
    'changed_deliverables_sha256':{str(p.relative_to(ROOT).as_posix()):sha(p) for p in docs},
    'old_closeout_audit_scope_note':'旧收口审计是当时快照；本次README文档变化在当前保护集明确排除并单独审计，不改旧结论。'}
(OUT/'documentation-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k not in ('changed_deliverables_sha256','additional_actual_xml_testcases')},ensure_ascii=True))

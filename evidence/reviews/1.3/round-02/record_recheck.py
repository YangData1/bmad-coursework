"""Append the independent closure to the existing event and session; no product/status writes."""
import csv, io, json, os
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]; OUT=Path(__file__).resolve().parent
recorded=datetime.now(timezone(timedelta(hours=8))).isoformat()
report='evidence/reviews/1.3/round-02/report.md'
event='S13-REVIEW-001';review='S13-ROUND-02'
base=json.loads((OUT/'baseline.json').read_text(encoding='utf-8'))
def read(name):
    path=ROOT/'evidence'/name
    with path.open(encoding='utf-8-sig',newline='') as f:
        r=csv.DictReader(f);return path,r.fieldnames,list(r)
def save(path,fields,rows):
    newline='\r\n' if b'\r\n' in path.read_bytes() else '\n'
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fields,lineterminator=newline);w.writeheader();w.writerows(rows)
path,fields,rows=read('issues.csv')
original=next(r for r in rows if r['event_id']==event)
assert original['resolved_at']==''
assert not any(r['event_id']=='S13-ROUND02-TOOL-001' for r in rows)
original['resolution']+=f'；{recorded} {review}原评审聊天独立复验通过并关闭'
original['resolved_at']=recorded
original['retest_evidence']+=';'+report+';evidence/reviews/1.3/round-02/finding-resolution.json;evidence/reviews/1.3/round-02/status-feedback-runtime/result.json;evidence/reviews/1.3/round-02/feedback-runtime/runtime-results.json'
original['notes']+=' 同一event独立关闭；首轮需修改、PC-13计数1及ADR0保持，不新计事件/不同聊天，不代填人工验收。'
rows.append({k:v for k,v in {'event_id':'S13-ROUND02-TOOL-001','story_id':'1.3','issue_type':'独立复验工具路径错误','description':'基线保护清单误列frontend/src/MembershipView.vue，首次捕获报FileNotFoundError','review_id':review,'evidence_path':'evidence/reviews/1.3/round-02/capture-first-failure.log','resolution':'只删除复验工具错误路径，保留正式views/MembershipView.vue保护并重测；产品不改','retest_evidence':'evidence/reviews/1.3/round-02/baseline.json;evidence/reviews/1.3/round-02/input-verification.json','notes':'首次准确失败时刻未测留空；错误摘要从本聊天工具输出转录，非原始进程重定向日志。不是产品缺陷/PC/ADR或done后返工。'}.items()})
save(path,fields,rows)
path,fields,rows=read('work-sessions.csv')
session=base['thread_id']
matches=[r for r in rows if r['story_id']=='1.3' and r['session_id']==session]
assert len(matches)==1
row=matches[0]
row['session_purpose']+='；同聊天fix-001独立复验并关闭原P2'
row['evidence_path']+=';'+report+';evidence/reviews/1.3/round-02/review-session.json'
row['notes']+=f' {recorded} 同一原评审聊天完成round-02，70前端/两路径状态转换及申请回归/原独立触发通过，关闭S13-REVIEW-001，无新增产品问题。准确聊天起止/消息数/分钟未测保持空，首轮需修改不改，不标done。'
save(path,fields,rows)
ids=sorted({r['session_id'] for r in rows if r['story_id']=='1.3' and r['session_id']})
path,fields,rows=read('metrics.csv')
row=next(r for r in rows if r['story_id']=='1.3')
assert row['first_review_result']=='需修改' and row['accepted_at']=='' and row['session_count']=='2'
row['evidence_paths']+=';'+report+';evidence/reviews/1.3/round-02/finding-resolution.json'
row['notes']+=f' {recorded} S13-ROUND-02原评审聊天独立复验通过，原P2关闭；本轮70前端、两路径状态转换/原申请回归/首轮独立原触发通过，无新产品问题。首次需修改、会话2/PC1/ADR0保持，沿原event关闭不重计。人工接受/个人分钟/等待/消息数/返工仍空，review/in-review不变。'
save(path,fields,rows)
path,fields,rows=read('worklog.csv')
assert not any(r['entry_id']=='S13-ROUND-02-OBS' for r in rows)
rows.append({'entry_id':'S13-ROUND-02-OBS','work_item_id':'1.3','story_id':'1.3','condition':'非实验','entry_kind':'active','activity':'原评审聊天fix-001独立复验：交接/原字节核对、70前端及两路径Edge/原触发、问题关闭与报告','started_at':base['observed_at'],'ended_at':recorded,'actual_minutes':'','evidence_path':report,'notes':'仅可靠机器观测范围；更早读取起点、A个人有效投入/外部等待/消息数未分别测量，分钟保持空。不把墙钟区间当个人工时，不实施修复/代填人工验收/开始下一故事。'})
save(path,fields,rows)
resolution={'review_id':review,'event_id':event,'priority':'P2','status':'closed','resolved_at':recorded,'first_review_result':'需修改','conclusion':'fix-001独立复验通过，原问题关闭；当前修复及相关回归范围无新产品发现','requirements':['AC-1.3-03','AC-1.3-09','AC-1.3-10','PC-13'],'fix_location':{'path':'frontend/src/membership.js','line':44,'end_line':45},'evidence':['frontend-after-fix.log','feedback-runtime/waitress/result.json','feedback-runtime/vite/result.json','feedback-runtime/waitress/database-results.json','feedback-runtime/vite/database-results.json','status-feedback-runtime/result.json','status-feedback-runtime/database-result.json','membership-runtime/runtime-results.json','input-verification.json'],'new_product_findings':[],'pc_event_pairs':[[event,'PC-13']],'cumulative_pc_count':1,'cumulative_adr_count':0,'human_acceptance':None,'story_status':'review','spec_status':'in-review','fixture_only':True}
(OUT/'finding-resolution.json').write_text(json.dumps(resolution,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
session_data={'review_id':review,'session_id':session,'previous_round_session_id':json.loads((OUT.parent/'round-01/review-session.json').read_text(encoding='utf-8'))['session_id'],'verified_story_sessions':ids,'observed_from':base['observed_at'],'observed_to':recorded,'accurate_session_started_at':None,'accurate_session_ended_at':None,'message_count':None,'personal_active_minutes':None,'external_wait_minutes':None,'baseline_commit':base['head'],'branch':base['branch'],'source_state':'main未提交；修复及完整故事指纹见input-verification','workflow_skill':'.agents/skills/bmad-code-review/SKILL.md','sequential_no_subagents':True,'conclusion':'通过，关闭S13-REVIEW-001','first_review_result':'需修改','new_product_findings':0,'product_changes_by_reviewer':0,'real_smtp_attempts':0,'personal_database_used':False,'human_acceptance':None,'story_status':'review','spec_status':'in-review','next_story_started':False,'checks_run':[{'command':'npm.cmd --prefix frontend test','result':'70通过/0失败/0跳过','exit_code':0},{'command':'uv run --frozen python scripts/verify_membership_feedback.py --output evidence/reviews/1.3/round-02/feedback-runtime','result':'runtime-results.json生成；两路径各10个观察点passed=true','exit_code':None,'exit_code_note':'首次调用仅读取stdout，未保留返回进程退出字段；不补造；完整产出及两路径断言已复核'},{'command':'uv run --frozen python scripts/verify_membership_runtime.py --output evidence/reviews/1.3/round-02/membership-runtime','exit_code':0,'result':'通过'},{'command':'uv run --frozen python evidence/reviews/1.3/round-02/run_original_trigger.py','exit_code':0,'result':'原同页触发通过，旧提示false，sameComponentRoot=true'}]}
assert session_data['session_id']==session_data['previous_round_session_id']
(OUT/'review-session.json').write_text(json.dumps(session_data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'review':review,'status':'closed','event':event,'first_review':'需修改','story_sessions':len(ids),'pc_count':1,'new_product_findings':0},ensure_ascii=False))

"""Record confirmed review facts and protocol metrics; never changes product/status."""
import csv
from datetime import datetime, timezone, timedelta
import io
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent
zone=timezone(timedelta(hours=8))
recorded=datetime.now(zone).isoformat()
baseline=json.loads((OUT/'baseline.json').read_text(encoding='utf-8'))
discovered=datetime.fromtimestamp((OUT/'status-feedback-runtime/result.json').stat().st_mtime,zone).isoformat()
report='evidence/reviews/1.3/round-01/report.md'
event='S13-REVIEW-001'
review='S13-ROUND-01'

def read_csv(name):
    path=ROOT/'evidence'/name
    with path.open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        return path,reader.fieldnames,list(reader)

def append_csv(name,row):
    path,fields,rows=read_csv(name)
    raw=path.read_bytes()
    newline='\r\n' if b'\r\n' in raw else '\n'
    buffer=io.StringIO(newline='')
    csv.DictWriter(buffer,fields,lineterminator=newline).writerow({k:row.get(k,'') for k in fields})
    path.write_bytes(raw+(b'' if raw.endswith(b'\n') else newline.encode())+buffer.getvalue().encode('utf-8'))

path,fields,issues=read_csv('issues.csv')
assert not any(r['event_id']==event for r in issues)
finding={'id':1,'event_id':event,'review_id':review,'priority':'P2','severity':'medium','verdict':'medium','bucket':'patch','status':'open','source':'sequential-acceptance+state-transition-review','title':'同页重新读取有效资格后仍显示未授予资格的旧成功提示','path':'frontend/src/membership.js','line':49,'end_line':54,'related_locations':[{'path':'frontend/src/membership.js','line':92},{'path':'frontend/src/views/MembershipView.vue','line':44}],'reachable_trigger':'真实首次提交pending后保持P04挂载，以合法隔离fixture准备approved/active/member/profile，再触发focus核实并GET读取','observed_impact':'P04同时显示当前有效/通过和待核对/尚未授予，误导当前结果及下一步；未观察到授权泄露','requirements':['AC-1.3-03','AC-1.3-10','PC-13','EXPERIENCE:Voice and Tone/State Patterns'],'minimum_recommendation':'采用新申请快照时清理或重新生成旧成功notice，并补同一组件pending→approved/active重新读取回归；保留错误/普通输入/未知GET核对及旧响应保护','evidence':['status-feedback-runtime/result.json','status-feedback-runtime/database-result.json','status-feedback-runtime/stale-success-notice.png','status-feedback-probe.log'],'discovered_at':discovered,'discovery_time_basis':'独立反例结果文件首次落盘mtime，不冒充个人点击或首次思考时刻','fixture_only':True,'fixed':False}
rejected=[{'verdict':'false','title':title,'refutation':why} for title,why in [
    ('申请写profile/自授资格','数据层只写当前本人申请；伪造字段拒绝，实际前后库值和bootstrap权限保持。'),
    ('锁后沿用旧版本/资格/关联','BEGIN IMMEDIATE之后重读，独立等待请求403/409且第三连接保持新数据。'),
    ('未知提交自动重放/历史approved推导active','Edge POST一次后GET核对，revoked+approved及重申仍无资格。'),
    ('切回/退出后旧申请回填','sequence/owner/API代次拦截，实际退出后释放旧响应无回填；context时序回归通过。'),
    ('bootstrap本人申请违反head契约','R§3和正式故事允许bootstrap本人事务，正常模式head保护仍在。')]]
(OUT/'findings.json').write_text(json.dumps({'review_id':review,'conclusion':'需修改','independent_findings':1,'findings':[finding],'rejected_candidates':rejected,'pc_event_pairs':[[event,'PC-13']],'adr_conflicts':[],'scope':'完整故事1.3当前适用边界，不宣称全系统NFR或未来真实联动'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
append_csv('issues.csv',{'event_id':event,'story_id':'1.3','discovered_at':discovered,'issue_type':'独立评审产品缺陷（P2）','rule_or_adr_id':'PC-13','description':finding['title'],'review_id':review,'evidence_path':report+';evidence/reviews/1.3/round-01/status-feedback-runtime/result.json;evidence/reviews/1.3/round-01/status-feedback-runtime/database-result.json','resolution':'未修复、未关闭；仅评审记录，后续需明确修复及复验','notes':'单一event关联AC-03/10与PC-13，按event+PC计1，不重复计独立缺陷或PC-08；ADR适用检查0冲突。与S13-SELF-003旧error自检事件区分：此为成功notice跨状态残留。fixture只验申请人结果，不是真实1.4审核/F1。发现时刻取反例文件落盘；未done，不计done后返工。'})
session=baseline['session_id']
_,_,sessions=read_csv('work-sessions.csv')
assert session and not any(r['story_id']=='1.3' and r['session_id']==session for r in sessions)
append_csv('work-sessions.csv',{'work_item_id':'1.3','story_id':'1.3','session_id':session,'session_purpose':'故事1.3首轮新聊天独立顺序代码评审；隔离验证与问题记录，不修复','condition':'非实验','evidence_path':report+';evidence/reviews/1.3/round-01/review-session.json','notes':'与开发聊天不同，无子agent；221后端/64前端/构建及两路径Edge/context/注册回归通过，另实际Edge新反例确认P2需修改。准确会话起止/消息数/A个人有效分钟/等待未测留空；首次落盘不冒充会话开始。不改人工结果、review/in-review或Git索引。'})
_,_,sessions=read_csv('work-sessions.csv')
session_ids=sorted({r['session_id'] for r in sessions if r['story_id']=='1.3' and r['session_id']})
append_csv('worklog.csv',{'entry_id':'S13-ROUND-01-OBS','work_item_id':'1.3','story_id':'1.3','condition':'非实验','entry_kind':'active','activity':'新聊天独立评审：规则/差异/源码核查、隔离测试、P2反例与报告','started_at':baseline['observed_at'],'ended_at':recorded,'evidence_path':report,'notes':'时段仅本轮可靠机器观测窗口，更早规则读取起点未计时；A个人有效投入与等待未分别计时，actual_minutes空缺，不把墙钟时间当个人工时。无修复/人工接受/下一故事。'})
path,fields,metrics=read_csv('metrics.csv')
for row in metrics:
    if row['story_id']=='1.3':
        assert row['accepted_at']=='' and row['first_review_result']==''
        row.update(session_count=str(len(session_ids)),first_review_result='需修改',pc_violation_count='1',adr_conflict_count='0')
        row['evidence_paths']+=';'+report+';evidence/reviews/1.3/round-01/findings.json;evidence/reviews/1.3/round-01/review-session.json'
        row['notes']+=f' {recorded} 首轮新聊天独立顺序评审完成：1项P2 open未修复，需修改；221/64及构建/浏览器回归通过不能抵消新状态转换反例。可核对不同聊天2个。PC1为S13-REVIEW-001+PC-13，ADR适用检查0，不与独立缺陷相加、不重复计AC-03/10；原开发自检历史保留。人工接受/个人分钟/等待/消息数/返工仍空，保持review/in-review，不计5点，不改首轮结果为通过。'
newline='\r\n' if b'\r\n' in path.read_bytes() else '\n'
with path.open('w',encoding='utf-8',newline='') as f:
    writer=csv.DictWriter(f,fields,lineterminator=newline);writer.writeheader();writer.writerows(metrics)
session_data={'review_id':review,'session_id':session,'development_session_id':'01a206f9-ccd0-75a1-bd2d-09987599cd18','distinct_verified_session_ids':session_ids,'observed_from':baseline['observed_at'],'observed_to':recorded,'accurate_session_started_at':None,'accurate_session_ended_at':None,'message_count':None,'personal_active_minutes':None,'external_wait_minutes':None,'head':baseline['head'],'branch':baseline['branch'],'code_state':'原main未提交工作区；准确源码指纹见baseline；非旧HEAD单独代表实现','workflow_skill':'.agents/skills/bmad-code-review/SKILL.md','mode':'顺序独立评审，无子agent，按明确请求覆盖默认并行/问题数下限/修复菜单/自动状态迁移','conclusion':'需修改','finding_ids':[event],'fixed_count':0,'pc_event_pairs':[[event,'PC-13']],'adr_conflict_count':0,'human_acceptance':None,'story_status':'review','spec_status':'in-review','real_smtp_attempts':0,'personal_database_used':False,'product_sources_changed':False,'next_story_started':False}
(OUT/'review-session.json').write_text(json.dumps(session_data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'review':review,'conclusion':'需修改','independent_findings':1,'pc_event_pairs':1,'adr_conflicts':0,'verified_story_sessions':len(session_ids),'personal_minutes':None},ensure_ascii=False))

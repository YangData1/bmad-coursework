"""追加真实首轮评审记录；不改应用、状态或已封存历史。只可执行一次。"""
import csv
from datetime import datetime, timezone, timedelta
import hashlib
import io
import json
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parents[4]
D=Path(__file__).parent
OUT=D/'findings.json'
if OUT.exists(): raise RuntimeError('本轮已记录，拒绝重复追加。')
now=datetime.now(timezone(timedelta(hours=8))).isoformat()
session=json.loads((D/'review-session.json').read_text(encoding='utf-8'))
findings=[
 {'event_id':'S12-REVIEW-001','severity':'P2','verdict':'medium','bucket':'patch','status':'open',
  'title':'登录后context在途切走/切回导致P01持续checking禁用',
  'source':'edge-case-hunter+verification-gap+acceptance-auditor（本评审者顺序执行）',
  'location':{'file':'frontend/src/App.vue','start':12,'end':14},
  'related_locations':['frontend/src/auth.js:27/34/61/78-81','frontend/src/views/LoginView.vue:38-44'],
  'requirements':['AC-1.2-08','AC-1.2-09','T§3.2','PC-08','PC-13'],
  'pc_ids':['PC-08','PC-13'],'adr_ids':[],
  'evidence':['context-return-module.json','context-return-retest-01/result.json','context-return-retest-01/stuck-login.png'],
  'proposed_minimum':'busy期间标记待核实，操作settle后完成新context核实和遮挡终态；不接收旧响应、不重放密码。'},
 {'event_id':'S12-REVIEW-002','severity':'P3','verdict':'low','bucket':'patch','status':'open',
  'title':'默认首页仍称密码登录尚未交付',
  'source':'acceptance-auditor+verification-gap（本评审者顺序执行）',
  'location':{'file':'frontend/src/views/SetupView.vue','start':26,'end':26},
  'requirements':['故事1.2范围/P01-P05闭环','EXPERIENCE Voice and Tone'],
  'pc_ids':[],'adr_ids':[],
  'evidence':['home-copy-first/result.json','home-copy-first/home.png'],
  'proposed_minimum':'直接校正已交付功能说明；保留bootstrap共享/管理尚未开放边界。'},
]
OUT.write_text(json.dumps({'recorded_at':now,'review_id':'S12-ROUND-01','verdict':'需修改',
 'independent_new_chat':True,'sequential_no_subagents':True,'findings':findings,'rejected':[],
 'fixed_count':0,'pc_event_pair_count':2,'adr_conflict_count':0,'human_acceptance':None},ensure_ascii=False,indent=2),encoding='utf-8')

def append_row(relative,row):
    path=ROOT/relative
    with path.open('r',encoding='utf-8-sig',newline='') as f:
        fields=next(csv.reader(f))
    stream=io.StringIO(newline='')
    csv.DictWriter(stream,fieldnames=fields,lineterminator='\r\n').writerow(row)
    with path.open('ab') as f:f.write(stream.getvalue().encode('utf-8'))

base_evidence='evidence/reviews/1.2/round-01/'
append_row('evidence/work-sessions.csv',dict(work_item_id='1.2',story_id='1.2',session_id=session['thread_id'],
 session_purpose='故事1.2首轮新聊天独立顺序代码评审；仅记录不修复',condition='非实验',
 started_at='',ended_at='',message_count='',evidence_path=base_evidence+'review-session.json;'+base_evidence+'report.md',
 notes='与开发聊天不同；无子agent。实际执行179后端/35前端/构建及Waitress/Vite Edge、注册回归；发现P2/P3各1项未修复。首次落盘不是会话起点；准确起止/消息数/A投入等待未可靠测量，留空。review/in-review保持，无人工接受/提交推送。'))
append_row('evidence/worklog.csv',dict(entry_id='S12-REVIEW-OBS-001',work_item_id='1.2',story_id='1.2',condition='非实验',
 entry_kind='active',activity='首轮独立评审：原始契约/完整差异指纹、实际代码、测试/Edge/时序复现及证据整理',
 started_at=session['recorded_at'],ended_at=now,actual_minutes='',evidence_path=base_evidence+'report.md',
 notes='仅AI协作首次落盘至本次记录的观测范围，更早阅读起点缺测。A个人有效投入/外部等待及准确聊天起止未单独计时；分钟留空，不按墙钟或故事点推算。不是开发修复、done后返工或人工验收。'))
for finding in findings:
    p=D/finding['evidence'][0]
    observed=datetime.fromtimestamp(p.stat().st_mtime,timezone(timedelta(hours=8))).isoformat()
    append_row('evidence/issues.csv',dict(event_id=finding['event_id'],story_id='1.2',discovered_at=observed,
     issue_type='独立评审产品缺陷（'+finding['severity']+'）',rule_or_adr_id=';'.join(finding['pc_ids']),
     description=finding['title'],review_id='S12-ROUND-01',evidence_path=base_evidence+'report.md;'+base_evidence+finding['evidence'][0],
     resolution='未修复；待后续明确修复委托',resolved_at='',retest_evidence='',
     notes='时间取本轮首次对应证据落盘时刻，不冒称最初发现/个人操作时刻。'+('同一event分别关联PC-08/PC-13计2个event+PC对，不增加独立缺陷数；未认定ADR偏离。' if finding['pc_ids'] else '普通界面集成文案遗漏，不自动计PC违反/ADR冲突。')+'保持review；人工接受留空。'))
append_row('evidence/issues.csv',dict(event_id='S12-REVIEW-TOOL-001',story_id='1.2',discovered_at='',
 issue_type='评审工具问题',rule_or_adr_id='',description='首次指纹打印因GBK不能编码唯一无关根文件名而失败，UTF-8只读重跑成功',
 review_id='S12-ROUND-01',evidence_path=base_evidence+'review-session.json;'+base_evidence+'input-verification.json',
 resolution='只读脚本改UTF-8输出后成功；未改变送审输入',resolved_at='',retest_evidence=base_evidence+'input-verification.json',
 notes='原始失败仅在本聊天工具输出；准确时刻未可靠记录，留空。不伪造原始文件；非产品缺陷/PC/ADR事件，不计返工。'))
append_row('evidence/issues.csv',dict(event_id='S12-REVIEW-TOOL-002',story_id='1.2',discovered_at='',
 issue_type='评审工具问题',rule_or_adr_id='',description='context复现runner首次根路径多上溯一级导致导入verify_runtime失败',
 review_id='S12-ROUND-01',evidence_path=base_evidence+'context-return-first.log;'+base_evidence+'context-return-runner-first-source.txt',
 resolution='仅修正评审runner项目根并改用新输出目录，成功复现产品问题；非产品修复',resolved_at='',
 retest_evidence=base_evidence+'context-return-retest-01/result.json',
 notes='失败日志/首次源码保留，重测不覆盖。准确最初时刻未测留空；非产品缺陷/PC/ADR事件，不计返工。'))

path=ROOT/'evidence/metrics.csv'
raw=path.read_bytes(); lines=raw.splitlines(keepends=True)
header=next(csv.reader([lines[0].decode('utf-8-sig')]))
indices=[i for i,line in enumerate(lines) if line.startswith(b'1.2,')]
assert len(indices)==1
index=indices[0]
row=dict(zip(header,next(csv.reader([lines[index].decode('utf-8')]))))
assert not row['first_review_result']
row.update(session_count='2',first_review_result='需修改',pc_violation_count='2',adr_conflict_count='0')
row['evidence_paths']+=';'+base_evidence+'report.md;'+base_evidence+'findings.json;'+base_evidence+'review-session.json'
row['notes']+=' '+now+' 首轮新聊天独立顺序评审完成：2个独立缺陷（P2/P3各1项）均open，未修复；179/35及构建、隔离Edge/注册回归通过不能抵消新增context时序反例。不同故事会话共2个；PC计数2为同一S12-REVIEW-001关联PC-08/PC-13的event+PC对，ADR0，不与普通缺陷数相加。接受/分钟/等待/消息数/返工仍缺测留空；保持review/in-review，不计5点，不改首轮需修改。'
stream=io.StringIO(newline='');csv.DictWriter(stream,fieldnames=header,lineterminator='\r\n').writerow(row)
lines[index]=stream.getvalue().encode('utf-8');path.write_bytes(b''.join(lines))

decision=ROOT/'decision-log.md'
current=decision.read_text(encoding='utf-8')
assert '## D-136 ' in current and '## D-137 ' not in current
append='''
## D-137 2026-11-23 明确委托故事1.2新聊天独立评审，仅记录不修复

- **决定类型**：用户本轮明确评审授权及过程边界；不是新业务/架构/规则批准、技术否决或人工接受。
- **用户实际要求**：以ff10927b0a1a5063864b91fe88a4106eacad82e3及完整未提交工作区为范围，使用已安装bmad-code-review，重新读取原规则/故事/契约并核对149项送审输入和未跟踪文件；中文、每轮最多三问、顺序无子agent。实际执行锁定测试、隔离临时库/MockSMTP Edge；只评审和记录，问题留后续明确修复，不标done、不提交推送、不进入下一故事。
- **实际执行与结论**：新聊天ID及首次落盘观测见evidence/reviews/1.2/round-01/review-session.json；送审149项摘要/ZIP/补丁及保护项一致。本轮179后端/35前端/构建、Waitress/Vite Edge和注册回归通过；另独立复现1项P2登录后context切回卡在checking，以及1项P3首页仍称登录未交付，首轮结论需修改，均未修复。实际证据/原始依据/分级见round-01/report.md；工具失败与产品缺陷分别保留。
- **采用边界**：按本轮用户要求覆盖技能并行子agent、凑问题下限、重复范围/修复菜单及自动done/in-progress；保留原生review、规格in-review、1.1 done、T-02未开始及1.7/2.1冻结。没有修改规则正文、迁移、锁或产品代码，没有真实邮件/个人数据库操作；A接受及个人工时缺测留空。
- **理由归属**：用户明确开发自检不能当独立评审；未另述技术理由。以上缺陷结论属于评审者证据判断，不写成A已认可问题或批准修复。
'''
with decision.open('ab') as f:f.write(append.replace('\n','\r\n').encode('utf-8'))
session['review_recorded_at']=now
session['verdict']='需修改；P2/P3各1项，未修复'
session['review_scope']='全部149项送审输入；原始需求/代码/自动测试/独立Edge反例'
(D/'review-session.json').write_text(json.dumps(session,ensure_ascii=False,indent=2),encoding='utf-8')
# 技能要求的运行时输入放临时目录；不递归修改起始送审包。
temp=Path(json.loads((D/'input-verification.json').read_text(encoding='utf-8'))['temp_diff']).parent
shutil.copyfile(ROOT/'evidence/reviews/1.2/new-review-request.md',temp/'claims.md')
print(json.dumps({'recorded_at':now,'verdict':'需修改','findings':2,'fixed':0,'sessions':2,'pc_pairs':2,'adr_conflicts':0,
 'status_preserved':'review/in-review','decision':'D-137'},ensure_ascii=True))

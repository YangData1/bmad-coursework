"""沿原event_id接续复验关闭，不改首轮证据或产品代码。"""
import csv
from datetime import datetime, timezone, timedelta
import io
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
D=Path(__file__).parent
OUT=D/'finding-resolution.json'
if OUT.exists(): raise RuntimeError('本轮已记录，拒绝重复。')
now=datetime.now(timezone(timedelta(hours=8))).isoformat()
session=json.loads((D/'review-session.json').read_text(encoding='utf-8'))
assert session['same_review_chat_as_round01']
for folder in ['waitress','vite']:
    r=json.loads((D/'context-return'/folder/'result.json').read_text(encoding='utf-8'))
    assert not r['expectedBefore'] and len(r['checks'])==5 and len(r['homes'])==2
    assert all(c['recoveredWithoutRefresh'] and not c['during']['personal'] and c['during']['mask'] for c in r['checks'])
resolutions=[
    {'event_id':'S12-REVIEW-001','severity':'P2','status':'closed','resolved_at':now,
     'basis':['AC-1.2-08','AC-1.2-09','PC-08','PC-13','T§3.2'],
     'verification':'两路径各5场景，准确延迟POST之后context；废旧/新GET/POST一次，失败与再次挂起可键盘核对、不刷新恢复。',
     'evidence':['context-return/waitress/result.json','context-return/vite/result.json','frontend-first.log']},
    {'event_id':'S12-REVIEW-002','severity':'P3','status':'closed','resolved_at':now,
     'basis':['故事1.2可运行范围','EXPERIENCE Voice and Tone'],
     'verification':'两路径首页/别名共4次页面读取，已交付能力说明准确，bootstrap共享/管理关闭保留。',
     'evidence':['context-return/waitress/result.json','context-return/vite/result.json']},
]
OUT.write_text(json.dumps({'review_id':'S12-ROUND-02','recorded_at':now,'verdict':'通过；关闭原两项',
 'first_review_result_preserved':'需修改','resolutions':resolutions,'new_findings':[],
 'new_pc_events':0,'new_adr_conflicts':0,'product_edits_by_reviewer':0,'human_acceptance':None},ensure_ascii=False,indent=2),encoding='utf-8')

def modify_row(relative,key_field,key,update):
    path=ROOT/relative
    lines=path.read_bytes().splitlines(keepends=True)
    fields=next(csv.reader([lines[0].decode('utf-8-sig')]))
    hits=[]
    for i,line in enumerate(lines[1:],1):
        values=next(csv.reader([line.decode('utf-8')]))
        if not values:continue
        assert len(values)==len(fields),(relative,i)
        row=dict(zip(fields,values))
        if row[key_field]==key:hits.append((i,row))
    assert len(hits)==1,(relative,key)
    i,row=hits[0];update(row)
    output=io.StringIO(newline='')
    csv.DictWriter(output,fieldnames=fields,lineterminator='\r\n').writerow(row)
    lines[i]=output.getvalue().encode('utf-8')
    path.write_bytes(b''.join(lines))

base='evidence/reviews/1.2/round-02/'
for r in resolutions:
    def close(row):
        assert not row['resolved_at']
        row['resolution']+='；'+now+' S12-ROUND-02同一评审聊天独立复验通过并关闭'
        row['resolved_at']=now
        row['retest_evidence']+=';'+base+'report.md;'+base+'finding-resolution.json;'+base+'context-return/waitress/result.json;'+base+'context-return/vite/result.json'
        row['notes']+=' 本轮沿同一event关闭；首轮发现/需修改和开发修复历史保留，不增加同一PC/ADR计数或不同聊天数，不代填A人工接受。'
    modify_row('evidence/issues.csv','event_id',r['event_id'],close)

def metric(row):
    assert row['first_review_result']=='需修改' and row['session_count']=='2'
    assert row['pc_violation_count']=='2' and row['adr_conflict_count']=='0' and not row['accepted_at']
    row['evidence_paths']+=';'+base+'report.md;'+base+'finding-resolution.json;'+base+'review-session.json'
    row['notes']+=' '+now+' S12-ROUND-02同一评审聊天独立复验通过，关闭原P2/P3；45前端/179后端、构建、两路径各5个context时序及原登录/注册回归通过，修复范围无新问题。首轮仍需修改、不同会话2、累计PC2/ADR0保持，不重复计同一事件。review/in-review及人工接受/分钟/等待/消息数/返工空缺保持，不计5点。'
modify_row('evidence/metrics.csv','story_id','1.2',metric)

def work_session(row):
    row['session_purpose']+='；同聊天fix-001独立复验并关闭原两项'
    row['evidence_path']+=';'+base+'report.md;'+base+'review-session.json'
    row['notes']+=' '+now+' 同一评审聊天完成round-02，原两项复验关闭，首轮需修改不变；无新增独立会话、子agent、个人工时或人工接受，原起止/分钟缺测继续空缺。'
modify_row('evidence/work-sessions.csv','session_id',session['thread_id'],work_session)

path=ROOT/'evidence/worklog.csv'
with path.open(encoding='utf-8',newline='') as f:
    fields=next(csv.reader(f))
row=dict(entry_id='S12-REVIEW-OBS-002',work_item_id='1.2',story_id='1.2',condition='非实验',entry_kind='active',
 activity='原评审聊天复验fix-001：完整指纹/增量与调用路径、45/179测试、精确context及原登录注册回归、关闭记录',
 started_at=session['recorded_at'],ended_at=now,actual_minutes='',evidence_path=base+'report.md',
 notes='仅本轮首次落盘观测至记录截止，非最早读取/准确聊天起止或A个人工时；个人有效投入/外部等待未测，分钟留空。与首轮/开发修复分段，不新增不同聊天、PC事件或done后返工。')
output=io.StringIO(newline='');csv.DictWriter(output,fieldnames=fields,lineterminator='\r\n').writerow(row)
with path.open('ab') as f:f.write(output.getvalue().encode('utf-8'))
session.update(recorded_result_at=now,verdict='通过；关闭原两项，修复/相关回归范围无新问题',new_findings=0,new_pc_events=0,new_adr_conflicts=0)
(D/'review-session.json').write_text(json.dumps(session,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'review':'S12-ROUND-02','verdict':'pass','closed':[r['event_id'] for r in resolutions],
 'first_review':'需修改','session_count':2,'status':'review/in-review','recorded_at':now},ensure_ascii=True))

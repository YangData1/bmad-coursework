"""第三轮独立复验记录。只修改当前文档/CSV，保护源码、历史证据与人工验收。"""
import csv
from datetime import datetime,timezone,timedelta
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess

ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent
PREFIX=OUT.relative_to(ROOT).as_posix()
audit=json.loads((OUT/'input-audit.json').read_text(encoding='utf-8'))
manifest_path='evidence/reviews/1.4/fix-002/delivery-02/manifest.json'
delivery=json.loads((ROOT/manifest_path).read_text(encoding='utf-8'))
now=datetime.now(timezone(timedelta(hours=8))).isoformat()
env=os.environ.copy();env['GIT_OPTIONAL_LOCKS']='0'
def git(*args):return subprocess.check_output(['git','-c','core.quotePath=false',*args],cwd=ROOT,env=env,stderr=subprocess.PIPE)
def fp(path):
 body=(ROOT/path).read_bytes()
 return dict(path=path,bytes=len(body),sha256=hashlib.sha256(body).hexdigest())
def write_json(name,value):
 path=OUT/name;assert not path.exists(),name
 path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def current_match(entry):
 current=fp(entry['path'])
 return current['bytes']==entry['bytes'] and current['sha256']==entry['sha256']

# 写记录前重新核对全部输入，避免复跑期间漂移。
assert all(current_match(e) for e in delivery['files']+delivery['derived'])
assert fp(manifest_path)['sha256']==audit['manifest_sha256']
assert not git('diff','--cached','--raw') and git('rev-parse','HEAD').decode().strip()==audit['head']
for name in ['selection-01','retry-boundary-01']:
 result=json.loads((OUT/name/'results.json').read_text(encoding='utf-8'))
 assert len(result['modes'])==2 and all(m['third_connection_checked'] for m in result['modes'])
 for mode in ['demo','development']:
  r=json.loads((OUT/name/mode/'edge/result.json').read_text(encoding='utf-8'))
  assert r['oldDraftSaved'] is False and r['emptySubmit']['posts']==1
  assert r['reselected']['decision']=='' and r['lastAttempt']['status']==200
  assert r['lastAttempt']['request']['expected_version']==3 and r['saved']['application']['version']==4
  assert r['lastAttempt']['request']['reason']==r['saved']['application']['reason']
for mode in ['demo','development']:
 r=json.loads((OUT/'original-fix-01'/mode/'edge/result.json').read_text(encoding='utf-8'))
 assert r['outcome']=='passed' and r['unhandled']==[] and r['homeNav']==r['membersNav']==['管理']
runtime=json.loads((OUT/'runtime-01/results.json').read_text(encoding='utf-8'))
assert len(runtime['modes'])==2 and all(m['restart_persistent'] for m in runtime['modes'])
model=json.loads((OUT/'independent-state-result.json').read_text(encoding='utf-8'))
assert len(model['observations'])==5 and all(e['result']=='passed' for e in model['observations'])

resolution=dict(review_id='S14-ROUND-03',recorded_at=now,result='通过',issue='S14-REVIEW-004',priority=2,status='closed',closed_at=now,
 evidence=['selection-01/demo/edge/result.json','selection-01/development/edge/result.json','selection-01/results.json','retry-boundary-01/demo/edge/result.json','retry-boundary-01/development/edge/result.json','retry-boundary-01/results.json','independent-state-result.json','frontend.log'],
 actual='两模式真实v1→SQLite503→同版本恢复→另一管理会话拒绝v2→本人补正pending v3→列表重选，清旧决定/原因并提示重新核对；空决定不POST，人工重填新原因才手动保存v4。retry先读新版再重新填写的边界同样通过；第三连接账号/profile/head及其他账号保持。',
 original_findings_001_003='round-02关闭保持；本轮两模式复验条件仍通过',new_findings=[],open_product_findings=0,
 product_changes_by_reviewer=0,first_review_result='需修改，保持round-01原件；round-02需修改保持',
 human_acceptance=None,accepted_at=None,story_status='review',spec_status='in-review')
write_json('finding-resolution.json',resolution)
write_json('findings.json',dict(review_id='S14-ROUND-03',result='通过',new_findings=[],open_product_findings=0,closed_this_round=['S14-REVIEW-004'],closed_prior_round=['S14-REVIEW-001','S14-REVIEW-002','S14-REVIEW-003'],rejected=[],fixed_by_reviewer=0))
write_json('verification-summary.json',dict(recorded_at=now,frontend=dict(passed=118,failed=0,skipped=0,log='frontend.log'),build=dict(exit_code=0,log='build.log'),
 new_version_entries=dict(select='selection-01/results.json',retry='retry-boundary-01/results.json',modes=['demo','development'],real_sqlite_busy=True,independent_browser_profiles_per_mode=3,empty_decision_no_post=True,new_manual_reason_saved_v4=True),
 original_fixes='original-fix-01/results.json',normal_runtime='runtime-01/results.json',independent_model=dict(source='evidence/reviews/1.4/round-02/independent-state-probe.mjs',sha256=fp('evidence/reviews/1.4/round-02/independent-state-probe.mjs')['sha256'],result='independent-state-result.json',cases=5),
 backend_full_301_rerun=False,backend_membership_35_rerun=False,idna7_rerun=False,auth_context_script_rerun=False,
 note='后端/auth/迁移/锁/规则源码未改；历史后端35/301、IDNA和准确登录context只按原证据引用，不冒称本轮执行。'))
write_json('tooling-history.json',dict(recorded_at=now,review_tool_failures=[],
 adaptations='复用fix-002工具时仅将Python输出边界改为round-03；探针原字节保持，tool-adaptations.json可核对。',
 preserved_developer_failures=['fix-002/frontend-before-01.log：修前106通过/7失败','fix-002/frontend-boundary-before-01.log：117通过/1失败','fix-002/edge-before-01.log：系统Python缺依赖','fix-002/final-check-tool-01.json：冻结标签选择器误匹配'],
 labels='复用工具中developer-check-passed和independent_recheck:false固定字段保持；本轮实际执行/独立性以原评审聊天、新轮路径和指纹证明，不改工具结果。'))

report='''# 故事1.4第三轮独立复验

**结论：通过。S14-REVIEW-004独立复验关闭，未发现新增产品问题；原001—003关闭保持。** 这只是本次修复及相关回归的技术复验通过。规格仍in-review、原生故事仍review，A本人检查/最终接受空，累计已验收23点，不计本故事8点。

原评审聊天`01a20805-5805-7dd1-887d-633c743a0bb4`顺序复验，无子agent。本轮首次可靠落盘观测为{start}，本次记录为{end}（Asia/Shanghai），不是个人工时、用户点击或准确聊天起止。首轮和第二轮“需修改”、原报告/问题/反例全部保持原字节，未倒改首次通过率。

## 输入和修复范围

已读取最新[复验请求](../fix-002/recheck-request-02.md)、[最终修复报告](../fix-002/report-02.md)、fix-only-02、完整source.patch、当前源码/新增测试及Edge探针；重读根AGENTS和完整项目规则主文，沿正式1.4/AC07—11、授权/版本契约与EXPERIENCE普通输入/身份/失败规则核对。前两轮已载入的正式契约仍适用，规则的历史进度按当前跟踪接续。

真实HEAD/main和本地origin/main均为`289a9a443a31e95a308a2eacaad70b3f2e02b939`，1.4及修复仍是完整未提交工作区，索引空。最新`fix-002/delivery-02/manifest.json` SHA-256为`a3e4341f1c2b39ce2d6098a92e353867ddba9f4978fd591a65437b8e90fba194`。962条输入/派生文件的原字节大小/SHA-256全部匹配，无额外或缺失修改；前两轮清单内274条文件匹配，round-02 manifest自身另核。完整补丁（含未跟踪）和本次增量均独立在临时目录重放一致，原字节核验与CRLF/LF规范化后的重放比较分开记录，见[input-audit.json](input-audit.json)。

与round-02相比已有源码仅`membership-review.js`、恢复测试和差异采集工具变化，另有4份fix-002探针新增；产品只改审核草稿状态模块。当前采用账号ID+申请version+当时资格绑定，目标快照经adoptTarget统一检查，select/load读到新版本或已处理状态先清旧决定/原因/字段；retry清旧草稿后重新采纳当前pending快照，使重新填写的新决定仍可提交。submit再次检查绑定，成功后展示真实已保存结果。

后端、auth.js、导航修复、迁移0001—0004/SQL LF、锁及规则保持。本轮没有修改产品/产品测试/开发工具；仅新增评审证据并更新当前记录文档/CSV。

## 004原触发与新增边界

| 独立复验路径 | 预期与本轮实际 | 证据 |
| --- | --- | --- |
| 原004列表重选 | 原API注册/登录/申请及T-02真实CLI→v1填写未通过→真实SQLite写锁503→GET重核恢复同版本草稿/列表→另一合法管理会话拒绝v2→本人P04读原因并补正pending v3→原页同账号列表重选。两模式均清空决定、不显示旧原因，并提示版本已变/重新核对 | [demo逐请求](selection-01/demo/edge/result.json)、[Vite逐请求](selection-01/development/edge/result.json)、[截图](selection-01/demo/edge/new-version-draft-cleared.png) |
| 新版空决定与重新填写 | 清空后点击保存仅字段提示，审核POST仍1次（原503），没有自动重放。重新选择未通过/填写新原因后手动保存，实际第2次POST带expected_version=3及新原因，返回200，落库rejected v4 | [空决定截图](selection-01/demo/edge/new-version-requires-new-decision.png)、[保存截图](selection-01/demo/edge/new-decision-saved-as-v4.png)、[第三连接](selection-01/results.json) |
| retry先读新版 | 确定503后先由另一会话拒绝/本人补正到v3，再通过主动核对入口读取新版；旧草稿清空，空决定无POST，新填写可正常提交v3→v4。开发117/1遗漏的绑定静默拦截不再出现 | [demo](retry-boundary-01/demo/edge/result.json)、[Vite](retry-boundary-01/development/edge/result.json)、[第三连接](retry-boundary-01/results.json) |
| 同版本输入保留 | 原恢复后再次select同版本保留完整未保存原因，只1次POST；5组原独立响应式模型（3类确定拒绝及retry/select新版对照）全部通过 | selection两模式sameVersion字段；[独立模型](independent-state-result.json) |
| 同根因入口/晚响应 | 118项全量测试覆盖普通编辑/503恢复后select和load读新版、同账号已处理、同版本状态/资格变化、详情读失败后换入口、同账号旧响应晚到、新版重新填写与提交；均通过 | [frontend.log](frontend.log) |

列表与retry两条Edge路径各使用3个独立浏览器配置、两个正常模式。只有真实SQLite锁超时是故障前置；拒绝/本人补正/重新选择/保存均走真实业务，不使用状态fixture或模拟BUSY响应替代004。第三连接确认新原因而非旧原因持久保存，账号资格仍none，profile/head及其他账号保持。稳定Edge158.0.4370.33，1280×720/100%；正常runtime另实跑1440/640窗口、键盘及长文本。

004按同一event+PC13关闭，不新增或扣减历史PC计数；该事件的首个发现/原反例保持在round-02。结构化决定见[finding-resolution.json](finding-resolution.json)。本轮没有待修复产品问题或未经验证强列的问题。

## 原关闭条件与正常回归

原001同版本确定失败恢复/尚未保存提示、002非busy临时空账号无未处理Promise异常、003 P09/P10管理导航，均在本轮两模式实跑通过。两模式unhandled数组为空，管理导航恰为“管理”；真正生命周期暂停清草稿、失权清管理内容并原Cookie403、版本/状态改变不套旧决定仍符合。正向普通admin/降级仅沿用明确隔离fixture，不冒充真实任免业务。见[原保护汇总](original-fix-01/results.json)、[demo](original-fix-01/demo/edge/result.json)、[Vite](original-fix-01/development/edge/result.json)。

正常runtime两模式再次完整执行原API虚构前置→停止bootstrap→真实交互CLI→真实通过/拒绝→本人原因/原会话P04/P05→补正重审→未知提交先核对三对象/一次POST→旧响应/身份提醒/退出后退→重启持久保持。原pending旧提示清理、当前资格与申请结果区分、键盘/三种窗口、长文本保持。见[runtime汇总](runtime-01/results.json)、[demo](runtime-01/demo/edge/results.json)、[Vite](runtime-01/development/edge/results.json)。未用空共享入口证明全系统NFR。

## 实际命令与未执行范围

- `npm.cmd --prefix frontend test`：118通过，0失败/跳过，见[日志](frontend.log)。
- `npm.cmd --prefix frontend run build`：成功，见[日志](build.log)。
- `uv run --frozen python evidence/reviews/1.4/round-03/run_selection_fix.py …/selection-01`：两模式原004流程通过。
- `uv run --frozen python evidence/reviews/1.4/round-03/run_selection_boundary.py …/retry-boundary-01`：两模式新版retry重新填写提交通过。
- `node evidence/reviews/1.4/round-02/independent-state-probe.mjs …/independent-state-result.json`：5组本聊天原独立模型通过，原脚本未改。
- `uv run --frozen python scripts/verify_review_fix.py --output …/original-fix-01`及`verify_review_runtime.py --output …/runtime-01`：两模式原保护与正常链路/重启通过。

本轮未重跑全301后端、35项后端审核、IDNA7组、完整旧注册/本人申请/准确登录context专用脚本；这些源码未改，沿round-01/02原独立证据引用，不冒称本轮执行。当前118前端包括相关输入和身份保护，正常runtime包含本次所需真实注册/申请/审核联动；没有把模拟测试或截图当人工验收。

未来1.5/1.6、E1-R1—R4尚未引入的真实撤销/登记/任免交接、完整共享NFR-1正向对照/全入口矩阵、NFR-2三十轮、未来全系统恢复、现实管理员/使用者参与及价值仍待原故事。个人库/秘密配置未读写、真实SMTP 0，全部新写入在被忽略的隔离临时副本/MockSMTP中；随机工具口令只在私有文件/子进程内存，不进证据/Git。

## 证据真实性与记录

本轮新工具没有失败。复验工具另存round-03，Python仅将允许输出边界由fix-002改为round-03，JavaScript探针原字节复制，见[来源及改动指纹](tool-adaptations.json)。固定developer-check-passed/independent_recheck:false标签保留；独立性由原评审聊天、新轮路径、真实执行与指纹证明，不直接采纳开发结论。

开发修前106/7、新增retry边界117/1、系统Python缺依赖及最终冻结标签检查工具错误均在fix-002原件保留；round-01/02失败/反例/问题及关闭历史不覆盖。本轮技术复验通过没有抹去这些历史，也不改首轮/第二轮“需修改”。

规格只勾选004技术关闭并追加本轮入口；README/当前计划/准备与CSV仅按实际记录。原生review/in-review及A人工接受空保持；两个故事聊天不因第三轮复验新增计数，历史PC7/ADR0保持，个人有效分钟/等待/准确消息数及done后返工缺测留空。没有暂存、提交、推送或开始下一故事。当前复验边界/原证据保持和指纹另见final-checks.json/current-manifest.json；manifest不散列自身，无新ZIP/递归补丁包。
'''
report=report.replace('{start}',audit['recorded_at']).replace('{end}',now)
assert not (OUT/'report.md').exists();(OUT/'report.md').write_text(report,encoding='utf-8')

allowed=['README.md','_bmad-output/implementation-artifacts/spec-1-4-membership-review.md','_bmad-output/implementation-artifacts/sprint-plan.md','_bmad-output/implementation-artifacts/preparation-tasks.md','evidence/issues.csv','evidence/metrics.csv','evidence/work-sessions.csv','evidence/worklog.csv']
spec_path=ROOT/'_bmad-output/implementation-artifacts/spec-1-4-membership-review.md'
original_spec=spec_path.read_bytes();spec=original_spec
needle=b'- [ ] [Review][Patch][P2] S14-REVIEW-004';assert spec.count(needle)==1
spec=spec.replace(needle,b'- [x] [Review][Patch][P2] S14-REVIEW-004')
spec+=('\n\n## 第三轮独立复验接续\n\n'+now+' 原评审聊天完成round-03，S14-REVIEW-004独立复验通过并关闭；列表重选及retry读取新版均清旧决定/原因、提示重新核对，空决定无POST，重新填写后实际手动保存v4；同版本保留输入。118前端/构建、两模式原004/新增retry边界、原001—003保护和正常审核runtime/重启通过，未发现新增产品问题。未重跑后端35/301、IDNA及准确登录context专项，不冒称本轮执行。\n\n[第三轮报告](../../evidence/reviews/1.4/round-03/report.md)、[关闭004](../../evidence/reviews/1.4/round-03/finding-resolution.json)。原首轮和第二轮需修改、原三项关闭及全部历史原件保持。全部评审问题现已技术关闭；规格in-review/原生review、A本人检查/接受空、累计23点及冻结1.7/2.1保持，不自动进入下一故事或Git写入。\n').encode('utf-8')
spec_path.write_bytes(spec)
readme=ROOT/'README.md';body=readme.read_bytes()
firstline=body.splitlines()[2]
assert firstline.startswith('**故事1.4第二轮独立复验仍需修改'.encode('utf-8'))
new=firstline.replace(firstline.split(b'**',2)[1],'故事1.4第三轮独立复验通过，004已关闭，原三项关闭保持；当前review，等待A本人检查及明确接受。首轮/第二轮需修改保留。'.encode('utf-8'))
body=body.replace(firstline,new,1)
anchor='- [第二轮独立复验报告]'.encode('utf-8');assert body.count(anchor)==1
body=body.replace(anchor,('- [第三轮独立复验通过](evidence/reviews/1.4/round-03/report.md)、[004关闭及证据](evidence/reviews/1.4/round-03/finding-resolution.json)：新版清旧草稿、同版本保留、新填写可提交；118前端/构建及两模式相关Edge/runtime通过，未发现新增问题。人工接受不由技术通过推定。\n').encode('utf-8')+anchor)
readme.write_bytes(body)
note=('\n'+now+' 故事1.4第三轮独立复验通过：原评审聊天01a20805-5805-7dd1-887d-633c743a0bb4关闭S14-REVIEW-004，原001—003关闭保持，无新增产品问题。118前端/构建、两模式列表重选/新版retry重填、原三项保护及正常审核runtime/重启通过；报告evidence/reviews/1.4/round-03/report.md。未改产品、未重跑后端35/301/IDNA/context专项；原首轮/第二轮需修改及历史原件保持。规格in-review/原生review、A人工检查/接受空、累计23点、2会话/PC7/ADR0、16条backlog和冻结1.7/2.1保持，不开始下一故事或Git写入。\n').encode('utf-8')
for name in ['sprint-plan.md','preparation-tasks.md']:
 with (ROOT/'_bmad-output/implementation-artifacts'/name).open('ab') as f:f.write(note)

def update_csv(name,predicate,updates):
 path=ROOT/'evidence'/name;raw=path.read_bytes()
 reader=csv.DictReader(io.StringIO(raw.decode('utf-8'),newline=''));rows=list(reader)
 matches=[r for r in rows if predicate(r)];assert len(matches)==1,(name,len(matches))
 old=matches[0];row=old.copy();row.update(updates(old))
 # 精确匹配整行而非非唯一story/work_item键，保留其余历史原字节。
 targets=[line for line in raw.splitlines(keepends=True) if next(csv.reader([line.decode('utf-8')]))==[old[k] for k in reader.fieldnames]]
 assert len(targets)==1,(name,len(targets))
 buf=io.StringIO(newline='');csv.DictWriter(buf,fieldnames=reader.fieldnames,lineterminator='\n').writerow(row)
 path.write_bytes(raw.replace(targets[0],buf.getvalue().encode('utf-8'),1))
def append_csv(name,row):
 path=ROOT/'evidence'/name
 with path.open(encoding='utf-8',newline='') as f:header=next(csv.reader(f))
 assert set(row)==set(header)
 buf=io.StringIO(newline='');csv.DictWriter(buf,fieldnames=header,lineterminator='\n').writerow(row)
 with path.open('ab') as f:f.write(buf.getvalue().encode('utf-8'))
update_csv('issues.csv',lambda r:r['event_id']=='S14-REVIEW-004',lambda r:dict(resolution='closed；fix-002开发修复后，原评审round-03独立复验通过',resolved_at=now,retest_evidence=r['retest_evidence']+';'+PREFIX+'/finding-resolution.json;'+PREFIX+'/selection-01/results.json;'+PREFIX+'/retry-boundary-01/results.json',notes=r['notes']+' '+now+' 独立关闭004，同版本保留/新版清草稿/新输入手动保存及原保护通过，无新增产品问题；沿原event+PC13，不重计规则或会话，不改首轮/第二轮需修改。'))
update_csv('metrics.csv',lambda r:r['story_id']=='1.4',lambda r:dict(evidence_paths=r['evidence_paths']+';'+PREFIX+'/report.md;'+PREFIX+'/finding-resolution.json',notes=r['notes']+' '+now+' S14-ROUND-03独立复验通过，004关闭，原三项保持关闭，新问题0。118前端/构建及两模式列表重选/新版retry重填/原保护/完整审核runtime和重启通过。首轮/第二轮需修改保留、2会话/PC7/ADR0保持；人工接受/个人分钟/等待/消息数/返工缺测仍空，review不变，不计8点。'))
update_csv('work-sessions.csv',lambda r:r['session_id']==audit['thread_id'] and r['story_id']=='1.4',lambda r:dict(evidence_path=r['evidence_path']+';'+PREFIX+'/report.md;'+PREFIX+'/review-session.json',notes=r['notes']+' '+now+' 同一原评审聊天完成round-03，004独立关闭，无新产品问题；不新增聊天，准确起止/消息/工时空保持。'))
append_csv('worklog.csv',dict(entry_id='S14-ROUND-03-OBS',work_item_id='1.4',story_id='1.4',condition='非实验',entry_kind='active',activity='原评审第三轮独立复验fix-002/004及同版本输入、新版重填、原三项/完整审核回归和记录',started_at=audit['recorded_at'],ended_at=now,actual_minutes='',evidence_path=PREFIX+'/report.md',notes='仅可靠机器协作观测范围，之前读取未计时；不把墙钟当个人有效工时，等待/准确消息缺测留空。无产品修改/人工接受/Git写入；原事件复验不重计PC。'))
write_json('review-session.json',dict(review_id='S14-ROUND-03',thread_id=audit['thread_id'],same_original_review_chat=True,development_chat='01a207e5-2cca-73b0-9e91-5d0e1678f49d',head=audit['head'],branch='main',first_observed_at=audit['recorded_at'],recorded_at=now,result='通过',closed_this_round=['S14-REVIEW-004'],all_issues_closed=True,new_product_findings=0,product_changes_by_reviewer=0,subagents=0,story_status='review',spec_status='in-review',accepted_business_points=23,human_acceptance=None,accepted_at=None,actual_chat_started_at=None,actual_chat_ended_at=None,message_count=None,active_minutes=None,external_wait_minutes=None,allowed_review_document_changes=allowed))

# 最终保护检查。全部交付旧文件只允许当前8份记录变化。
changed=[]
for entry in delivery['files']+delivery['derived']:
 current=fp(entry['path'])
 if current['bytes']!=entry['bytes'] or current['sha256']!=entry['sha256']:
  changed.append(dict(path=entry['path'],before_sha256=entry['sha256'],after_sha256=current['sha256']))
assert {e['path'] for e in changed}==set(allowed),changed
assert fp(manifest_path)['sha256']==audit['manifest_sha256']
for entry in audit['history_checks']:assert fp(entry['path'])['sha256']==entry['actual_sha256'],entry['path']
assert fp('evidence/reviews/1.4/round-02/current-manifest.json')['sha256']==audit['round02_manifest_sha256']
protected=json.loads((ROOT/'evidence/reviews/1.4/round-01/protected-inputs.json').read_text(encoding='utf-8'))['checks']
assert all(fp(e['path'])['sha256']==e['sha256'] for e in protected)
frozen=lambda text:re.search(r'<frozen-after-approval[\s\S]*?</frozen-after-approval>',text).group()
assert frozen(original_spec.decode('utf-8'))==frozen(spec_path.read_text(encoding='utf-8'))
assert not git('diff','--cached','--raw');git('diff','--check')
assert git('rev-parse','HEAD').decode().strip()==audit['head']
status=(ROOT/'_bmad-output/implementation-artifacts/sprint-status.yaml').read_text(encoding='utf-8')
stories=re.findall(r'^  ([1-3]-[0-9]-[^:]+): (\S+)$',status,re.M)
counts={s:sum(v==s for _,v in stories) for s in ['done','review','backlog']}
assert counts==dict(done=3,review=1,backlog=16)
metric=next(r for r in csv.DictReader((ROOT/'evidence/metrics.csv').open(encoding='utf-8',newline='')) if r['story_id']=='1.4')
assert metric['session_count']=='2' and metric['first_review_result']=='需修改' and metric['pc_violation_count']=='7' and metric['adr_conflict_count']=='0'
assert all(metric[k]=='' for k in ['accepted_at','message_count','active_minutes','external_wait_minutes','post_done_rework'])
rows=list(csv.DictReader((ROOT/'evidence/issues.csv').open(encoding='utf-8',newline='')))
assert all(len([r for r in rows if r['event_id']==name and r['resolved_at']])==1 for name in ['S14-REVIEW-001','S14-REVIEW-002','S14-REVIEW-003','S14-REVIEW-004'])
assert len({(r['event_id'],r['rule_or_adr_id']) for r in rows if r['story_id']=='1.4' and r['rule_or_adr_id'].startswith('PC-')})==7
for path in OUT.rglob('*.json'):json.loads(path.read_text(encoding='utf-8'))
broken=[]
for path in [OUT/'report.md',spec_path]:
 for target in re.findall(r'\]\(([^)]+)\)',path.read_text(encoding='utf-8')):
  if target.startswith(('http://','https://','#')):continue
  part=target.split('#')[0]
  if part and not(path.parent/part).exists():broken.append((str(path),target))
assert not broken,broken
initial_paths={e['path'] for e in delivery['files']+delivery['derived']}|{manifest_path}
changed_paths={p.decode('utf-8') for p in (git('diff','--name-only','-z','HEAD')+git('ls-files','--others','--exclude-standard','-z')).split(b'\0') if p}
assert not[p for p in changed_paths-initial_paths if not p.startswith(PREFIX+'/')]
write_json('final-checks.json',dict(recorded_at=now,head=audit['head'],initial_input_checks=962,all_initial_inputs_matched=True,authorized_record_changes=changed,all_source_unchanged_during_recheck=True,round01_round02_all_bytes_preserved=True,fix001_fix002_all_bytes_preserved=True,protected_inputs_unchanged=True,frozen_spec_unchanged=True,sprint_status=counts,story_status='review',spec_status='in-review',human_acceptance=None,accepted_business_points=23,all_four_issues_closed=True,new_product_findings=0,git_index_staged_diff_empty=True,git_diff_check_ok=True,json_valid=True,local_links_valid=True,personal_database_used=False,real_mail_attempts=0))
index=['# 故事1.4第三轮复验证据','',
 '结论通过：关闭004，原三项保持关闭；首轮/第二轮需修改原件保持。A接受仍空，故事review。','',
 '| 文件 | 字节 |','| --- | ---: |']
index += [f'| [{p.relative_to(OUT).as_posix()}]({p.relative_to(OUT).as_posix()}) | {p.stat().st_size} |' for p in sorted(OUT.rglob('*')) if p.is_file()]
index += ['','current-manifest.json在索引后生成，不自散列。不创建递归ZIP/历史补丁正文包。','',
 'selection-01为原列表同账号重选；retry-boundary-01为503后先推进新版再主动核对/重新填写。原字节工具标签保留，实际独立复验身份见report/review-session。']
(OUT/'evidence-index.md').write_text('\n'.join(index)+'\n',encoding='utf-8')
paths=initial_paths|{p.relative_to(ROOT).as_posix() for p in OUT.rglob('*') if p.is_file()}
write_json('current-manifest.json',dict(recorded_at=now,baseline_commit=audit['head'],head=audit['head'],branch='main',code_state='完整未提交工作区；本轮产品不改，仅8份评审记录文档/CSV更新',fix_delivery_manifest_sha256=audit['manifest_sha256'],files=[fp(p) for p in sorted(paths)],self_hash_exclusion=PREFIX+'/current-manifest.json',archives_created=0,recursive_history_copy=False))
print(json.dumps(dict(result='通过',closed='S14-REVIEW-004',new_findings=0,source_unchanged=True,history_preserved=True,authorized_record_changes=len(changed),current_fingerprints=len(paths),story='review',accepted_at=None),ensure_ascii=False,indent=2))

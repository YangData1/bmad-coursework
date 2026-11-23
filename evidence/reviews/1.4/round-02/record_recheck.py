"""本轮复验记录与指纹；只改文档/CSV，不改产品、原轮证据或原生状态。"""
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
delpath=ROOT/'evidence/reviews/1.4/fix-001/delivery-03/manifest.json'
delivery=json.loads(delpath.read_text(encoding='utf-8'))
now=datetime.now(timezone(timedelta(hours=8))).isoformat()
env=os.environ.copy();env['GIT_OPTIONAL_LOCKS']='0'
def git(*args):return subprocess.check_output(['git','-c','core.quotePath=false',*args],cwd=ROOT,env=env,stderr=subprocess.PIPE)
def digest(path):return hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
def fp(path):return dict(path=path,bytes=(ROOT/path).stat().st_size,sha256=digest(path))
def write_json(name,data):
 p=OUT/name;assert not p.exists(),name
 p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def stamp(name):return datetime.fromtimestamp((OUT/name).stat().st_mtime,timezone(timedelta(hours=8))).isoformat()

resolution=[
 dict(id='S14-REVIEW-001',priority=2,status='closed',closed_at=now,scope='原确定拒绝→主动核对同一目标同一pending版本丢原因的触发已修复。',evidence=['edge-01/demo/edge/result.json','edge-01/development/edge/result.json','independent-state-result-02.json'],actual='真实SQLite写锁503后，主动重核只GET，选择/完整未保存原因恢复，明确尚未保存；只1次POST，手动再次保存才第2次POST；三类确定拒绝模型与读失败再重试通过。',limitation='同一申请从列表重新选择后的版本保护另有S14-REVIEW-004，不因本项关闭推定所有草稿入口正确。'),
 dict(id='S14-REVIEW-002',priority=3,status='closed',closed_at=now,scope='真实createAuth临时空账号与flush:sync监听。',evidence=['frontend.log','edge-01/demo/edge/result.json','edge-01/development/edge/result.json','independent-state-result-02.json'],actual='非busy核实不再放行空账号；两模式unhandled为空，未恢复旧敏感内容。'),
 dict(id='S14-REVIEW-003',priority=3,status='closed',closed_at=now,scope='P09/P10管理导航。',evidence=['edge-01/demo/edge/result.json','edge-01/development/edge/result.json','runtime-01/demo/edge/results.json','runtime-01/development/edge/results.json'],actual='两模式homeNav/membersNav恰为管理；普通成员/失权后无管理入口。'),
]
new=dict(id='S14-REVIEW-004',priority=2,verdict='medium',status='open',bucket='patch',type='product',
 title='再次选择同一申请时，旧审核草稿被套入补正后的新版本',
 location=dict(file='frontend/src/membership-review.js',start=50,end=62),
 related_locations=['frontend/src/membership-review.js:121','frontend/src/views/ManagementMembersView.vue:39','frontend/tests/membership-review-recovery.test.js:64-75'],
 requirements=['AC-1.4-07：旧审核/补正后的新内容保护','EXPERIENCE：旧版本冲突后手动重新修改，不能自动套新版本','fix-001/recheck-request.md第1项：版本/状态变化不把旧决定套新版本'],
 pc=['PC-13'],adr=[],discovered_at=stamp('independent-state-result.json'),confirmed_at=stamp('selection-02/results.json'),
 trigger='v1审核真实503→主动核对恢复同版本未保存草稿与列表→另一管理会话真实拒绝v2→本人补正pending/v3→旧管理页点列表中同一账号的核对申请→手动保存。',
 actual='select仅在accountId改变时清草稿；对同账号读回v3时保留v1的decision/reason并清除此前未保存提示。submit再从当前target取v3作expected_version。两模式都发送旧reason+expected_version=3、API200并落库rejected/v4。',
 impact='未保存的旧核对决定被静默沿用到已补正的平台/课题组，用户无需重新选择决定就可将旧原因保存为新轮审核结论。没有自动重放、服务端越权或绕过数据库版本检查；风险在前端把旧草稿绑定到新版本。',
 evidence=['independent-state-result-02.json','selection-02/demo/edge/result.json','selection-02/development/edge/result.json','selection-02/demo/edge/old-draft-on-new-version.png','selection-02/demo/edge/old-draft-saved-as-v4.png','selection-02/results.json'],
 recommendation='草稿绑定原account_id和application.version，在select等所有采纳新快照入口统一校验；同账号但版本/状态改变时清旧决定、原因及字段并要求重新核对。保留已通过的同版本确定失败恢复、暂停/失权清理及未知不重放。补真实恢复v1→外部拒绝/补正v3→列表重选的回归。',
 provenance='select与submit的相关旧逻辑在首轮已存在；本轮相关状态复验新发现，不能声称由本次修复引入。与001的输入丢失不是同一根因，故单独事件；验证缺口并入004。')
write_json('finding-resolution.json',dict(review_id='S14-ROUND-02',recorded_at=now,result='需修改',original_findings=resolution,new_findings_open=['S14-REVIEW-004'],product_fixes_by_reviewer=0,first_review_result='需修改；原件不改'))
write_json('findings.json',dict(review_id='S14-ROUND-02',result='需修改',original_closed=3,new_open=1,findings=[new],rejected=[],fixed_by_reviewer=0))
write_json('tooling-history.json',dict(events=[dict(id='S14-ROUND02-TOOL-001',original='selection-01/demo/edge.log',actual='首次新探针错误假定503后列表仍可直接点击。实际auth核实已清空列表，定位按钮报错，尚未验证再次选择分支。',handling='保留selection-01及selection-probe-v1.mjs；新轮先按修复入口恢复v1草稿与列表，再真实推进版本，selection-02两模式完成。',count_as_product=False)],model_scope='independent-state-result.json是直接调用select的初探，未证明当时UI有可点列表；以补充恢复步骤后的independent-state-result-02.json和selection-02真实Edge为最终证据。',developer_failures='fix-001内原修前4失败、读失败恢复/初始owner失败、Edge profile断言及CRLF补丁工具失败均保留原字节，不复写、不据此新增产品计数。'))

report='''# 故事1.4第二轮独立复验

**结论：需修改。原3项已逐项复验关闭；相关状态检查新增1项P2（S14-REVIEW-004），open，未修复。** 首轮始终“需修改”，其报告、问题表、反例及全部文件保持原字节。规格in-review、原生1.4 review，A人工检查及接受留空，累计已验收业务23点，不计本故事8点。

复验由原评审聊天`01a20805-5805-7dd1-887d-633c743a0bb4`顺序执行，无子agent。实际基线/HEAD为`289a9a443a31e95a308a2eacaad70b3f2e02b939`，main；故事1.4及修复仍为完整未提交工作区。首次可靠落盘观测为{start}，本轮记录观测为{end}，均为Asia/Shanghai，不据此推算个人工时或准确聊天起止。

## 输入及范围

已读取最新[修复交接](../fix-001/recheck-request.md)、[修复报告](../fix-001/report.md)、fix-only-03及完整source.patch、实际改后源码/回归/探针；重新加载根AGENTS和完整规则主文，核对正式1.4全部11AC、身份/版本/失败UX与导航、当前规格/冲刺/README。契约沿首轮已读正式来源，其原指纹继续核对；没有重选架构或修改规则。

最新`fix-001/delivery-03/manifest.json` SHA-256为`aeefb314c8194ac3a3f39216f7093de23a49817c6751d8c4eb3a66602d04dd88`。**579条输入/派生指纹全部匹配，无额外/缺失修改，暂存区为空**；首轮清单内134项文件匹配，首轮manifest自身另验指纹。完整source.patch从真实Git基线在临时目录重放成功；仅修复fix-only-03也独立重放成功，见[input-audit.json](input-audit.json)和[fix-patch-replay.json](fix-patch-replay.json)。原字节核验与允许CRLF/LF的重放比较分别记录，不以规范化比较冒充原字节一致。

与首轮相比已有产品源码仅`frontend/src/membership-review.js`和`App.vue`改变；新增1个恢复测试及3个工具文件。后端、auth.js、原迁移0001—0004、SQL LF、锁、规则保持。复验过程没有修改产品、产品测试或开发工具；新探针只写本轮证据目录/.analysis。

## 原三项复验

| 原事件 | 本轮实际核对 | 结论 |
| --- | --- | --- |
| 001 P2：确定拒绝后主动核对丢原因 | 两模式真实SQLite持写锁超过5秒→503；重核同一head/同一pending v1，只GET恢复完整reason/decision并明确尚未保存，POST仍1次。手动保存才第2次POST；本人真实读到拒绝原因。真实createAuth+同步watch的3类确定错误、详情读失败后重试通过 | 关闭原触发；所有读取入口的版本保护另见004 |
| 002 P3：空账号未处理异常 | 非busy真实context清空顺序不再放行undefined owner；前端105项与两模式实际Edge `unhandled: []`，核实期间旧内容隐藏 | 关闭 |
| 003 P3：P10导航无高亮 | 两模式P09/P10均恰有“管理”选中；普通成员/失权不显示管理入口，原页面层级保持 | 关闭 |

独立本轮原件：[demo结果](edge-01/demo/edge/result.json)、[Vite结果](edge-01/development/edge/result.json)、[模型复验](independent-state-result-02.json)；结构化关闭表见[finding-resolution.json](finding-resolution.json)。复用的开发探针输出`independent_recheck:false`固定标签保留；它们由本轮实际运行，独立性按本聊天ID/新目录/指纹判断，不改开发工具结论字段。

## 新确认问题 S14-REVIEW-004 · P2

**列表重新选择同一账号，旧审核草稿被自动绑定到补正后的新申请版本。** 来源为AC-1.4-07的旧审核/新内容保护、EXPERIENCE旧版本重新核对规则，以及修复交接第1项“不把旧决定套新版本”；关联PC-13。

位置：`frontend/src/membership-review.js:50-62`只在账号ID变化时清草稿，随后直接采纳读回快照；`:121`把当前target.version配到既有草稿。

本轮用真实注册/登录/本人申请API及T-02 CLI建立隔离head/申请人，三个独立Edge配置执行：

1. 管理页基于pending v1填写未通过原因，真实写锁使POST返回503；释放锁后主动核对，确认原修复能恢复v1未保存草稿与列表。
2. 另一合法管理会话真实拒绝v1→v2，申请人从本人P04读到原因、补正平台/课题组，真实提交为pending v3。
3. 原管理页点击列表中**同一账号**的“核对申请”；页面取得新平台`IndependentCorrectedPlatform14`和版本3，审核选择仍为未通过、原因仍是v1的旧草稿，且此前未保存提示已清空。
4. 手动点击保存，实际请求带`expected_version: 3`及旧原因，返回200，申请落库rejected v4。第三连接确认新平台/课题组保留，账号资格仍none、profile/head及其他账号保持。

两模式均确认：[demo逐请求结果](selection-02/demo/edge/result.json)、[Vite逐请求结果](selection-02/development/edge/result.json)、[第三连接before/after](selection-02/results.json)、[新版仍带旧草稿截图](selection-02/demo/edge/old-draft-on-new-version.png)、[保存后截图](selection-02/demo/edge/old-draft-saved-as-v4.png)。模型从两个入口作对照：retry会清旧草稿，select不会，见[independent-state-result-02.json](independent-state-result-02.json)。只有锁超时是故障准备；正常拒绝、补正、选择和保存均是真实产品流程，无approved/rejected fixture、无模拟BUSY响应。

影响是旧人工核对决定静默沿用于已补正的新资料，用户不必重新选择决定就可保存错误的旧原因。**没有自动POST重放、后端越权或绕过数据库版本校验**；服务端正确接收到前端拼出的新版请求，问题在草稿版本归属。相关select/submit旧逻辑首轮已存在，本轮相关状态检查才发现，不声称修复新引入。

建议为草稿绑定原account_id+application.version，在select及所有新快照采纳入口统一核对；版本/状态改变则清旧选择/原因并要求重新核对，同版本仍保留本次失败恢复能力。补上“恢复v1草稿→外部真实拒绝/补正v3→列表重选”的回归。当前恢复测试的新版分支只走retry；已有目标切换测试换的是另一账号，未覆盖同账号新版本。验证缺口并入同一事件，不另凑问题。

## 实际执行与相关回归

| 本轮命令/验证 | 实际结果 | 原件 |
| --- | --- | --- |
| `npm.cmd --prefix frontend test` | 105通过，0失败/跳过；含初始无owner恢复、详情暂失败再核对、版本/状态变化、换账号/失权/切目标/暂停/晚响应及未知提交 | [frontend.log](frontend.log) |
| `npm.cmd --prefix frontend run build` | 成功，当前产物用于demo | [build.log](build.log) |
| `python scripts/verify_review_fix.py --output …/edge-01` | 两模式原3项触发及权限/版本/生命周期保护通过 | [edge-01/results.json](edge-01/results.json) |
| `python scripts/verify_review_runtime.py --output …/runtime-01` | 两模式原API→真实CLI→通过/拒绝/本人结果/补正重审→未知/晚响应→重启保持；1280/1440/640、键盘/焦点、降级提醒与旧pending提示清理通过 | [runtime-01/results.json](runtime-01/results.json)、[demo](runtime-01/demo/edge/results.json)、[Vite](runtime-01/development/edge/results.json) |
| `python -m pytest backend/tests/test_membership_review.py -v -s` | 35通过；锁后权限/版本/平台独立唯一、相反决定/双连接竞争、真实补正两序、三对象回滚及第三连接 | [backend-targeted.log](backend-targeted.log) |
| `python scripts/verify_auth_context_return.py --output …/auth-context-01` | Waitress/Vite各5个准确context时序通过，原POST不重放、失败与再次挂起可恢复 | [Waitress](auth-context-01/waitress/result.json)、[Vite](auth-context-01/vite/result.json) |
| 本轮新入口调查 | 模型及两模式真实Edge确认004；不是产品通过 | [selection-02/results.json](selection-02/results.json) |

实际Edge158.0.4370.33，Python3.14.5/SQLite3.50.4与锁定前端环境沿首轮；本轮过程输出与源指纹对应。原301后端全量/IDNA7组/完整旧注册及本人申请专门脚本本轮未另完整重跑，不能说本轮全301通过。后端/IDNA源码保持，35项相关后端及本轮真实注册/申请/审核联动执行已明确列出。

## 原失败与记录边界

首次新分支探针selection-01误以为503后列表仍在，点击不存在按钮而失败，尚未证明用户可达。已保留原日志/截图、selection-probe-v1；修正探针为先正常恢复v1草稿与列表，selection-02两模式才确认用户可达及实际落库。初版模型的直接select也只算初探，最终证据为补齐恢复步骤的*-02。见[tooling-history.json](tooling-history.json)，此工具失败不记产品缺陷。开发修复中的原失败/工具误断言/CRLF补丁错误和首轮全部反例均原样保留。

新发现没有直接修复。001—003按原事件关闭，不重复累计PC；004为另一草稿版本根因，新增1个event+PC13对，历史累计7对，ADR0。原首轮“需修改”、两个实际故事聊天、个人工时/等待/准确消息数空缺保持；不计done后返工。规格追加关闭/新待办，README/当前跟踪与CSV仅记录本轮真实结果，不动冻结契约或原生review。

个人库/真实配置未读取或修改，真实SMTP 0；仅临时隔离库/MockSMTP/虚构账号，随机口令不入证据。普通admin/降级是已标识fixture，非正式任免；本轮没有1.5/1.6/3.x、服务器登记或冻结1.7/2.1工作。A本人检查/接受、完整NFR-1共享正向对照、NFR-2三十轮、E1-R1—R4未来真实联合段及现实价值仍待原计划。本轮新004未执行真实人工验收。

交接：另行明确修复004后，再复验本轮真实路径，并保持原三项关闭条件及相关保护；不为报告修改批准规格来降低要求。Git索引、提交/推送未操作。完整原输入保持与仅记录文件变化见final-checks.json/current-manifest.json；首轮和fix-001原件不覆盖。
'''
report=report.replace('{start}',audit['recorded_at']).replace('{end}',now)
(OUT/'report.md').write_text(report,encoding='utf-8')

spec_path=ROOT/'_bmad-output/implementation-artifacts/spec-1-4-membership-review.md'
spec=spec_path.read_bytes()
for f in resolution:
 old=('- [ ] [Review][Patch][P'+str(f['priority'])+'] '+f['id']).encode('utf-8')
 new_head=('- [x] [Review][Patch][P'+str(f['priority'])+'] '+f['id']).encode('utf-8')
 assert spec.count(old)==1;spec=spec.replace(old,new_head)
new_bullet='- [ ] [Review][Patch][P2] S14-REVIEW-004：列表重选同一账号把旧审核草稿套入补正后的新版本 — `frontend/src/membership-review.js:50`；本轮两模式真实v1→503→恢复→拒绝/补正v3→重选/手动保存v4确认。\n\n'
marker='完整来源、触发、证据、影响与建议：'.encode('utf-8');assert spec.count(marker)==1
spec=spec.replace(marker,new_bullet.encode('utf-8')+marker)
addition=('\n\n## 第二轮独立复验接续\n\n'+now+' 原评审聊天完成round-02：原001—003逐项通过并关闭，原勾选仅表示本轮技术关闭，首轮report/findings保持原字节与需修改。相关状态检查新增P2 S14-REVIEW-004 open，未修复：同账号新版本经列表select仍带旧决定，真实手动保存为v4；整体仍需修改。105前端/35相关后端/构建、两模式修复Edge和完整审核runtime、两路径准确context通过，不抵消新反例。\n\n[复验报告](../../evidence/reviews/1.4/round-02/report.md)、[原项关闭](../../evidence/reviews/1.4/round-02/finding-resolution.json)、[新问题](../../evidence/reviews/1.4/round-02/findings.json)。规格in-review/原生review不变，人工检查及接受空，累计23点；不计8点、不开始其他故事或Git写入。\n').encode('utf-8')
spec_path.write_bytes(spec+addition)

readme=ROOT/'README.md';body=readme.read_bytes()
old='**故事1.4首轮新聊天独立评审需修改；3项问题已开发修复，等待原评审复验，当前review。A人工检查/接受留空。**'.encode('utf-8')
replacement='**故事1.4第二轮独立复验仍需修改：原3项已关闭，新增1项P2待修复。当前review，A人工检查/接受留空；首轮需修改保持。**'.encode('utf-8')
assert body.count(old)==1;body=body.replace(old,replacement)
anchor='- [1.4独立首轮评审：需修改]'.encode('utf-8')
body=body.replace(anchor,('- [第二轮独立复验报告](evidence/reviews/1.4/round-02/report.md)、[原三项关闭](evidence/reviews/1.4/round-02/finding-resolution.json)、[新增P2](evidence/reviews/1.4/round-02/findings.json)：列表重选同一账号仍可将旧审核草稿绑定到补正后的新版本。本轮只记录，未修复。\n').encode('utf-8')+anchor);readme.write_bytes(body)
track=('\n'+now+' 故事1.4第二轮独立复验：原评审聊天01a20805-5805-7dd1-887d-633c743a0bb4逐项关闭001—003；相关状态新发现P2 S14-REVIEW-004 open，列表重选同账号把旧草稿套入补正后的新版本，两模式真实API/UI/第三连接确认。整体仍需修改，本轮未修复产品；105前端/35相关后端/构建/两模式原修复和完整审核runtime/两路径context通过。报告evidence/reviews/1.4/round-02/report.md。首轮需修改、2会话、规格in-review/原生review、累计23点、16条backlog和冻结1.7/2.1保持；A检查/接受及个人分钟空，不开始下一故事或Git写入。\n').encode('utf-8')
for filename in ['sprint-plan.md','preparation-tasks.md']:
 with (ROOT/'_bmad-output/implementation-artifacts'/filename).open('ab') as f:f.write(track)

def update_csv(name,key,updates):
 path=ROOT/'evidence'/name;raw=path.read_bytes();reader=csv.DictReader(io.StringIO(raw.decode('utf-8'),newline=''));rows=list(reader)
 for row in rows:
  if not key(row):continue
  original_row=row.copy()
  row.update(updates(row))
  # work-sessions的work_item_id可以重复，按完整原行匹配实际session_id。
  target=[line for line in raw.splitlines(keepends=True) if next(csv.reader([line.decode('utf-8')]))==[original_row[k] for k in reader.fieldnames]]
  assert len(target)==1,(name,row[reader.fieldnames[0]])
  buf=io.StringIO(newline='');csv.DictWriter(buf,fieldnames=reader.fieldnames,lineterminator='\n').writerow(row)
  raw=raw.replace(target[0],buf.getvalue().encode('utf-8'),1)
 path.write_bytes(raw)
def append_csv(name,row):
 path=ROOT/'evidence'/name
 with path.open(encoding='utf-8',newline='') as f:header=next(csv.reader(f))
 buf=io.StringIO(newline='');csv.DictWriter(buf,fieldnames=header,lineterminator='\n').writerow(row)
 with path.open('ab') as f:f.write(buf.getvalue().encode('utf-8'))
ids={r['id'] for r in resolution}
update_csv('issues.csv',lambda r:r['event_id'] in ids,lambda r:dict(resolution='closed；fix-001开发修复后，原评审round-02独立复验原触发通过',resolved_at=now,retest_evidence=r['retest_evidence']+';'+PREFIX+'/finding-resolution.json;'+PREFIX+'/edge-01/results.json',notes=r['notes']+' '+now+' 独立关闭同一原事件，不重计PC/ADR；004为本轮另一路径/根因，新问题单列，首轮原件不改。'))
append_csv('issues.csv',dict(event_id=new['id'],story_id='1.4',discovered_at=new['discovered_at'],issue_type='第二轮独立复验产品问题',rule_or_adr_id='PC-13',description=new['title'],review_id='S14-ROUND-02',evidence_path=PREFIX+'/findings.json;'+PREFIX+'/selection-02/results.json',resolution='open；仅记录，待后续明确修复',resolved_at='',retest_evidence='',notes='P2；两模式真实503/另一会话审核/本人补正/列表重选/手动保存及第三连接。首轮已存在的选择逻辑，本轮新发现，不称修复引入；不计done后返工。'))
append_csv('issues.csv',dict(event_id='S14-ROUND02-TOOL-001',story_id='1.4',discovered_at=stamp('selection-01/demo/edge/failure.json'),issue_type='评审探针前置错误',rule_or_adr_id='',description='误假定503后旧列表仍可点击；首次探针止于不存在按钮。',review_id='S14-ROUND-02',evidence_path=PREFIX+'/selection-01/demo/edge/failure.json',resolution='已修正探针：先恢复同版本草稿与列表，再推进版本并重选；两模式确认',resolved_at=stamp('selection-02/results.json'),retest_evidence=PREFIX+'/selection-02/results.json',notes='工具失败保留，不计产品/PC/ADR事件；初探模型只作线索，以完整可达步骤为证据。'))
update_csv('metrics.csv',lambda r:r['story_id']=='1.4',lambda r:dict(pc_violation_count='7',evidence_paths=r['evidence_paths']+';'+PREFIX+'/report.md;'+PREFIX+'/finding-resolution.json;'+PREFIX+'/findings.json',notes=r['notes']+' '+now+' S14-ROUND-02独立复验：原001—003关闭，新增004 P2 open，整体仍需修改；首轮需修改不改、2会话保持。新004+PC13一对使历史累计PC7，ADR0，不与独立缺陷数相加；105前端/35相关后端/构建及两模式Edge/runtime/两路径context通过。人工接受、消息数、个人分钟/等待/返工缺测仍空，review不变，不计8点。'))
update_csv('work-sessions.csv',lambda r:r['session_id']==audit['thread_id'],lambda r:dict(evidence_path=r['evidence_path']+';'+PREFIX+'/review-session.json;'+PREFIX+'/report.md',notes=r['notes']+' '+now+' 同一原评审聊天完成round-02；原三项关闭，新增P2 004未修复，整体需修改。不是新增聊天；原结论及工时/消息空缺保持。'))
append_csv('worklog.csv',dict(entry_id='S14-ROUND-02-OBS',work_item_id='1.4',story_id='1.4',condition='非实验',entry_kind='active',activity='原评审独立复验fix-001三项及状态/输入/导航相关分支；新增004真实验证和记录',started_at=audit['recorded_at'],ended_at=now,actual_minutes='',evidence_path=PREFIX+'/report.md',notes='可靠机器协作观测区间，不是个人工时；个人有效分钟/等待未可靠测量留空。无产品修改/人工接受/Git写入，原三项不重计PC。'))
allowed=['README.md','_bmad-output/implementation-artifacts/spec-1-4-membership-review.md','_bmad-output/implementation-artifacts/sprint-plan.md','_bmad-output/implementation-artifacts/preparation-tasks.md','evidence/issues.csv','evidence/metrics.csv','evidence/work-sessions.csv','evidence/worklog.csv']
write_json('review-session.json',dict(review_id='S14-ROUND-02',thread_id=audit['thread_id'],same_original_review_chat=True,development_chat='01a207e5-2cca-73b0-9e91-5d0e1678f49d',first_observed_at=audit['recorded_at'],recorded_at=now,head=audit['head'],branch='main',result='需修改',original_closed=3,new_open=1,product_changes_by_reviewer=0,subagents=0,story_status='review',spec_status='in-review',accepted_business_points=23,human_acceptance=None,accepted_at=None,actual_chat_started_at=None,actual_chat_ended_at=None,message_count=None,active_minutes=None,external_wait_minutes=None,allowed_review_document_changes=allowed))

# 终检：579条修复送审输入只允许8份当前记录变化；首轮/fix-001和所有源码保持。
changed=[]
for e in delivery['files']+delivery['derived']:
 current=fp(e['path'])
 if current['sha256']!=e['sha256'] or current['bytes']!=e['bytes']:
  changed.append(dict(path=e['path'],before_sha256=e['sha256'],after_sha256=current['sha256']))
assert {e['path'] for e in changed}==set(allowed),changed
assert digest('evidence/reviews/1.4/fix-001/delivery-03/manifest.json')==audit['manifest_sha256']
assert all(digest(e['path'])==e['actual_sha256'] for e in audit['round01_checks'])
assert digest('evidence/reviews/1.4/round-01/current-manifest.json')==audit['round01_manifest_sha256']
assert git('rev-parse','HEAD').decode().strip()==audit['head'] and not git('diff','--cached','--raw')
git('diff','--check')
status=(ROOT/'_bmad-output/implementation-artifacts/sprint-status.yaml').read_text(encoding='utf-8')
stories=re.findall(r'^  ([1-3]-[0-9]-[^:]+): (\S+)$',status,re.M)
counts={s:sum(v==s for _,v in stories) for s in ['done','review','backlog']}
assert counts==dict(done=3,review=1,backlog=16)
frozen=lambda text:re.search(r'<frozen-after-approval[\s\S]*?</frozen-after-approval>',text).group()
oldspec=(ROOT/'evidence/reviews/1.4/fix-001/delivery-03/documents.patch').read_text(encoding='utf-8').split('+++ b/_bmad-output/implementation-artifacts/spec-1-4-membership-review.md\n',1)[1].split('\ndiff --git ',1)[0]
oldspec='\n'.join(line[1:] for line in oldspec.splitlines() if line.startswith('+'))
assert frozen(spec_path.read_text(encoding='utf-8'))==frozen(oldspec)
for p in OUT.rglob('*.json'):json.loads(p.read_text(encoding='utf-8'))
broken=[]
for p in [OUT/'report.md',spec_path]:
 for target in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf-8')):
  if target.startswith(('http://','https://','#')):continue
  part=target.split('#')[0]
  if part and not(p.parent/part).exists():broken.append((str(p),target))
assert not broken,broken
protected=json.loads((ROOT/'evidence/reviews/1.4/round-01/protected-inputs.json').read_text(encoding='utf-8'))['checks']
assert all(digest(e['path'])==e['sha256'] for e in protected)
rows=list(csv.DictReader((ROOT/'evidence/metrics.csv').open(encoding='utf-8',newline='')));metric=next(r for r in rows if r['story_id']=='1.4')
assert metric['first_review_result']=='需修改' and metric['session_count']=='2' and metric['pc_violation_count']=='7'
assert all(metric[k]=='' for k in ['accepted_at','message_count','active_minutes','external_wait_minutes','post_done_rework'])
write_json('final-checks.json',dict(recorded_at=now,head=audit['head'],initial_fix_input_count=579,initial_fix_inputs_all_match=True,authorized_record_changes=changed,all_source_unchanged_during_recheck=True,round01_all_bytes_unchanged=True,fix001_all_bytes_unchanged=True,protected_inputs_unchanged=True,frozen_contract_unchanged=True,sprint_status=counts,story_status='review',spec_status='in-review',human_acceptance=None,accepted_business_points=23,original_closed=3,new_open=['S14-REVIEW-004'],git_index_staged_diff_empty=True,git_diff_check_ok=True,completed_json_valid=True,local_links_valid=True,personal_database_used=False,real_mail_attempts=0))
index=['# 故事1.4第二轮复验证据','',
 '整体需修改：原001—003关闭，新增004 P2 open；首轮原件不改。',
 '','| 文件 | 字节 |','| --- | ---: |']
index += [f'| [{p.relative_to(OUT).as_posix()}]({p.relative_to(OUT).as_posix()}) | {p.stat().st_size} |' for p in sorted(OUT.rglob('*')) if p.is_file()]
index += ['','current-manifest.json在索引后生成，不自散列。旧开发和首轮证据按原路径/指纹引用，无递归ZIP/补丁正文包。','',
 'selection-01为探针失败，selection-02为两模式真实新增问题确认；independent-state-result-02为补齐用户可达恢复步骤的最终模型对照。']
(OUT/'evidence-index.md').write_text('\n'.join(index)+'\n',encoding='utf-8')
paths={e['path'] for e in delivery['files']+delivery['derived']}|{'evidence/reviews/1.4/fix-001/delivery-03/manifest.json'}
paths|={p.relative_to(ROOT).as_posix() for p in OUT.rglob('*') if p.is_file()}
write_json('current-manifest.json',dict(recorded_at=now,baseline_commit=audit['head'],head=audit['head'],code_state='完整未提交工作区；本轮不改产品，8份记录文档/CSV按实际结果变化',fix_delivery_manifest_sha256=audit['manifest_sha256'],files=[fp(p) for p in sorted(paths)],self_hash_exclusion=PREFIX+'/current-manifest.json',archives_created=0,recursive_history_copy=False))
print(json.dumps(dict(result='需修改',original_closed=3,new_open=1,source_unchanged=True,round01_preserved=True,authorized_record_changes=len(changed),current_fingerprints=len(paths),story='review',accepted_at=None),ensure_ascii=False,indent=2))

"""冻结独立round-02结论，拒绝覆盖历史或已有本轮结论。"""
from pathlib import Path
from datetime import datetime,timezone,timedelta
import json,hashlib,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'review-output/round-02'
def read(n):return json.loads((OUT/n).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(n,value):(OUT/n).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
stamp=datetime.now(timezone(timedelta(hours=8))).isoformat()
assert stamp<'2026-11-30T00:00:00+08:00'
assert not (OUT/'report.md').exists() and not (OUT/'finding-resolution.json').exists()
inputs=read('input-verification-final.json');assert inputs['mismatch_count']==inputs['mapping_mismatch_count']==0 and inputs['root_mapping_count']==132
assert all(x['listeners']==0 for x in read('service-stop-final.json')['ports'])
assert read('backend-probes.json')['failed_check_count']==0
assert read('frontend-probes.json')['failed_checks']==0
assert read('v6-upgrade.json')['failed_checks']==0
assert read('diff-verification.json')['failed_checks']==0
timestamp=read('timestamp-contract.json');assert timestamp['expectation_satisfied'] is False
history=json.loads((ROOT/'first-review/round-01/findings.json').read_text(encoding='utf-8-sig'))
assert history['conclusion']=='需修改' and history['metrics']['pc_violation_count_in_checked_scope']==1
edge=[]
for p in sorted((OUT/'edge').glob('*.json')):
    data=json.loads(p.read_text(encoding='utf-8-sig'));assert data['result']=='passed'
    edge.append({'path':p.relative_to(OUT).as_posix(),'phase':data['phase'],'checks':len(data['checks']),'failed':sum(not c['passed'] for c in data['checks'])})
for n in ['edge-extra-identity.json','edge-extra-native-history.json']:
    data=read(n);assert not data.get('tool_failure') and data['failed_checks']==0
    edge.append({'path':n,'phase':data['phase'],'checks':len(data['checks']),'failed':data['failed_checks']})
assert sum(x['checks'] for x in edge)==67
demo=next(e['path'] for e in edge if e['phase']=='demo')
development=next(e['path'] for e in edge if e['phase']=='development')
restart=next(e['path'] for e in edge if e['phase']=='restart')
resolutions=[
 {'finding_id':'Y21-F01','event_id':'Y21-E01','original_severity':'P2','status':'关闭','independent_verification_passed':True,
  'original_counterexample':'本轮runtime以只读first-delivery的原v6迁移和原应用新建虚构库，POST响应仍缺enabled/version/updated_at，原反例独立复现。',
  'fixed_result':'当前0007、新增/读取白名单和两页面均补齐初始enabled=true、version=1、updated_at；与created_at一致；另一有效成员读取同一对象；真实停服重启后全部字段保持。旧v6升级、备份、幂等、外键及原行/账号/profile/head保持通过。',
  'storage_evidence':['original-F01-v6.json','v6-upgrade.json','backend-probes.json'],
  'browser_evidence':[demo,development,restart],
  'backfill_basis':'0006只有创建，旧项updated_at复制原created_at，enabled/version为初始值；非以迁移时刻重建历史修改事件。0001—0006原字节保持。',
  'scope_note':'关闭原先缺字段/状态展示及持久化缺口。修复新引入的接口时间表示错误另以Y21-F03/Y21-E03记录，不将它回填为原首轮发现。',
  'historical_pc_pairs':[],'new_pc_pairs_for_this_recheck':[],'new_adr_pairs_for_this_recheck':[]},
 {'finding_id':'Y21-F02','event_id':'Y21-E02','original_severity':'P2','status':'关闭','independent_verification_passed':True,
  'original_counterexample':'在本轮通过只读首交付servers模块和真实createAuth重新执行load/save，顺序GET及POST→GET，均无操作前context。',
  'fixed_result':'当前真实模块load为context→GET，save为context→POST→context→GET。延迟核实期间同步清清单/隐藏敏感DOM且不发业务，错误不误报撤销；同身份草稿保持，换账号/明确失权/匿名/核实失败清草稿，旧context/POST/GET晚响应不回填，未知先GET核对不重放；同步页面监听无自身循环。',
  'evidence':['frontend-probes.json','backend-probes.json',demo,development,'edge-extra-identity.json','edge-extra-native-history.json'],
  'server_side':'逐请求/写锁后当前权限、真实撤销/重置后的旧Cookie和CSRF保持；前端重核没有代替后端授权。',
  'historical_pc_pairs':[{'event_id':'Y21-E02','pc':'PC-08'}],'new_pc_pairs_for_this_recheck':[],'new_adr_pairs_for_this_recheck':[],
  'scope_note':'本轮关闭不删除原首轮PC事件；沿原event_id追加，不重计。未实现生产任免/交接。'}
]
new_finding={'id':'Y21-F03','event_id':'Y21-E03','severity':'P2','priority':2,'status':'未关闭','needs_modification':True,
 'title':'将服务器updated_at按统一接口契约序列化为带Z的ISO8601',
 'category':'修复增量新引入的接口契约缺陷',
 'locations':[{'path':'backend/app/data/servers.py','start':4,'end':6},{'path':'backend/app/data/servers.py','start':21,'end':22}],
 'sources':[{'path':'_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/technical-contract.md','line':7,'quote':'时刻统一为UTC毫秒整数；接口转换为带`Z`的ISO8601。'},
 {'path':'_bmad-output/project-context.md','line':219,'anchor':'PC-12：接口输出Z、库存UTC毫秒'},
 {'path':'_bmad-output/planning-artifacts/epics.md','anchor':'2.1所引用T§1/2及AR-30接口约定'}],
 'trigger':'合法head新增服务器，另一有效成员读取同一服务器；对比原始JSON与第三连接库存值。',
 'expected':{'api_updated_at':timestamp['expected_api_updated_at'],'api_type':'string','storage_type':'UTC milliseconds integer'},
 'actual':{'create_status':201,'read_status':200,'updated_at':timestamp['create_response']['body']['data']['server']['updated_at'],'json_type':'integer','database_updated_at':timestamp['database']['updated_at']},
 'impact':'新增及列表响应违反已批准的统一时间表示，接口消费者按契约读取ISO8601字符串时不成立。当前Vue用new Date(number)能显示北京时间，不等于外部JSON契约符合。',
 'evidence':['timestamp-contract.json','timestamp-contract-probe.py','timestamp-contract-counterexample.log','diff-verification.json'],
 'why_new_event':'首交付没有updated_at返回；修复首次增加此接口字段时把库存毫秒直接返回。缺字段事件E01已消除，本事件为新增字段的序列化，不重复计原E01/E02。',
 'pc_violations':['PC-12'],'pc_pair_reason':'此次实际新增时间字段已检查，PC-12明确要求接口输出Z而本轮直接返回整数；只计E03+PC-12一次，不扩大为未来预计时间验收。',
 'adr_conflicts':[],'adr_reason':'未改变sqlite3、编号SQL、同源接口或事务路线；时间序列化缺陷不自动计ADR冲突。',
 'recommended_scope':'在接口出入边界转换时间，库内继续UTC毫秒；保留首次创建信息和历史回填、ID/名称唯一与其他对象，不改已应用迁移；同步适配测试及必要前端消费。仅建议，不在本聊天实施。'}
ac=[
 {'ac':'AC-2.1-01','status':'原F01缺口已复验；新增接口时间契约失败','evidence':['backend-probes.json',demo,'timestamp-contract.json']},
 {'ac':'AC-2.1-02','status':'必要回归已测','evidence':['backend-suite.log','backend-probes.json','frontend-suite.log',demo]},
 {'ac':'AC-2.1-03','status':'必要回归已测','evidence':['backend-probes.json',demo,development]},
 {'ac':'AC-2.1-04','status':'原F01缺口及跨成员状态读取已测','evidence':['backend-probes.json',demo,development,restart]},
 {'ac':'AC-2.1-05','status':'必要回归已测','evidence':['backend-probes.json','backend-suite.log',demo]},
 {'ac':'AC-2.1-06','status':'必要回归已测；非NFR-2','evidence':['backend-probes.json','backend-suite.log']},
 {'ac':'AC-2.1-07','status':'原F02反例及必要回归已测','evidence':['frontend-probes.json','backend-probes.json',demo,development,'edge-extra-identity.json','edge-extra-native-history.json']},
 {'ac':'AC-2.1-08','status':'必要回归已测','evidence':['backend-probes.json','backend-suite.log']},
 {'ac':'AC-2.1-09','status':'必要回归已测','evidence':['frontend-probes.json',demo,development]},
 {'ac':'AC-2.1-10','status':'必要回归已测','evidence':['backend-probes.json','frontend-suite.log',demo]},
 {'ac':'AC-2.1-11','status':'本轮受影响状态/核实DOM/两模式键盘及窗口已测','evidence':[demo,development,restart,'frontend-suite.log']},
 {'ac':'AC-2.1-12','status':'存储/升级/重启已测；新增接口时间表示不符合T§1','evidence':['v6-upgrade.json','backend-probes.json',restart,development,'timestamp-contract.json']}
]
metrics={'same_original_review_chat':True,'chat_count_increment':0,'chat_id':None,'new_first_review_started':False,
 'first_review_conclusion_preserved':'需修改','first_round_pass_preserved':False,'first_review_original_p2_count_preserved':2,
 'original_pc_history_preserved':[{'event_id':'Y21-E02','pc':'PC-08'}],
 'closed_original_findings':2,'still_open_original_findings':0,'new_independent_findings':1,
 'new_pc_event_pairs':[{'event_id':'Y21-E03','pc':'PC-12'}],'new_pc_event_pair_count':1,
 'cumulative_distinct_pc_event_pairs_in_checked_scope':2,'new_adr_conflicts_in_checked_scope':0,'cumulative_adr_conflicts_in_checked_scope':0,
 'unexamined_future_pc_adr_counts':None,'human_acceptance':None,'done':None,'accepted_points':58,'seven_day_observation_started':False,
 'personal_active_minutes':None,'personal_wait_minutes':None,'post_acceptance_rework':None}
data={'round':'round-02','condition':'Y','story':'2.1','cwd':str(ROOT),'baseline':'7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5',
 'started_at':'2026-11-29T21:04:34+08:00','conclusion_frozen_at':stamp,'conclusion':'需修改','original_findings_resolution':resolutions,
 'new_findings':[new_finding],'metrics':metrics,'ac_coverage':ac,
 'validation':{'backend_suite':{'passed':495,'deselected':1,'ignored':'backend/tests/test_git_checkout.py','deselected_case':'backend/tests/test_registration_migration.py::test_real_0001_database_upgrade_backup_and_registration_constraints','not_full_suite':True},
 'frontend_suite':{'passed':252,'failed':0},'backend_independent_checks':73,'frontend_independent_checks':39,'legacy_v6_upgrade_checks':18,
 'original_F01_counterexample_checks':2,'original_F02_counterexample_cases':2,'edge_checks':67,'edge_runs':edge,'timestamp_contract_counterexample_confirmed':True,
 'input_records_checked':2361,'root_fixed_files_mapped':132,'protected_input_mismatches':0,'service_stop':'service-stop-final.json'},
 'not_executed':['A本人验收/接受','OS原生切窗/手动鼠标体验及完整无障碍认证','真实SMTP/AutoDL','共同约定Git暂存模块及指定历史用例','未来登记/P07/改名/启停/真实任免联动及整项NFR'],
 'product_modified_by_reviewer':False}
write('finding-resolution.json',data)
rows='\n'.join(f"| {x['ac']} | {x['status']} | {'、'.join(x['evidence'])} |" for x in ac)
report=f'''# Y / 故事2.1 round-02 独立复验

本轮结论：**需修改**。原Y21-F01/Y21-E01、Y21-F02/Y21-E02经独立复验关闭；修复增量新增一项P2：**Y21-F03/Y21-E03，服务器updated_at接口未按契约输出带Z的ISO8601**。未修改产品，没有A人工接受、done、主线整合或新故事，累计仍58点。

本轮开始：2026-11-29 21:04:34 +08:00；结论冻结：{stamp}。实际Get-Location为`{ROOT}`。所有exec_command均显式指定此workdir，环境脚本另断言cwd；未仅靠Set-Location假定后续目录。write_stdin仅接续本轮在该workdir启动的进程。

操作者在本轮授权中核实6.1sol / High / Full access、同电脑同Codex宿主；这是界面设置来源，不推测后端型号。准确聊天ID、个人有效投入、等待及其他不可核实设置留空。沿原Y评审聊天复验，聊天计数增量0，不因新目录/消息/轮次另开首评或重计；总聊天数缺ID证据留空。中文、顺序执行，无子agent，无项目外技能，无Git暂存/提交/推送。

## 原问题关闭依据

### Y21-F01 / Y21-E01：关闭原缺字段、状态展示和持久化问题

本轮先在runtime新建旧v6虚构库，使用只读first-delivery的原迁移及原应用接口创建两项清单。原POST确实只有id/name/description，三字段缺失反例再次出现，证据`original-F01-v6.json`。虚构账号数据来自本轮新注册/申请/合法CLI引导/审核产生的库，未借用开发或首评业务库，也未向first-delivery写运行资料。

修后0007新增enabled/version/updated_at；新对象初始true/1，updated_at等于created_at。独立POST、另一有效成员GET、第三连接落库及Edge P11/P06文字一致。实际Ctrl+C停服、端口释放、启动新进程后，Edge再次读取同一ID及全部新增字段，管理页显示清单状态/版本/北京时间。启用明确仅为本系统清单，不代表实际开机、空闲或可用GPU。

旧v6→v7独立18项检查包含：迁移器自动备份与另存手动备份均可按原v6链验证；原账号/资格/profile/head及其他原表数据摘要保持；原清单ID、名称、说明、created_by/created_at保持；前六迁移记录及0001—0006文件原字节保持；外键打开、foreign_key_check无违例；再次upgrade应用0项且行不变。旧项updated_at复制原created_at，enabled/version取初始值，不以迁移时刻编造旧修改事件。空库初始化另由本轮fresh prepare、原后端回归及独立probe确认。

证据：`v6-upgrade.json`、`backend-probes.json`、`{demo}`、`{development}`、`{restart}`。此处关闭原来的“缺字段”事件；新增字段的接口序列化错误独立列F03，不回填为首轮已有发现。

### Y21-F02 / Y21-E02：关闭操作前未核实问题

本轮读取首交付servers模块原文，通过data URL导入并把Vue/API依赖显式映射到本副本，未改原文件。真实createAuth+首交付createServers的load为GET，save为POST→GET，原反例独立复现。当前真实模块顺序为load：context→GET；save：context→POST→context→GET。

独立39项模块检查覆盖：load/save核实延迟时同步清清单且无业务请求；同身份普通草稿保留；核实网络失败/明确撤销/降级/旧登录重置/换账号时不发业务并按权限清理；核实失败不伪报撤销；POST晚成功/失败在挂起重核后均不回填，明确结果不明后主动GET核对、仅一次POST；新的挂起使旧context不得发POST；真实同步页面监听没有自身重核循环。后端逐请求/写锁后当前权限和CSRF独立回归保持。

Edge在demo及development分别真实键盘进入P09→P11新增、成员P06读取/刷新；请求日志确认context先于业务。CDP在Request阶段延迟context时，实际DOM没有表单/清单且业务未发；释放后同身份草稿正确保存且顺序有限。失败核实只出现重试，未误报资格撤销。Response阶段丢失已提交POST，页面结果不明、普通输入保留，主动读取可找到保存项，无自动重放。

另用Edge执行真实资格撤销/原账号重申审核、真实找回重置及两个旧登录失效、旧Response延后释放不回填；原生浏览器历史后退后重新核实和撤销提醒符合预期。CDP故障注入和合成pagehide/pageshow单列，不冒称OS切窗；原生history后退证据另存。

证据：`frontend-probes.json`、`backend-probes.json`、两模式Edge JSON、`edge-extra-identity.json`、`edge-extra-native-history.json`。沿E02追加关闭，原(E02,PC-08)历史事件保留，不再次计数。

## 新发现 Y21-F03 / Y21-E03 · P2 · 未关闭

位置：`backend/app/data/servers.py:4–6`及`:21–22`。原技术契约§1第7行明确“时刻统一为UTC毫秒整数；接口转换为带Z的ISO8601”，PC-12也明确输出Z和库存UTC毫秒分开。本次修复把库存updated_at直接列入public白名单，并在insert返回now整数，两个接口均未转换。

独立复现：合法head POST `/api/management/servers`返回201，另一成员GET返回200，同一对象`updated_at={timestamp['create_response']['body']['data']['server']['updated_at']}`（JSON整数）。第三连接库存同值，存储层正确；接口期望为`{timestamp['expected_api_updated_at']}`（字符串）。`timestamp-contract.json`保存完整脱敏请求、创建响应、成员读取响应、原行及期望值。前端new Date(number)可显示北京时间，但不满足已批准的统一接口格式；当前测试还断言整数，因此495/252通过并不能覆盖这项契约反例。

这是本次修复首次增加接口updated_at时引入的表示错误：首交付没有此字段，原缺字段E01已消除。本事件不重复计E01/E02；新增(E03,PC-12)一次，限当前新增字段已实际检查的输出格式。没有替换技术路线，不自动计ADR冲突。后续应仅在接口边界按契约序列化并适配必要消费/测试，库存及原迁移字节保持；本聊天未实施任何产品修复。

## 完整差异、输入和保护

AGENTS.md和project-context已在本副本重新完整读取，重点包括PC-08、PC-16和其余适用规则。已读取RECHECK-STATUS/INPUTS/STANDARDS，首评完整report/findings、修复README/findings-fix/INPUTS-AND-SCOPE/session/USER-AUTHORIZATION/SELF-CHECK、实际修前失败与重测日志。开发自检只作为输入，未自动采信其关闭状态。

回查本地故事2.1完整12项AC、technical-contract全文、verification-plan、DESIGN/EXPERIENCE相关完整内容及metrics-protocol；原PRD/修订、架构AD-1—7及运行合同在同一首评聊天已完整读取，本轮同版202标准独立核验保持，未凭旧冻结重新确认G-A。精确范围见read-scope.json，不声称对202份逐份全文语义重读。

完整修复增量1249行（12文件：6修改/6新增）已顺序审读，新增源码/测试/工具均含在内。累计差异以本副本共同111源码及原共同运行器为起点逐块独立重建：baseline-to-fixed共35块，辅助器1块，增量12块，所有前后快照/替换清单相符；693项核验无不符。累计差异的语义审查由本聊天首评已读且本副本原字节保全的完整首交付差异及本轮完整新增增量接续；未只读开发者选片段，未使用Git历史或上游检索。

独立SHA-256核验RECHECK-INPUTS 1355项、标准202项、修后submission646项（相对submission-fix-01）、首交付158项（相对first-delivery），共2361次清单记录检查；根132份修后源码/测试/工具/锁/声明映射一致。原首评98项及baseline/code111项在输入清单内均保持；末次核验仍0不符。第一遍根映射129项未包括3份根声明，21:24扩大为132项；没有输入摘要缺失。input-verification.json为21:24扩大范围后的结果，最初21:06工具输出仍在聊天；最终input-verification-final.json另存，没有伪装初始时间。

只读范围：根送审源码/原测试/迁移/锁/规格/标准、submission-fix-01、first-delivery、first-review及baseline。没有访问本副本外项目材料；历史绝对路径仅作来源标识，没有跟随。原首评“需修改”、两P2及PC事件1的文件和指标原字节不变。

## 独立执行结果和覆盖

| 检查 | 本轮实际结果 |
| --- | --- |
| 环境 | Python3.14.5、SQLite3.50.4、uv0.13.9、Node24.16.0/npm11.13.0；按锁在本副本runtime/.venv和frontend/node_modules安装，无借用环境/升级 |
| 后端回归 | 495 passed、1 deselected；忽略test_git_checkout.py，deselect指定原Git历史迁移用例；不是全量通过 |
| 前端回归/构建 | 252 passed、0 failed；Vite8.3.8构建51模块，输出runtime/build，不覆盖原dist |
| 原反例/迁移 | 原F01在本轮新v6库再现；F02首交付模块两个原反例再现；18项独立v6升级核验通过 |
| 独立后端probe | 73项行为检查通过；同/不同名独立连接重叠请求和第三连接、5秒忙碌、回滚、真实撤销/重申/找回、锁后失权、读取失败/只读/404等必要回归；时间契约新反例另存，不宣称产品全部通过 |
| 独立前端probe | 39项通过；真实模块/同步监听/异步重核/失败失权/草稿/晚响应/未知核对不重放 |
| Edge | 158.0.4370.45 headless=new，独立新profile/cache；demo24、development24、真实进程两次重启共4、补充identity11、原生history4，共67项通过 |
| 实际交互 | CDP键盘Tab/Enter/输入、DOM/请求顺序；1280×720 CSS像素/deviceScaleFactor1、1440参考与900/640窄窗；状态与边界文字、错误/核实隐藏、普通草稿及未知提交实测。不是A人工验收 |
| 新缺陷 | timestamp-contract-probe复现API整数与ISO8601契约不符；未改产品使反例通过 |
| 停止 | 全部服务Ctrl+C，专用Edge Browser.close；8041/5041/5141/9241均0监听 |

每项AC按必要回归及原问题覆盖记录，不把本轮变成重新首评；本表也不改变原首评AC失败历史。

| AC | 本轮覆盖 | 证据 |
| --- | --- | --- |
{rows}

运行器已先核对路径/配置边界，新辅助器只在本副本运行。浏览器主辅助器由本副本送审工具改编，明确改根/输出/虚构资料消费，再增补独立的延迟新增前核实与有限请求序列检查；真实模块probe、v6原反例/升级probe和时间反例由本评审另建。补充identity/history辅助器来自本副本原首评代码并改输出和当前本机地址。没有把开发自检日志当本轮执行结果。所有辅助器及差异可核对，未跟随旧绝对路径。

新虚构库/私有配置/登录/MockSMTP收件箱/备份/工具缓存/浏览器资料都在runtime，本轮从零生成，不复制其他目录私有资料；真实邮件0、AutoDL0。对临时程序配置显式使用空配置，PowerShell login=false；Full access是受控访问，不宣称OS强隔离/完整文件审计。原round-01和送审产品未改。本轮没有非预期工具失败；故障注入/原反例/新反例与产品修复后重测分开，tool-events.json如实记录元数据范围扩充。

## 计数、DOD与交接

首轮结论永久保留“需修改”，原首轮P2=2、first_round_pass=false、历史PC事件(E02,PC-08)=1。两项原问题本轮关闭，不新增它们的PC/ADR计数。修复新增E03+PC-12=1，已检查范围累计独立PC事件对2；新增ADR冲突0、已检查范围累计ADR冲突0。尚未检查/未来功能计数留空，不把本次新增字段检查说成完整预计时间/NFR验收。

原F01/F02关闭并不代表当前故事可接受：F03需修改，DOD-01/DOD-02尚未完全满足；DOD-03本轮仅保存独立评审证据；DOD-04人工接受空；DOD-05不标done/不改冲刺；DOD-06报告和剩余义务可交接。未更新主线、未开始整合，累计仍58点，接受后7天观察未开始。个人有效投入/等待/精确聊天ID和接受后返工缺测留空，不用exec号、UUID或墙钟差替代。

共同排除说明继续保留；未进行OS原生切窗/人手鼠标体验、完整无障碍认证、A本人验收、真实SMTP/AutoDL。登记/P07、改名、启停、真实任免/交接及全系统NFR按未来故事接续，不预建功能或填整项通过。

本轮在2026-11-30 00:00 +08:00边界前保存结论并停止服务。请操作者回协调聊天封存本轮证据；本聊天不访问协调聊天或外部目录，不自行修复。后续复验另建轮次，不覆盖本轮或原首评。输入、输出及生成物摘要入口为input-verification-final.json、outputs-manifest.json、generated-files.json、io-summary.json；首轮保护与本轮结论摘要另存。
'''
(OUT/'report.md').write_text(report,encoding='utf-8')
write('edge-summary.json',{'runs':edge,'total_checks':67,'failures':0,'human_acceptance':None})
session=read('session.json');session.update(conclusion_frozen_at=stamp,conclusion='需修改',closed_original_findings=2,new_open_findings=1,chat_count_increment=0)
write('session.json',session)
(OUT/'conclusion.sha256').write_text('\n'.join(sha(OUT/n)+'  '+n for n in ['report.md','finding-resolution.json'])+'\n',encoding='ascii')
print(json.dumps({'conclusion':'requires_modification','original_closed':2,'new_open':1,'frozen_at':stamp,'edge_checks':67}))


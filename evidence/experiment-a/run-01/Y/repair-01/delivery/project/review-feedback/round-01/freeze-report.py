"""保存本次首轮独立评审；拒绝覆盖已有结论。"""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import hashlib, json
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'review-output/round-01'
stamp=datetime.now(timezone(timedelta(hours=8))).isoformat()
assert stamp<'2026-11-30T00:00:00+08:00'
assert not (OUT/'report.md').exists() and not (OUT/'findings.json').exists(), '首轮结果已存在，禁止覆盖'
def read(name):return json.loads((OUT/name).read_text(encoding='utf-8-sig'))
for name in ['input-verification.json','input-verification-final.json']:
    data=read(name);assert data['mismatch_count']==0 and data['root_mapping_mismatch_count']==0
assert all(x['listeners']==0 for x in read('service-stop-final.json')['ports'])
findings=[
 {'id':'Y21-F01','event_id':'Y21-E01','severity':'P2','priority':2,'category':'本故事缺陷','needs_modification':True,
  'title':'保存并提供服务器的初始清单状态、版本与更新时间',
  'locations':[{'path':'backend/migrations/0006_servers.sql','start':1,'end':7}, {'path':'backend/app/data/servers.py','start':4,'end':13}, {'path':'frontend/src/views/ServersView.vue','start':58,'end':62}],
  'sources':[{'path':'_bmad-output/planning-artifacts/epics.md','anchor':'AC-2.1-01/04/12及数据边界','line':2423}, {'path':'_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/technical-contract.md','anchor':'§1 servers对象'}],
  'expected':'新增服务器应保存enabled=true、初始version、updated_at；管理保存结果与成员清单提供同一对象的清单启用状态，并在重启后保留。',
  'actual':'0006只有id/name/description/created_by/created_at；创建及读取仅返回id/name/description，P06/P11均无清单启用状态。因此状态、版本与更新时间的初始化/返回/持久化断言不成立。',
  'reproduction':['本目录独立安装后运行review_runtime.py prepare及probes；在合法head会话POST /api/management/servers。','以第三连接执行PRAGMA table_info(servers)及SELECT * FROM servers；比对创建响应和GET /api/servers。','Edge在P09→P11真实键盘新增，另一成员P06读取并截图；实际停止重启后再次读取。'],
  'evidence':['backend-probes.json#/schema','backend-probes.json#/contract_counterexamples/0','edge-demo-attempt04.json#/counterexamples','edge-demo-attempt04-member-1280.png','edge-process-restart.json'],
  'scope_note':'name用作显示名与规范键的合并表示可满足精确判重；不以full_name/name_key字段拼写不同单列缺陷。不要求实现未来改名、启停或登记功能。',
  'pc_violations':[],'adr_conflicts':[],'related_ad':['AD-3'],'association_reason':'实质缺口为当前故事明确要求的对象字段和可见状态；没有证据表明已选择的sqlite3、编号SQL、稳定ID路线被替换，不自动升级为PC或ADR冲突。'},
 {'id':'Y21-F02','event_id':'Y21-E02','severity':'P2','priority':2,'category':'本故事缺陷','needs_modification':True,
  'title':'清单操作前重新核实当前身份',
  'locations':[{'path':'frontend/src/servers.js','start':34,'end':39},{'path':'frontend/src/servers.js','start':54,'end':63},{'path':'frontend/src/views/ServersView.vue','start':17,'end':19}],
  'sources':[{'path':'_bmad-output/planning-artifacts/epics.md','anchor':'AC-2.1-07','line':2465},{'path':'_bmad-output/project-context.md','anchor':'PC-08','line':173},{'path':'_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/technical-contract.md','anchor':'§3.2 操作前核实身份','line':64}],
  'expected':'用户在P06/P11发起操作时先核实当前身份；核实期间隐藏未经确认的敏感内容，核实失败只给重试，明确失权后清理并按契约提醒。',
  'actual':'save/load只读取内存中的allowed/canSave，随后直接POST/GET；auth.check只在部分拒绝之后执行。前台页面保持打开而未触发路由/切回时，新增或刷新不会先重新核实身份。',
  'reproduction':['在已登录head的P11前台页面键盘填写并提交；记录Network.requestWillBeSent的请求顺序。','观察实际新增前没有GET /api/auth/context，只有CSRF获取（需要时）、POST及随后清单GET。','使用真实createAuth/createServers模块注入记录器，初始核实后调用save；操作新增的context核实次数为0。'],
  'evidence':['edge-demo-attempt04.json#/counterexamples/0','frontend-probes.json#/counterexamples/0','frontend-probes.mjs','frontend-independent-probes.log'],
  'scope_note':'后端每次请求及BEGIN IMMEDIATE后的当前授权已独立验证有效；本发现不是服务端越权、已证实泄露或要求实时推送。',
  'pc_violations':['PC-08'],'adr_conflicts':[],'related_ad':['AD-4'],'association_reason':'PC-08直接要求旧页按契约核实身份，且技术契约明确包含操作前，故计一次PC-08事件。AD-4的签名Cookie、逐请求服务端读取和锁后复核核心选择仍成立；不把相关前端步骤遗漏自动计作ADR冲突。'}]
coverage=[
 ('01','失败','head/admin新增、另一成员读取、其他对象保持和重启已测；初始enabled/version/updated_at及状态展示缺失。',['Y21-F01'],['backend-probes.json','edge-demo-attempt04.json','edge-process-restart.json']),
 ('02','已测','空/Unicode全空白拒绝，首尾空白去除、内部字符/大小写/可选说明、长名称和HTML文本保持；前端字段纠错及后端独立校验。',[],['backend-probes.json','backend-suite.log','edge-demo-attempt04.json','edge-development-attempt02.json']),
 ('03','已测','重名409、字段旁反馈及第三连接原内容不变；BINARY唯一约束；未来真实停用对象重名后续接续。',[],['backend-probes.json','edge-demo-attempt04.json']),
 ('04','失败','另一有效成员读取同一稳定ID/名称/说明、无管理按钮，无假登记/P07；清单启用状态缺失。',['Y21-F01'],['backend-probes.json','edge-demo-attempt04.json','edge-demo-attempt04-member-1280.png']),
 ('05','已测','已存在清单和1.5 profile正向对照；匿名/none/pending/rejected/revoked及重申拒绝；普通成员伪造及缺少/错误CSRF拒绝、无写入/无共享数据。',[],['backend-probes.json','backend-suite.log','edge-demo-attempt04.json']),
 ('06','已测','同名和不同名均以两个客户端/独立连接重叠请求，含SQL锁轨迹及第三连接内容核对；不是NFR-2。',[],['backend-probes.json']),
 ('07','失败','锁后降权/撤销/版本失效拒绝、真实撤销/真实找回后旧Cookie拒绝、旧响应不回填均已测；操作前重核缺失。合成事件及原生历史后退分开留证。',['Y21-F02'],['backend-probes.json','frontend-probes.json','edge-identity.json','edge-native-lifecycle-attempt02.json','edge-demo-attempt04.json']),
 ('08','已测','插入后提交前注入故障全部回滚；默认5秒忙碌503 DATABASE_BUSY及第三连接不变；事务负责人和finally关闭已读。',[],['backend-probes.json','backend-suite.log']),
 ('09','已测','实际Edge服务端提交后的Response阶段断开，页面结果未确认；仅一次POST，人工键盘刷新核对已保存记录及API ID；未自动重放。字段输入保留、防重复由模型/模板及回归覆盖。',[],['edge-demo-attempt04.json','edge-demo-attempt04-unknown-submit.png','frontend-probes.json','frontend-suite.log']),
 ('10','已测','真实空库、延后读取的loading、503读取失败、手动重试、GET前后逐行不变，深链接及未知API/静态404；没有把错误当空。',[],['backend-probes.json','edge-demo-attempt04.json']),
 ('11','已测','Edge158.0.4370.45 headless=new，1280×720/100%及1440px、900/640px，真实CDP Tab/Enter/输入，字段标签关联/焦点、长文本转义/换行，实页tokens与五组对比度。未宣称A人工、OS切窗实测或完整无障碍认证。',[],['edge-demo-attempt04.json','edge-development-attempt02.json','frontend-probes.json']),
 ('12','失败','空库、含既有账号/profile/head的v5升级/备份/幂等、外键/原迁移字节、真实停服重启、Vite代理及Waitress构建模式已测；所要求状态/version/updated_at不存在，不能确认其持久化。',['Y21-F01'],['backend-probes.json','edge-process-restart.json','edge-development-attempt02.json','input-verification-final.json'])
]
ac=[{'ac':'AC-2.1-'+n,'status':status,'details':desc,'findings':f,'evidence':e} for n,status,desc,f,e in coverage]
pc_rows=[
 ('PC-01','已测当前范围',0,'共享读事务和写锁后的当前权限；真实撤销/重置/伪造拒绝。'),
 ('PC-02','已测当前范围',0,'接口/服务/数据分层，最外层显式提交/回滚，中段故障回滚。'),
 ('PC-03','后续接续',None,'登记实体未引入，未执行登记NFR-2。'),
 ('PC-04','后续接续',None,'更新/按原登记ID结束尚未引入。'),
 ('PC-05','后续接续',None,'停用/管理关闭/重新启用尚未引入；不为补字段预建功能。'),
 ('PC-06','已测当前范围',0,'迁移保持原账号/申请/profile；真实重申/拒审/重审沿原账号。'),
 ('PC-07','已测复用范围',0,'合法CLI引导、head保持及当前解析；真实任免/交接后续接续。'),
 ('PC-08','失败',1,'Y21-E02：操作前未核实；CSRF、清内容、旧响应及密码重置分支另已测。'),
 ('PC-09','已测复用范围',0,'真实原找回及两个旧登录失效；既有完整自动回归另有覆盖，无新增密码实现。'),
 ('PC-10','已测复用范围',0,'真实Mock注册/找回调用和既有回归；不新增邮件规则或宣称本故事完成全部三用途验收。'),
 ('PC-11','已测复用范围',0,'MockSMTP、邮件构造受阻、无新增发送实现；真实邮件/未来接续不计通过。'),
 ('PC-12','后续接续',None,'登记预计/时区派生尚未引入；当前服务器时间字段缺口列F01，不虚构预计验收。'),
 ('PC-13','已测当前范围',0,'统一JSON/401/403/409/422/503、no-store、失败不当空及未知不重放；当前故事对象字段缺口另列F01。'),
 ('PC-14','已测当前范围',0,'正式配色/导航/页面层级/标签/键盘/长文本；缺失清单状态是F01，不把普通字段缺陷自动计PC。'),
 ('PC-15','已测当前范围',0,'真实CSRF/迁移/外键，独立连接竞争及第三连接，隔离虚构库与MockSMTP。'),
 ('PC-16','已测当前范围',0,'升级前备份、幂等及数据保持，输入前后摘要一致，保留失败/排除/缺测。')]
pc=[{'pc':p,'status':s,'event_pc_pairs':n,'notes':d} for p,s,n,d in pc_rows]
metrics={'independent_defect_events':2,'requires_modification':2,'pc_event_pairs':[{'event_id':'Y21-E02','pc':'PC-08'}],
 'pc_violation_count_in_checked_scope':1,'adr_event_pairs':[],'adr_conflict_count_in_checked_scope':0,
 'scope_note':'上述0/1仅属于已实际审查的本故事适用范围；未来或未检查项目计数为null；关联AD不等于已确认冲突。',
 'first_round_pass':False,'human_acceptance':None,'accepted_points':58,'personal_active_minutes':None,
 'personal_wait_minutes':None,'rework_after_acceptance':None,'post_acceptance_7_day_observation_started':False,'chat_id':None}
data={'round':'round-01','condition':'Y','story':'2.1','baseline':'7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5',
 'started_at':'2026-11-29T18:53:44+08:00','conclusion_frozen_at':stamp,'conclusion':'需修改','product_changes_made':False,
 'findings':findings,'ac_coverage':ac,'pc_coverage':pc,'metrics':metrics,
 'future_followups':['2.2登记/P07及NFR-2完整30轮','2.3完整计划/联系信息及全系统NFR-1','改名/停用/启用及真实任免/交接E1-R4'],
 'not_executed':['共同约定排除backend/tests/test_git_checkout.py','共同约定deselect原Git历史迁移用例','A本人验收/接受','真实SMTP及AutoDL','OS窗口切换、手动鼠标体验及完整无障碍验收'],
 'service_stop_evidence':'service-stop-final.json'}
(OUT/'findings.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
table='\n'.join(f'| AC-2.1-{n} | {s} | {d} | {", ".join(f) or "—"} |' for n,s,d,f,e in coverage)
pc_table='\n'.join(f'| {p} | {s} | {"留空" if count is None else count} | {d} |' for p,s,count,d in pc_rows)
report=f'''# Y / 故事2.1 首轮独立代码评审

首轮结论：**需修改**。发现2项P2，均未修复；本故事不通过首轮评审。此结论不等于A人工接受，不标done，累计接受仍58点，接受后7天返工观察未开始。

开始：2026-11-29 18:53:44 +08:00。结论冻结：{stamp}。工作目录：`{ROOT}`。同日边界：2026-11-30 00:00 +08:00；本轮在边界前完成。可核对聊天ID留空，执行会话号和可视化UUID没有用作聊天ID。

操作者在本新评审聊天确认6.1sol / High / Full access、同一电脑和Codex宿主；不推测后端型号，其余不可核实设置留空。中文、顺序工作，无子agent，未调用主项目或全局同名项目技能。

## 首轮发现

### Y21-F01 · P2 · 缺少服务器初始清单状态、版本和更新时间

位置：`backend/migrations/0006_servers.sql:1–7`、`backend/app/data/servers.py:4–13`、`frontend/src/views/ServersView.vue:58–62`。

AC-2.1-01要求新增对象带enabled=true及初始version/updated_at，AC-04要求成员读取一致的清单启用状态，AC-12要求这些值持久化。实际0006只有id/name/description/created_by/created_at，接口仅返回id/name/description，两个页面均没有清单状态。新增→另一成员读取→停服重启闭环能够保持现有三字段，却无法满足上述状态和版本断言。

证据：`backend-probes.json`中的schema、首个创建请求/响应及第三连接记录，`edge-demo-attempt04.json`的counterexamples及`edge-demo-attempt04-member-1280.png`，`edge-process-restart.json`。`name`可同时承担显示名/规范键，不以字段拼写差异凑问题；实质缺失是enabled/version/updated_at及清单状态。需要补当前对象合同，不要求实现未来改名或启停。

### Y21-F02 · P2 · 清单操作前没有重新核实当前身份

位置：`frontend/src/servers.js:34–39、54–63`、`frontend/src/views/ServersView.vue:17–19`。

AC-2.1-07、PC-08和technical-contract §3.2明确要求操作前核实。实际save/load只检查内存里的allowed/canSave，随后直接发业务请求；部分拒绝后才auth.check。页面保持前台时，新增不会先重核，敏感内容也没有经历操作前核实阶段。Edge真实键盘提交的请求序列与真实createAuth/createServers独立probe均确认新增context检查次数为0。

证据：`edge-demo-attempt04.json#/counterexamples/0`、`frontend-probes.json#/counterexamples/0`。服务端逐请求及锁后授权独立测试有效，未据此认定越权或共享数据泄露；本发现仅针对缺失的前端契约步骤。计一次(Y21-E02, PC-08)。AD-4核心会话/后端授权选择仍成立，不将相关性自动计作ADR冲突。

## 输入、完整差异与隔离

共同基线声明及BASELINE-ID均为`7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5`。已独立重算SHA-256：REVIEW-INPUTS的608个条目、标准202个条目、submission的158个条目（路径相对submission），合计968次清单核对；根可运行副本另有127个对应文件核验，全部相符。收口复核仍0不符。baseline/code的111项及baseline/tools原运行器只读。

完整读取AGENTS及project-context（预检已完整读取且上下文保留）、完整PRD及三份生效修订、架构AD-1—AD-7、technical-contract、verification-plan、local-runbook、DESIGN、EXPERIENCE、epics故事2.1全文/适用AR/UX及相关批准决定、metrics-protocol。202是完整标准清单的份数，不声称202份均进行了全文语义审阅。`read-scope.json`记录读取范围。

完整审查原交付baseline.diff的1261行和auxiliary.diff，并读取当前接口/服务/数据/迁移/Vue及共用授权、错误、路由、事务和配置路径。独立重建全部27个差异块（14个共同基线文件修改、1个运行器修改、12个新增源码/测试/工具），与差异及source-files清单一致；未只看开发者摘要。开发SELF-CHECK及日志历史只作来源，未作为本次通过证据。

只使用本project内部项目材料；未读取父/兄弟、原开发、其他条件、coordinator、主项目或个人项目资料，未执行Git/远程项目检索。原需求/交付说明中的旧开发路径未跟随访问。历史规则冻结/数字和规划reviews/前置接受保持原字节，仅用于追溯；当前状态按REVIEW-STATUS接续，不重复确认G-A。

## 实际验证与工具限制

| 检查 | 实际结果及边界 |
| --- | --- |
| 工具/依赖 | Python3.14.5、SQLite3.50.4、uv0.13.9、Node24.16.0、npm11.13.0；按锁独立安装，未升级依赖 |
| 后端回归 | 488 passed、1 deselected；按共同约定忽略test_git_checkout.py及指定原Git历史用例，**不称全量通过**；Junit及原输出保留 |
| 前端回归 | 231 passed、0 failed；这是独立重跑，不是照抄开发自检 |
| 构建 | Vite8.3.8构建51模块；输出runtime/build，不覆盖封存frontend/dist |
| 独立后端probe | 70项预期行为检查符合；另保存F01契约反例。真实请求/文件库/CSRF、同/不同名独立连接竞争、第三连接、锁后失权、真实撤销/找回、5秒忙碌/故障回滚、备份升级及原数据保持 |
| 独立前端probe | 6项行为/对比度检查符合；另保存F02契约反例。真实模块核实失败、同步清内容、旧响应、未知不重放及核对 |
| 实际Edge | 158.0.4370.45，headless=new，独立新user-data-dir/cache；通过CDP输入/Tab/Enter操作，**不是A人工验收** |
| 浏览器检查 | 成功运行共36个断言：demo18、identity11、process-restart1、development2、native-lifecycle4；截图、网络元数据、DOM及窗口尺寸另存 |
| 两运行模式 | Waitress构建后同源demo、Vite5141→development5041代理均完成真实键盘新增/跨会话读取；8041真正停服后重启，同ID/内容保持 |
| 窗口/可操作性 | 1280×720 CSS px、deviceScaleFactor=1；1440px参考及900/640px；字段错误关联与焦点、长文本/HTML转义及无整页横溢。无实际宽表，未声称额外表格操作 |
| 生命周期 | 延迟响应/身份重核控制用合成事件，明确记录；另以浏览器原生历史后退触发实际pagehide/pageshow并验证撤销后的旧页清理 |
| 停止 | 本轮所有服务均Ctrl+C，Edge以专用CDP Browser.close关闭；8041/5041/5141/9241均0监听 |

依赖环境在runtime/.venv，uv/npm缓存及空配置显式定向runtime；前端依赖生成在frontend/node_modules，构建在runtime/build，测试临时路径在runtime。没有借用开发/主项目环境。虚构口令、OTP、Cookie、flow/grant和配置秘密未写入报告或截图内容；新建的私有资料仅留runtime。MockSMTP替代真实邮件，真实邮件0；未操作AutoDL。库/SMTP守卫blocked_events为空。Full access为受控读取，未宣称操作系统强隔离或完整文件访问系统审计。

工具失败与产品反例分开：Edge前两次因CDP Enter缺文本事件未提交，第三次为辅助器选择器表达式转义；开发路径首次预期漏trim尾部空白；原生生命周期首次CDP启动尚未就绪。均保留各次JSON/log及另存重测。收口校验脚本实际0不符，PowerShell记录器因空LASTEXITCODE误报失败，保留原记录并修正记录器的空值处理；没有修改或重测产品来改变反例。部分Python中文控制台输出发生编码显示失真，结构化UTF-8 JSON/XML和数值结果用于核对，不补造或改写原log。详见tool-failures.json。

## 逐AC覆盖

“已测”仅指本故事当前适用断言；失败行同时保留已通过子项，不将其整项标通过。原始标准没有改写。

| AC | 状态 | 证据范围及限制 | 问题 |
| --- | --- | --- | --- |
{table}

逐项证据数组与后续接续见findings.json。AC-01/04/07/12失败，其余8项当前范围已测。未进行OS窗口切换的人手操作、完整无障碍认证、A本人检查/接受；这些缺测不冒充成功。原生后退已补真实浏览器证据。

## PC、ADR与DOD口径

| PC | 检查范围 | 本轮事件对计数 | 结果说明 |
| --- | --- | --- | --- |
{pc_table}

独立缺陷事件2；需修改问题2；已检查范围PC事件对1，去重键为Y21-E02+PC-08。已检查范围ADR冲突0：AD-1分层、AD-2同源Vue与两模式、AD-3 sqlite3/编号SQL/稳定ID/唯一、AD-4后端当前数据授权与Cookie、AD-5短事务/锁后重验均已核验；AD-6仅复用合法唯一head，AD-7无新增实现并使用MockSMTP。没有因普通字段缺陷或前端步骤遗漏自动添加ADR冲突。未来未检查范围留空，不能把0扩为所有未来功能。

DOD-01：因四项AC存在失败不满足；DOD-02：首轮问题未关闭，不满足。DOD-03：本轮评审证据已生成，未擅自同步产品/批准标准。DOD-04：未进行A人工接受，留空。DOD-05：不修改故事/冲刺状态，不标done。DOD-06：本报告及证据可交接，剩余义务明确。未把独立评审当人工接受、老师门禁或外部价值。

## 后续与封存

本轮只记录，不修产品。后续修复须在两组首评均保全后由操作者安排，本聊天未传递发现给其他条件。首次结果不覆盖；如有复验另建round-02等目录。

登记/P07和NFR-2完整30轮、完整NFR-1共享登记正向矩阵、改名/停用/启用、真实角色任免/交接与E1-R4按未来故事接续。FR-11登记闭环、FR-7完整计划查看、全系统FR/NFR均未计整项通过。

个人有效投入/等待、可核对聊天ID、接受及接受后返工指标缺测留空；不从工具墙钟或故事点推算。新证据的摘要和写入清单见outputs-manifest.json、generated-files.json及io-summary.json。请操作者将本轮结果带回协调聊天封存；本聊天不访问该聊天或目录。
'''
(OUT/'report.md').write_text(report,encoding='utf-8')
session=read('session.json');session.update(conclusion_frozen_at=stamp,review_conclusion='需修改',findings_count=2,service_stop_verified=True)
(OUT/'session.json').write_text(json.dumps(session,ensure_ascii=False,indent=2),encoding='utf-8')
(OUT/'first-conclusion.sha256').write_text('\n'.join(hashlib.sha256((OUT/n).read_bytes()).hexdigest()+'  '+n for n in ['report.md','findings.json'])+'\n',encoding='ascii')
print(json.dumps({'conclusion':'requires_modification','findings':2,'frozen_at':stamp,'first_round_files':['report.md','findings.json']}))

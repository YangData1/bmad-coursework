# 故事1.1首轮新聊天顺序评审

**结论：需修改。成立问题1项，P2；未修复。故事保持review，规格保持in-review。**

评审日期：2026-11-23，Asia/Shanghai。实际聊天ID：`01a2040b-a2b6-7603-8d88-42d8709c5bc5`，来自本进程`CODEX_THREAD_ID`，与开发聊天`01a20383-990f-7d61-bdd7-d18a408198f7`不同。会话准确起止、消息数、A的有效投入和等待分钟未测量，均留空。此次是同一评审助手在新聊天中的顺序评审，没有子agent或独立并行评审员。

## 输入与执行边界

- 真实基线及当前HEAD：`8c3177de7754025502783871d8eae2a6eae4944c`；评审对象为其上的完整未提交故事工作区，不以HEAD代表已提交实现。
- 输入为`../after-manual-03/`，manifest SHA-256：`9c5e445faca837d6d7e6c7c657676351519d62fb7f4bfdb0a88b338db48b0d45`；完整补丁SHA-256：`5d5ee2f822867d24258537f48bf8e5cb9f900b08b791a0457443b6c44883cdfa`。
- 补丁统计：109个文件，文本新增3732行、删除70行，二进制12个；补丁共15,370行。
- 开始时109个输入文件逐一匹配；完整补丁从当前已跟踪及未跟踪输入重新构造后逐字节摘要相同；ZIP中109个快照也相同。无既有输入漂移，无需创建替代封存。详见[input-verification.json](input-verification.json)及[差异统计](diff-numstat.txt)。
- 六个保护项全部一致，主索引为空；无关误生成文件仅核对未改变，不展示、复制或纳入其内容。旧开发失败、自检、封存和人工记录均保留。
- 已完整读取根AGENTS及规则主文，随后读取正式epics故事1.1全部14项AC、PRD及M3重发修订、架构、technical-contract、verification-plan、local-runbook、DESIGN、EXPERIENCE、规格、交接、当前原生冲刺状态/准备任务、T-01接受、README和metrics-protocol；契约指纹见input-verification.json。读取并核对A的脱敏原始结果JSON。
- 使用已安装`bmad-code-review`。按本次用户要求，将默认并行层改为同一助手依次做缺漏扫描、边界路径、验证覆盖、AC审计；不宣称无上下文盲审或多个独立评审员。不使用最低发现数。用户授权本次完整评审优先于技能额外确认、修复、状态更新和下一故事选项；应用/规格/冲刺文件均未修改。

## 成立问题

### S11-REVIEW-001 · P2 / medium · 前端拒绝后端合法接受的IDNA域分隔符

**位置：** `frontend/src/registration.js:15`；实际消费位置`frontend/src/views/RegisterView.vue:45`及`:46`。对照后端`backend/app/services/registration_inputs.py:19`及`:24`。

前端邮箱正则强制域中出现ASCII点号`.`。输入`Test@例子。中国`、`Test@例子．中国`或`Test@例子｡中国`时，后端既有解析器均合法接受，并生成相同的`Test@xn--fsqu00a.xn--fiqs8s`键；页面却立即显示“请输入有效的完整邮箱地址”，在调用`/start`前返回。采用这些IDNA等价分隔符的使用者无法从注册页面继续，即使后端已支持其地址。

**契约：** AC-1.1-04、technical-contract §2邮箱域IDNA处理，以及注册页合法输入应进入验证流程的要求。此问题没有占用、覆盖或泄露账号，不将它扩大为唯一性失效；优先级P2。属于本次新增前端输入缺陷，不自动归为PC违反或ADR偏离。

**实际复现：** [idna-probe/idna-browser.json](idna-probe/idna-browser.json)、[第三连接和解析结果](idna-probe/result.json)、[页面截图](idna-probe/idna-rejected.png)。Edge 158.0.4370.33、临时文件库、强制MockSMTP、虚构地址。三种输入均停在第1步，邮箱错误关联且焦点落到邮箱，`start`请求数均为0；相同虚构输入通过真实CSRF直接请求同一服务得到HTTP200 / MAIL_ACCEPTED。不同本地部分的普通点号正向对照从页面进入第2步。第三连接核对0账号、2个预期准备流程，无真实投递。

**覆盖核对：** 查阅`frontend/tests/registration.test.js`、`backend/tests/test_registration.py`及`scripts/verify_registration_edge.mjs`，并在backend/frontend/scripts的JS、MJS、PY、Vue文件中检索`validateDetails|例子|xn--|IDNA`。现有后端IDNA例使用ASCII点号，前端无此等价分隔符的成功断言；既有130/7项全部通过仍不能检出本缺陷。

**修复要求：** 使前端预校验接受后端解析器认可的IDNA域分隔符，并保留换行/明显错误拒绝及本地部分原样语义；增加该输入的前端回归与页面到`/start`的对照验证。不得通过收窄原IDNA契约或修改规则文件消除问题。本轮仅记录，应用和既有测试未改。

## 本轮实际验证

| 项目 | 预期与实际 | 证据 |
| --- | --- | --- |
| 完整后端 | 130通过；包装器阻断真实SMTP构造，意外真实连接尝试0。真实迁移、外键、CSRF、临时文件库，包含独立连接竞争及故障回滚 | [backend.log](backend.log)、[backend-result.json](backend-result.json)、[入口](run_backend.py) |
| 前端现有测试 | 7通过，无跳过；主要验证纯输入函数及fetch客户端，不能把它们统称完整Vue页面测试 | [frontend.log](frontend.log) |
| 构建和运行 | Vite构建、Waitress同源、注册/登录深链接及404、Vite相对API代理；全部执行成功 | [runtime/runtime-results.json](runtime/runtime-results.json)、runtime同目录命令日志 |
| 浏览器联动 | Edge158.0.4370.33；1280×720、1440×900、640×720、deviceScaleFactor=1。两次虚构注册、错误码、前导零、密码清空、冷却、响应接收阶段丢弃后手动核对、导航和持久存储检查 | [runtime/edge-results.json](runtime/edge-results.json)、同目录PNG；已查看第1步/窄窗第2步/成功页图片 |
| 持久化 | 第三连接核对2账号/2消费/2关闭；停止、重启隔离服务后ID、键、scrypt、none/member及消费关闭状态不变 | runtime/runtime-results.json及restart.log |
| 新增IDNA探针 | 观察并确认当前缺陷，脚本成功退出表示复现断言成立，**不表示AC-04通过** | [run_idna_probe.py](run_idna_probe.py)、[probe-idna.mjs](probe-idna.mjs)、idna-probe/ |

环境及安装包实际版本见[environment.json](environment.json)。本轮没有重新安装干净依赖；原`clean-01`安装证据经指纹与内容核对，仍属于开发证据。本轮所有发送均MockSMTP；没有发送/重发真实邮件，没有修改本机配置、真实账号或数据库，也没有在真实库建立head或提权。既有隔离测试中的最小head结构探针不是T-02实施。

## 全部14项AC核对

以下“无新增问题”仅针对列明静态/自动检查范围，不把剩余人工项写成通过。

| AC | 代码及本轮执行证据 | 评审判断与边界 |
| --- | --- | --- |
| 01 正常闭环 | `test_happy_path_scrypt_no_session_secrets_and_result`、Edge两次注册及重启；账号none/member、消费/关闭、Cookie仅CSRF、不自动登录、回P01 | 无新增问题。A真实收信/用码/成功提示另有既存实际记录；未替A操作 |
| 02 登录名 | `test_login_boundaries`、duplicate/final-recheck、same_login竞争；Vue输入规则及就近错误 | 无新增问题；A只确认已记录的1字符等指定输入，不外推其余人工边界 |
| 03 密码 | Unicode码点、Nd/全空白/长短、scrypt及大小写/首尾空格核对，前端7项、密码清空和持久存储检查 | 无新增问题。测试密码均虚构；未读取真实密码/哈希 |
| 04 邮箱 | invalid/keys/no-alias、重复及最终重查，IDNA独立页面/API对照 | **不满足：S11-REVIEW-001。** 其他重复/唯一分支无新增问题；A同邮箱拒绝已有证据 |
| 05 格式及绑定 | `001234`、ASCII字符串、capability/target/generation/submission_version、cross-flow/purpose；静态HMAC上下文及常量比较 | 无新增问题；换邮箱/找回业务未实现，不要求提前交付，也未计实际业务联动通过 |
| 06 时效及次数 | 599999/600000/600001ms、第1—5错逐次第三连接核对、成功复用拒绝、第五错/正确两序 | 无新增问题；不是A亲自做过时间/错误次数操作 |
| 07 重发 | 59999/60000ms、另一客户端、旧token/代次/旧值拒绝、新值重抽、失败不恢复、重发/验证两序 | 无新增问题；刷新/离开流程恢复体验的人工项仍待补 |
| 08 SMTP | 两种TLS模拟、认证/MAIL/RCPT/DATA拒绝、提交超时、接受后QUIT、回写失败prepared仍验证、网络等待期间另一注册完成、晚回调不复活 | 无新增问题。独立请求/连接及第三连接已核对；真实QQ正常结果沿原记录，真实异常未重演 |
| 09 并发 | same_code/same_login两个独立客户端和连接、屏障、重叠时间、第三连接核对胜者ID/键/消费/关闭；`backend.log`含实际trace | 无新增问题；不计作NFR-2登记30轮 |
| 10 原子性 | 创建账号后和消费后关闭前故障、整体回滚、解除故障原码再成功；唯一竞争失败不消费、不覆盖 | 无新增问题；A未亲自注入故障，不能代填 |
| 11 防护 | 全局真实CSRFProtect、字段白名单、伪造资格/管理身份拒绝、流程能力绑定、共享/管理未交付404、no-store与JSON白名单 | 注册适用范围无新增问题；未来有实际共享数据及正向对照时再验完整NFR-1 |
| 12 状态与未知结果 | UI字段/邮件三态/禁重复；实际最终响应被丢弃、手动状态核对后回成功页，未自动重放 | 除AC-04的错误拒绝外无独立问题；A异常体验仍未报告 |
| 13 页面 | 正式tokens、标签/aria关联、44px、Tab/Enter、三视口及PNG读取；无共享导航 | 自动范围无新增问题；**A精确CSS视口、第二步完整键盘及窄窗操作仍待验。** 自动脚本未覆盖第二步所有控件的完整Tab遍历；不以截图补足 |
| 14 持久化与证据 | 注册服务重启核对、0001→0002/backup、真实Git LF检出和内容改动拒绝测试；原真实邮件/人工原始JSON核对 | 技术范围无新增问题；未重新执行干净安装或真实QQ；修复复验、人工剩余项及最终接受未完成 |

## PC适用性与ADR核对

| PC | 本故事检查范围与结论 |
| --- | --- |
| PC-01 | 注册不建立会话或资格；伪造authority字段拒绝。完整登录/共享当前授权尚未引入，不据404宣称全NFR通过 |
| PC-02 | API→服务→参数化数据操作；唯一事务负责人、锁外hash/SMTP、退出显式close；故障和SMTP等待复验无新增问题 |
| PC-03 | 登记未结束唯一/多人共享不适用，NFR-2留未来故事 |
| PC-04 | 更新/按原ID结束不适用 |
| PC-05 | 服务器停用/重启用不适用 |
| PC-06 | 注册邮箱及登录名独立唯一、stable ID、none/member适用；其余资格/资料/平台关联未引入，不替代后续业务链 |
| PC-07 | 仅正常无head拒绝/显式bootstrap限制适用，既有隔离测试复验；未建立实际head，任免/交接及T-02不适用 |
| PC-08 | 注册修改CSRF、no-store、能力内存、不存敏感资料适用；完整旧登录/权限变化页面链留后续 |
| PC-09 | 注册密码策略及scrypt适用，无新增问题；登录/重置/全部旧登录失效不适用 |
| PC-10 | 注册scope/用途/目标/能力/代次/资料版本、600/60/五错/一次消费及竞争适用，无新增问题；其余用途完成点留1.8/1.9 |
| PC-11 | 注册SMTP一次有界锁外调用、四态、QUIT/回写失败/晚回调均查阅并复验，无新增问题；没有真实异常发信 |
| PC-12 | 注册时刻UTC毫秒和API的Z时间已核对；具体预计、延期和派生过期不适用 |
| PC-13 | 相对API、JSON/code/request_id、状态码、白名单、未知结果先查、404等注册适用段已核对，无独立新增问题 |
| PC-14 | P02同页步骤/P01返回、tokens、焦点/错误/窄窗适用；人工剩余项保留，确认弹窗/登记收尾不适用 |
| PC-15 | test强制新临时库/MockSMTP/CSRF；并发同文件独立客户端/连接/屏障/第三连接已核实；E1-R1—R4未计执行 |
| PC-16 | 0001/.gitattributes未变、0002 LF及旧库升级/backup、脱敏和历史失败保护已核对；没有改真实数据库摘要或删库 |

AD-1/2/3/4/5/7的注册适用约束及AD-6的bootstrap限制未发现独立偏离；其余业务未实施。已检查范围中PC违反和ADR冲突各0，**不等于普通评审发现为0，也不表示未来不适用部分已通过**。S11-REVIEW-001按普通AC/输入缺陷记1个事件，不增加PC/ADR计数。

## 需修复、补验与未执行项

1. 修复S11-REVIEW-001并增加等价IDNA域分隔符的前端/页面回归，在后续明确修复任务中复验；本轮不修改应用。
2. 开发/验收聊天接续A未测的精确1280×720 CSS/100%基线与1440px参考、第二步全部键盘/焦点路径、第二步窄窗及长地址完整查看；保留已确认第一步和真实邮件事实。对10分钟/五错/重发/刷新重办及发送/结果不明的人工体验按AC核对未做部分；故障注入和技术测试继续注明自动化，不要求A破坏真实库或未经授权重发邮件。
3. 修复及人工剩余项汇总后，另在开发/验收聊天办理最终人工接受。当前accepted_at、完成点数及done后返工仍不填，不计13点完成。
4. 不执行1.2、T-02或其他故事。1.7/2.1继续冻结。完整NFR-1、NFR-2及E1-R1—R4保持正式epics指定后续接续，不在本次补造结果。

## 记录与可复现入口

从项目根依次执行（每个入口拒绝或需使用新输出路径保留旧结果）：

```powershell
uv run --frozen python evidence/reviews/1.1/round-01/run_backend.py
npm.cmd --prefix frontend test
uv run --frozen python scripts/verify_registration_runtime.py --output 新的本轮运行目录
uv run --frozen python evidence/reviews/1.1/round-01/run_idna_probe.py
```

`run_backend.py`的backend.log使用独占创建，`run_idna_probe.py`的idna-probe目录也拒绝覆盖；复验时应复制入口到新的评审/修复目录并记录新输入。本次没有修复后重测证据。

真实事件见[findings.json](findings.json)，会话见[review-session.json](review-session.json)，汇总按metrics-protocol更新work-sessions.csv、issues.csv、metrics.csv。只有本轮评审输出和这三份度量表新增/更新；末次输入/保护核对及输出指纹见[final-checks.json](final-checks.json)与[output-manifest.json](output-manifest.json)。原封存始终代表评审开始时输入；本轮度量更新不回写原封存。

# 故事1.9首轮独立代码评审

**结论：需修改（1项P2产品问题，未修复）。** 后端464项、前端196项、构建及既有两模式Edge脚本本轮均通过，但新增Edge反例确认：重置前旧Cookie会在公共找回页切回或重新打开时反复触发登录提醒，打断P03。不能据开发自检或既有测试通过认定本轮评审通过。

评审日期：2026-11-25，北京时间。使用已安装`bmad-code-review`，新聊天单一评审者顺序执行；未启动子agent，不声称存在多名独立评审者。按用户明确要求覆盖技能默认并行、最低发现数、修复选择、自动状态回写及下一故事步骤；只新增本round证据，送审规格及原生状态保持in-review/review。A本人检查仍0/15，接受留空，本故事8点未计入，累计已接受50点不变。

## 送审范围与来源

- 实际HEAD/真实基线：`6b94dc1c8b49bc0a25c614372a746819417661df`；分支main；开始和结束索引均无暂存。
- 完整读取根`AGENTS.md`及`_bmad-output/project-context.md`后，读取`new-review-request.md`、全部`files.txt`及2046行`source.patch`，逐文件追踪实际实现与调用者。
- [scope-check.json](scope-check.json)：189个交付文件、13个保护文件、2个派生文件共204项原字节长度/SHA-256全部一致，无送审漂移。保护对象包括根规则、依赖锁、0001—0004迁移、公共测试隔离前置与隔离反例。
- 完整源码范围26个文件，新增1682行、删除31行。[patch-replay.json](patch-replay.json)：独立在新临时目录从真实基线重放补丁，退出0；26个文件按Git规范LF全部等于当前源码；实际修改/新增源码集合与交付范围一致，无遗漏或夹带。未操作项目索引。
- 正式验收依据为[epics故事1.9全部13项AC](../../../../_bmad-output/planning-artifacts/epics.md#故事19通过邮箱验证重设密码并使全部旧登录失效)，并核对1.6找回不恢复资格、1.8引入grant后的换邮箱失效义务及E1-R2/R3/R4。
- 相关契约：PRD FR-2/13、BR-19/20/25/31及NFR-1；M3重发修订；ARCHITECTURE-SPINE AD-1/2/3/4/5/7；technical-contract §1/2/3/5/6；verification-plan §1/2/4/5/6；local-runbook；DESIGN和EXPERIENCE的P01/P03/F2、同页步骤、身份变化和结果不明规则。另核对D-026/027/033/035/056/057/080/082/083/098/166及实施规格，不用旧规划状态替代当前sprint-status。

## S19-R1-001 / P2 / medium：旧Cookie的重置提醒反复中断公共P03

**分类：本故事新增公共找回页与既有身份提醒机制的集成缺陷；不是单纯缺测试，也不作为无关既有问题延期。** 对应AC-1.9-01公共本人找回、AC-1.9-12同页办理及切回流程，FR-13、UE F2。

**定位：** 新增公共路由在[frontend/src/router.js:20](../../../../frontend/src/router.js#L20)，该路由仍执行第30行`auth.check()`；[frontend/src/App.vue:8](../../../../frontend/src/App.vue#L8)的`routeNotice`只排除P01，第19—25、28—39行在focus/pageshow/身份状态变化后无条件应用提醒跳转；[frontend/src/auth.js:39](../../../../frontend/src/auth.js#L39)每次收到SESSION_RESET都重新设置`identityNotice`。匿名分支的`acknowledge()`只清内存提醒（第114—128行），旧Cookie保留。P03离开时[PasswordResetView.vue:26](../../../../frontend/src/views/PasswordResetView.vue#L26)会dispose，清除本页流程能力。

**实际复现：** 全新`.analysis/review-isolated-*`虚构库，通过原注册/申请API、真实T-02 CLI、正式审核准备；两个独立Edge profile，MockSMTP，无真实邮件。

1. profile A用原密码登录ID2；profile B通过真实P03/Mock收信验证重置ID2密码。
2. A触发身份核实，得到401/SESSION_RESET，清除旧本人内容并回P01；关闭提醒。
3. 点击“通过当前邮箱找回密码”：此时确实能进入`/password-reset`，不能报告为“点击入口始终失败”。在该页填当前邮箱后触发focus事件，实际又回`/login`、重开重置提醒，P03表单消失。
4. 直接重新打开`/password-reset`同样被送回P01。仅在评审工具中显式调用带CSRF的退出接口清理该Cookie后，同一浏览器才可稳定重新打开P03。

**影响：** 旧登录因成功重置而失效后，本应无需密码办理的公共找回会再次受旧Cookie提醒影响。用户切去邮箱再切回、重新打开找回页，会丢失当前页面及其内存能力；已经关闭的旧提醒不是新的身份变化。P01在匿名状态没有退出按钮，无法在现有界面中先清理该Cookie来解决。未观察到恢复敏感内容或绕过服务端授权；问题是恢复入口/办理可用性。

**证据：**

- [public-recovery-01/results.json](public-recovery-01/results.json)：首个反例，点击进入为true，直接重开为false，退出后对照恢复为true；[原始失败日志](public-recovery-01/edge.log)、[实际执行的派生脚本](public-recovery-01/executed-probe.mjs)保留。
- [public-recovery-02/results.json](public-recovery-02/results.json)：补充触发后，`clicked.reset_form=true`，`focused.reset_form=false`，`direct.reset_form=false`，后两者均`path=/login, modal=true`；context仍401/SESSION_RESET；显式退出对照恢复P03。[原始失败日志](public-recovery-02/edge.log)、[切回后截图](public-recovery-02/old-cookie-recovery-focus.png)、[实际执行脚本](public-recovery-02/executed-probe.mjs)。两轮反例均退出1，尚无产品修复或修复后通过记录。
- 测试使用真实稳定Edge158.0.4370.33、HTTP和Cookie；focus事件由CDP注入，不冒称A实际切窗验收。直接重开使用Page.navigate。均为demo同源模式；此新增反例未另跑Vite，不将共享代码推断写成该模式实测。

**修改方向（仅建议，未实施）：** 安全处理已失效Cookie/已关闭提醒与公共P03的关系，保留旧受保护页清理和新密码重登要求，同时允许公共找回在切回/重开后继续办理。补覆盖“已有重置失效Cookie→关闭提醒→P03→切回/重开”，并核对已有验证码/grant步骤不会被同一旧事件销毁。无需改变批准契约或引入新登录方式。

## 本轮实际执行

| 验证 | 本轮结果 | 原始证据 |
| --- | --- | --- |
| 普通后端入口`uv run --frozen python -m pytest -v -s` | 464通过，0失败，152.16秒；无skip | [backend-full-01.log](backend-full-01.log)、[exit=0](backend-full-01.exit.txt) |
| 普通前端入口`npm.cmd --prefix frontend test` | 196通过，0失败/skip | [frontend-01.log](frontend-01.log)、[exit=0](frontend-01.exit.txt) |
| `npm.cmd --prefix frontend run build` | 成功，Vite8.3.8 | [build-01.log](build-01.log)、[exit=0](build-01.exit.txt) |
| `uv run --frozen python scripts/verify_password_reset_runtime.py --output evidence/reviews/1.9/round-01/runtime-01` | demo/development既有Edge检查及同库重启通过，实际Edge158.0.4370.33 | [runtime结果](runtime-01/results.json)、[demo](runtime-01/demo/edge/results.json)、[development](runtime-01/development/edge/results.json)、[调用日志](runtime-01-invocation.log) |
| 评审新增公共P03反例01 | 失败，确认直接重开被旧Cookie提醒打断 | [结果](public-recovery-01/results.json)、[调用日志](public-recovery-01-invocation.log) |
| 评审新增公共P03反例02 | 失败，进一步确认focus切回触发；清Cookie对照通过 | [结果](public-recovery-02/results.json)、[调用日志](public-recovery-02-invocation.log) |

两轮补充反例的可复现入口：[probe_public_recovery.py](probe_public_recovery.py)、[probe-public-recovery.mjs](probe-public-recovery.mjs)。命令为`uv run --frozen python evidence/reviews/1.9/round-01/probe_public_recovery.py --output <本故事新的输出目录>`；现有目录不得覆盖。每轮实际派生脚本分别保存在对应目录，第一轮不随后来补充focus检查被改写。

既有runtime工具在JSON中写死`independent_review:false`，本轮保留工具原件，不改flag冒充多评审者；本轮实际执行归属见此报告和[execution-context.json](execution-context.json)。浏览器机器操作不等于A人工检查。首个普通后端日志的部分中文print存在控制台编码乱码，原件保留；用例名、PASSED、隔离字段、退出码和汇总可核对，后续Python工具显式UTF-8。

## 五个重点的独立判断

| 重点 | 判断与证据边界 |
| --- | --- |
| 验证消费/签发、最终四项原子完成及回滚 | 服务层最外层事务负责提交；数据层无提前提交。finish锁外比较/哈希，锁内重验grant/截止/hash/auth_version/email_version；consume_grant→replace_password（hash与auth_version同SQL）→close_capabilities共同提交。验证码两阶段、改密三阶段故障和DATABASE_BUSY均实际通过，四表快照核对完整回滚。未发现原子性缺陷。 |
| 多独立旧登录、旧密码、旧页/在途响应 | 两份独立Cookie各5个已交付受保护读取入口401/SESSION_RESET、no-store、无data；双入口旧密码拒绝、新密码同ID、他人会话保持；晚共享响应不回填、旧本人/管理内容清除、准确提醒均实跑。此结果不能覆盖公共P03反例；S19-R1-001仍开放。其他已交付写入口的当前版本核验另沿共用current_account/require_scope及既有授权回归检查；未将五个URL表格冒称穷举全部HTTP路径。 |
| 重复、并发、登录竞争和能力边界 | 同码/同grant/scope并发、重发与验证/第五错受控先后、登录锁外验证与重置两序、旧哈希在途被新一轮重置超越、SMTP等待/晚回调均通过。使用同一临时文件库、独立请求/线程/连接、屏障/事件重叠及另连接落库核对；非顺序循环或独立内存库。用途/目标/代次/版本、600秒、60秒、五错、grant原截止/一次消费及CSRF反例通过。 |
| 密码/资格/换邮箱 | 核对复用的8—128码点/非全空白/非纯Nd/原值策略与scrypt；长度、补充平面emoji、组合字符、中文/空格、大小写、Nd/非Nd数字样例通过，相同当前密码不消费，历史密码允许。真实1.6撤销及重申未获批找回仍403；真实1.8换绑先于重置废旧flow/grant，反序则旧会话换绑SESSION_RESET，换绑中段故障共同回滚。原ID/邮箱/profile/申请/资格/角色/head及其他账号保持。未以样例测试宣称穷尽全部Unicode。 |
| 普通测试入口隔离 | 在执行前完整检查公共conftest、load_config与隔离反例。收集期即清应用/SMTP环境，配置根指向临时目录，逐用例隔离，test工厂强制临时库/Mock；审计钩子拒个人文件/数据库和真实网络。全量本轮TEST_ISOLATION越界尝试列表为空；all/single虚构污染子进程观察器config_reads/database/network均空；guards刻意触发的是复制库内虚构哨兵，且哨兵未改。未复发1.8个人配置读取问题。 |

## 逐项AC结论及剩余事项

| AC | 独立评审结论 |
| --- | --- |
| 01 当前邮箱/公共流程 | 后端与匿名正常流程通过；有旧Cookie时公共页切回/重开受S19-R1-001阻断，不能记完整通过。 |
| 02 码格式/时限/重发/次数 | 已执行适用自动断言通过。 |
| 03 邮件结果/锁外发送 | Mock及协议模拟/等待写入/晚回调通过；真实QQ未执行。 |
| 04 消费码/一次grant | 自动消费/故障回滚/截止、Edge验证响应丢失/刷新通过。 |
| 05 密码 | 已执行策略与当前/历史密码断言通过。 |
| 06 改密原子/回滚 | 已执行故障/忙碌/锁内复验断言通过。 |
| 07 全部旧登录 | 当前已交付入口适用测试、双独立旧会话、旧内容清理及晚响应通过；无未来业务覆盖承诺。 |
| 08 换邮箱联动 | 真实业务两种受控先后、旧flow/grant和换绑回滚通过。 |
| 09 正确码/grant/登录竞争 | 真实独立请求和另连接落库断言通过。 |
| 10 用途/账号/请求防护 | 已检查绑定、严格字段、CSRF、摘要、日志/URL/Cookie/持久存储及no-store断言；未发现新增越权缺陷。 |
| 11 原身份/资格/head | 真实审核/撤销/重申路径、有效共享对照、原ID/profile/申请/head保留通过；登记与日常任免/交接继续后续。 |
| 12 同页/UX/未知 | 常规两步、三种未知、键盘/焦点/窗口通过；公共旧Cookie切回分支失败，需修改。 |
| 13 真实邮件/持久化/联动证据 | Mock两模式与重启通过；真实QQ收信→用码→双入口新密码/全部旧登录闭环仍待验证，本AC未完整通过。 |

真实QQ是送审前已声明的待验证项，不重新包装成新产品缺陷；本轮发信0，未取得或沿用1.8发信授权，模拟结果不替代收信。A本人15项及明确接受未执行，不代填。未运行个人正常服务、未升级/访问个人数据库、未读取个人配置/既有凭据；只读取新虚构副本内新生成的工具口令/Mock码，均未输出到证据/聊天。

尚未引入的真实登记及终态保留、P06/P07/P08完整共享矩阵与新写入口、真实任免/降级/交接继续由正式E1-R2/R3/R4接续；NFR-2登记三类30轮尚不属于当前找回并发结果，未执行或记通过。1.7/2.1继续冻结，不开始其他故事、实验或候选产品代码。既有审核/换邮箱/context/IDNA独立浏览器脚本本轮未另外全套运行：只读取开发证据并运行本故事两模式脚本及普通完整测试，不把开发记录改成本轮执行。

## 历史、分诊和交接

- 开发首轮459通过/4失败、四项旧迁移基线断言修正、针对4项复测及最终464，仍原样保留在[开发failure-history](../../../acceptance/1.9/failure-history.json)及其原始日志。本轮没有覆盖开发历史。
- 本轮反例01/02均保留失败，不记“修复后通过”。01证明入口点击可进入而直接重开失败；02增加focus后的明确复现，是范围收窄和补证，不是另一个缺陷，也不是产品修复。
- 分诊：1项medium/P2→patch建议，仅记录为待处理；0项需要改变产品契约的决定；0项独立既有缺陷转延期。公共P03的旧Cookie覆盖缺口附属于S19-R1-001，不重复计数。真实QQ和未来联动是声明的剩余验证义务。
- 排除项：不能把“所有旧登录失效”误推为“其他账号也必须退出”；不能因源码中`UPDATE send_state`未改invalidated_at而直接认定failed码可用，verify_challenge明确拒绝failed，已消费状态也不被晚回调改写；未形成这些虚假发现。
- 只新增本round评审脚本、日志、截图和报告，及运行生成的忽略目录产物；没有修复产品、改根规则、代填人工验收、标done、暂存/提交/推送。结束核对见[final-checks.json](final-checks.json)。

后续只需按明确修复委托处理S19-R1-001，再保留本轮失败另开复验输出，并继续完成原有真实QQ/人工接受义务。当前结论不能作为故事完成或接受记录。

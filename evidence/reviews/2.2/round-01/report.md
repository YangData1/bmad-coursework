# 故事2.2独立代码评审：需修改

评审日期：2026-12-01，北京时间。收口时钟观测：17:31:09；不是用户消息精确时间或有效工时。

**结论：需修改。确认2项待修：1项产品加载状态缺陷、1项新增验证脚本时序缺陷；另有1项基线已存在的Git测试债务。没有修复源码。** 后端599项、前端314项通过及30轮并发通过，不足以关闭本次发现的页面交错问题。原始完整Edge命令两次失败，不能写成通过；只增加等待的评审诊断副本完成两模式及重启，不等于原工具已修复。

本聊天未参与本故事开发或修复。使用已安装`bmad-code-review`，完成配置/定制解析、上下文收集、源码路径/边界/验证缺口/AC核对及分流。按A明确指令由当前聊天顺序执行，不启动子agent；没有上下文隔离的Blind Hunter或多个独立评审者，不能冒称默认并行工作流原样完成。不执行技能中的凑最低缺陷数、再次请求继续/修复、自动改故事状态、done或开始下一故事。发现统一记录于此，实施规格及冲刺状态保持原字节，供原开发聊天接续。

## 待修发现

### R22-01 [P2 / medium / patch] 身份核实重叠后，详情永久停在加载态且无重试入口

- 位置：`frontend/src/usage-registrations.js:49—57、84—96`，调用上下文`frontend/src/views/ServerDetailView.vue:14—16、34—39`及`frontend/src/App.vue:18—24`。
- 触发：有效成员在P07点击“核对已保存结果”，本次`auth.check()`尚未返回时，切回窗口触发App的第二次`auth.check()`；第二次先完成，第一次稍后作为过时核实返回false。
- 根因：新身份核实会同步清空详情；第二次恢复authenticated时，组件因`state.verifying=true`跳过重新加载。第一次核实返回false使`read()`提前退出，而`load()`的finally只补载不同目标，不补载同目标。`verifying`归false后没有watch负责补载，最终身份有效、详情`idle`、`server=null`。
- 实际结果：Edge158.0.4370.45显示“正在读取服务器目标和本人登记…”，没有表单、核对或重试按钮；两个context请求均已完成，页面仍不能继续。整页刷新恢复。未观察到越权泄露或业务写入。
- 违反：AC-01/13的可完成读取及加载恢复；PC-08/13的身份核实与可重试状态要求。
- 证据：[状态模块复现](session-02/identity-overlap-model.json)、[真实Edge结果](session-02/identity-overlap-runtime/edge/result.json)、[截图](session-02/identity-overlap-runtime/edge/identity-overlap-stuck.png)、[实际命令](session-02/identity-overlap-runtime/edge.log)。复现脚本为[模型](session-02/identity_overlap_probe.mjs)、[隔离环境](session-02/identity_overlap_runtime.py)、[浏览器](session-02/identity_overlap_edge.mjs)。脚本退出0表示成功复现缺陷，**不是产品通过**。
- 必要修复范围：让同目标的过时核实退出后进入明确可重试状态，或在最新核实完成时安全补载当前目标；继续校验账号/目标/代次，禁止自动重放POST。补真实createAuth与组件watch交互的回归，覆盖focus/pageshow交错；当前测试只覆盖单次核实、换目标或换人，未覆盖这次同人同目标双核实次序。无需新增业务或改变契约。

### R22-02 [P2 / medium / patch] Edge脚本未等待身份提醒异步确认完成就重新导航登录

- 位置：`scripts/verify_usage_registration_edge.mjs:165—166`，调用`usage_registration_edge_helpers.mjs:52—65`。
- 触发：密码重置后点击“使用当前密码登录”，紧接着调用`member.login()`。`clickText()`只等待键盘事件派发；产品的`closeNotice()`仍在等待`auth.acknowledge()`清理旧Cookie。`login()`立即导航，再仅检查表单存在/fieldset未禁用，未检查身份提醒弹窗已关闭。
- 实际结果：本次原样命令两次均在demo后段失败，错误`Tab应到密码`；失败截图仍有身份提醒模态框，键盘焦点落在提醒按钮，尚未完成新密码登录，也未到development或重启。不能把它解释为密码错误或把未执行的后续步骤计通过。
- 证据：[第一次失败](session-02/runtime/demo/edge.log)、[第一次截图](session-02/runtime/demo/edge/failure.png)、[第二次失败](session-02/runtime-02/demo/edge.log)。两次前面的5组流程及49项无资格页面/API检查已实际执行，但整个命令失败。
- 原因验证：仅在评审目录复制脚本，并在上述点击之后等待`dialog[open]`消失且fieldset不再disabled；另外只将helper导入改为指向原文件的绝对URI。产品、原工具、数据契约均未改。该副本完成demo/development全部原断言及各自重启：[诊断脚本生成器](session-02/runtime_diagnostic.py)、[精确副本](session-02/edge_wait_diagnostic.mjs)、[实际两模式结果](session-02/runtime-diagnostic/results.json)。这支持定位为验证驱动的异步同步缺口，不据此另造产品权限缺陷。
- 必要修复范围：原脚本等待身份提醒确认的可观察完成条件后再导航/键盘输入，并重新执行原入口两模式及重启。保留当前失败，不通过盲重试或改成直接写Cookie绕过；不能用诊断副本通过冒充原工具通过。关联AC-13/14/15、PC-15/16和R2的环境/复验可重复性。

## 真实范围与指纹

- 基线及当前HEAD均为`cd620e756c4252d56ad210e646dbf7bedfcd3fec`，main，标题`docs: close sprint 1 and approve sprint 2 plan`。没有把HEAD当当前工作区指纹。
- 从开发delivery逐文件核对：195个源码/测试/工具/依赖路径、36个变更路径（31源码/测试/工具＋5文档/跟踪）、3个构建文件全部大小及SHA-256一致；31项中16项未跟踪新增文件均包含完整内容。
- 完整读取2016行`source.patch`及205行`documents.patch`；独立从真实基线、当前磁盘和未跟踪清单重建，两补丁逐字节相等，无遗漏/额外源码路径。源码补丁SHA-256为`9d9e8760b4b0a547a84fd3114c934516907080d9c7f347b4386f6a23c9f96f26`。
- 根AGENTS、规则主文、旧0001—0007迁移、uv及npm锁均与基线原始字节相同；构建后再次核对仍一致。282个原验收证据文件也按其evidence-manifest逐一核对通过。
- 主仓库索引前后SHA-256均为`e0a8ae193dc896b34a83216c477a6e160d0cd951ad1569627269d4ae1e09e15d`，暂存差异为空。未暂存、提交、推送或更改分支。
- [首次核对](session-02/scope-audit-initial.json)、[最终核对](session-02/scope-audit.json)、[原证据及NFR核对](session-02/evidence-audit.json)。评审开始时round-01已有部分日志/探针且没有报告；原件未覆盖。本次新增执行全部位于`session-02/`，该名称用于避免覆盖，**不是修复后第二轮评审**。既有日志不算本次执行。

## 契约与适用AC核对

已完整读取根AGENTS及project-context，按来源读取正式epics的2.2全部15项AC/实现约束、PRD及重申修订、architecture/technical-contract/verification-plan/local-runbook、DESIGN/EXPERIENCE、第二轮v1.1计划、首轮回顾、D-084/085/101/194—198、当前实施规格、史诗上下文、开发报告/开工安排/本人指南/评审请求。规则主文旧冻结描述按历史时点处理；当前1.7/2.1已done、2.2仍review、2.3仍backlog。

源码除完整差异外，追踪了数据库事务/连接、auth当前授权、错误响应、配置及公共隔离、API客户端、App生命周期、路由、LoginView、共用输入组件、真实业务测试助手和运行副本生成器。没有把开发报告当独立结论。

| AC | 独立核对与实际结论 |
| --- | --- |
| 01 目标及本人区 | 正常目标/不存在/停用/读取失败路径已有测试和Edge证据；同目标核实重叠未恢复，见R22-01，不能整体判通过。 |
| 02 两种预计 | 真实创建at/unknown；本人外键、初始version=1、创建/更新时间相等、结束字段空；刷新/重启原ID，适用断言通过。 |
| 03 时间规则 | 带时区完整日期、锁内now、等于/过去/非法日期和时区分钟拒绝、等待后不再未来拒绝；+08:00输入/Z输出/UTC毫秒一致；unknown不沿用隐藏值，适用断言通过。 |
| 04 唯一与共享 | 部分唯一精确覆盖(account_id,server_id)且ended_at为空；重复原行完整保持，多成员同台/本人多台成功；合法终态fixture释放名额但不改原行，不充当未来结束验收。 |
| 05 当前资格与防伪 | 新请求同快照/锁内require_scope，session确定本人、path确定目标；伪造归属/role、旧版本、缺错CSRF拒绝且不写；有真实登记/profile/邮箱正向对照，8类48项API无泄露。 |
| 06 NFR-2 | 开发最终30轮和本次独立30轮均逐轮核对，不相加为更大承诺；A/B/C各10，全部符合反馈/数量/内容/归属；详见下节。 |
| 07 回滚/BUSY | 插入后故障共同回滚、真实锁超时503、部分唯一兜底映射已有；外键等其他错误不假报重复。最外层显式SQL提交/回滚、finally关闭连接，通过。 |
| 08 等待变化 | 真实锁等待后资格/版本/停用/时间重核；真实撤销/找回API在等待请求取得事务前提交后，创建拒绝无行；先创建后真实撤销原行保留。未来完整停用竞争未执行。 |
| 09 到时与只读 | 服务端时刻加单调计时，恰到/超过派生提示，unknown不标到时；读回/到时不改version/updated_at或结束字段，适用断言通过。 |
| 10 提交与未知 | 防重复、重复不覆盖；明确保存回显，网络/无效响应先GET原目标、不重放POST，核对失败继续unknown且不能保存；换目标/身份晚响应不回填。正常分支通过；读取恢复仍受R22-01限制。 |
| 11 撤销/重申 | 本次实际重跑真实创建→撤销→原账号登录→重申/拒绝→找回不恢复→补正重审；仅恢复member，原登记整行保持，再创建409，通过。 |
| 12 身份维护 | member/head实际登记→真实核对关联→Mock验证换邮箱→找回→旧Cookie拒绝→双入口原ID→重启；当前资料及登记整行保持，通过。没有新增真实发信。 |
| 13 加载/旧页 | 已覆盖失权清理、后退、晚响应、核实失败不误报撤销、no-store及敏感存储；R22-01为新增交错缺陷，R22-02使原工具后段未完成，不能整体判通过。 |
| 14 视觉/键盘 | 实际Edge158.0.4370.45；1280×720/100%、1440、900/640、长名转义、字段焦点/错误关联及原生日期段键盘在诊断两模式完成；原样工具重新登录失败另记R22-02，A人工操作仍空。 |
| 15 迁移/持久化 | 空库/v1/v6/v7升级、备份保留/幂等/外键与CHECK/部分唯一通过；诊断驱动下两模式及重启第三连接保持。原样运行工具仍需修正后补验，Git六项按下节披露。 |

### 并发真实性

`test_usage_registrations_concurrency.py`复用同一app的临时文件库，每轮新增服务器恢复A/B/C前置；两个独立Cookie/CSRF客户端由两个线程发起请求，各自`get_db()`建立独立真实sqlite3连接，在取得连接后、进入实际业务事务前Barrier(2)。生产服务没有Python全局锁。两请求结束后才开第三连接读最终数据/查外键，保留前两连接对象引用避免ID复用误判。

独立检查原记录及本次日志：每轮两请求开始/结束区间重叠，两连接和线程不同，两个BEGIN IMMEDIATE调用都早于首个请求结束，第三连接不同。SQLite写锁仍按数据库正常规则排队，**没有宣称两条写事务同时持锁**；trace中的BEGIN时间是SQL调用时刻，不是假造的锁获得时间。A一次201/一次409且胜者内容不改，B两409且原整行保持，C两201且两成员各自正确；没有BUSY或未知计通过。外层30轮顺序执行是恢复/收集方式，轮内真实请求竞争没有被顺序执行替代。

原最终记录[nfr2-final.json](../../../acceptance/2.2/nfr2-final.json)与本次[nfr2-independent.json](session-02/nfr2-independent.json)均已核查；原始时序/请求/落库保留在[本次完整日志](session-02/backend-regression.log)，结构复核在[evidence-audit.json](session-02/evidence-audit.json)。B原行全字段对比及胜者序列化由本次实际运行的断言核对。30/30结论只适用于该规模和创建业务。

### Git检出模块六项：原项未执行，补验不冒名

原`backend/tests/test_git_checkout.py`共6项（现库真实检出3种autocrlf参数＋无保护负对照＋输入CRLF/内容变化拒绝＋未来CRLF迁移升级），本次及开发均未执行，不在599项内。其helper第51/55行确实会对临时仓库`git add/checkout-index`，虽不涉及主仓库索引，仍不在本次“不暂存”边界内；没有借此操作索引。

**D22-01 / medium / defer（基线已存在）**：第49/151行固定`0006_probe.sql`与已有0006_servers重号，迁移解析器会按连续编号规则拒绝；文件与基线同字节。这是原六项中未来迁移用例必须适配的既有测试债务，不能宣称原模块若运行必然全通过。本次没有执行该失败、没有修复或把它记为新产品回归。

新增0008使真实Git过滤后的摘要保持值得补验，不能只看.gitattributes文本。已在全新临时对象仓库实际执行`hash-object --path` clean及`cat-file --filters --path` smudge，禁用个人/系统Git配置、**全程没有创建索引**。六场景均完成：autocrlf=true/input/false保护、无保护CRLF摘要不匹配负对照、输入CRLF归一化及真实内容变化拒绝validate/upgrade/启动、动态0009未来CRLF升级及v8备份。覆盖全部0001—0008及未来探针，输出逐文件源/blob/过滤后SHA-256和CRLF计数。

[补验脚本](session-02/git_filter_probe.py)、[六场景结果](session-02/git-filter-supplement.json)。这补上本故事当前SQL过滤/摘要风险的机制证据，**不等同执行原checkout-index六项**。原模块仍需后续单独适配探针编号，并在允许隔离仓库暂存的任务中执行真实索引检出验证；不扩展本次修改范围。当前评审失败的直接原因是R22-01/02，不以六项未执行推断产品SQL有缺陷，也不记六项通过。

## 实际执行、失败与限制

全部命令从项目根运行。所有数据均为新建虚构库，公共conftest在收集期即隔离个人配置/库和网络，SMTP为Mock；本次最终隔离汇总没有个人文件/数据库/网络阻断尝试。Edge副本通过真实API/CLI准备，随机工具口令只在该新副本内部使用，不输出到报告；不是读取个人凭据。运行结束已停止专属服务并清理相应临时应用库，没有控制个人服务。

| 实际命令/执行 | 结果与证据 |
| --- | --- |
| `uv run --frozen python -m pytest --ignore=backend/tests/test_git_checkout.py -q -s` | exit0，599 passed / 217.32秒；[日志](session-02/backend-regression.log)。含57项当前登记影响集、30轮、3项真实联动与迁移；不和开发595/57或30轮相加。 |
| `npm.cmd --prefix frontend test` | exit0，314 passed；[日志](session-02/frontend.log)。R22-01说明现测试覆盖的实际缺口。 |
| `npm.cmd --prefix frontend run build` | exit0；[日志](session-02/build.log)，3构建文件与交付指纹一致。 |
| `node evidence/reviews/2.2/round-01/session-02/identity_overlap_probe.mjs` | exit0成功复现R22-01；[状态](session-02/identity-overlap-model.json)。 |
| `uv run --frozen python evidence/reviews/2.2/round-01/session-02/identity_overlap_runtime.py` | exit0成功在真实Edge复现R22-01、整页刷新恢复、库前后相同；[日志](session-02/identity-overlap-runtime.log)。 |
| `uv run --frozen python scripts/verify_usage_registration_runtime.py --output evidence/reviews/2.2/round-01/session-02/runtime` | exit1，demo重新登录Tab断言失败；[总日志](session-02/runtime.log)，原失败/截图保留。development及重启未执行。 |
| 同原命令，输出改为`session-02/runtime-02` | exit1，同一位置再次失败；[总日志](session-02/runtime-02.log)，未覆盖首轮。 |
| `uv run --frozen python evidence/reviews/2.2/round-01/session-02/runtime_diagnostic.py` | exit0，仅评审驱动补等待后两模式/重启完成；[日志](session-02/runtime-diagnostic.log)、[结果](session-02/runtime-diagnostic/results.json)。生成器自带`independent_review=false`是沿用开发工具元数据，不能拿其字段宣称独立通过；本报告负责说明实际参与关系和诊断限制。 |
| `uv run --frozen python evidence/reviews/2.2/round-01/session-02/evidence_audit.py` | exit0，原/本次各30轮结构与8身份48项API、282原证据摘要核查；[日志](session-02/evidence-audit.log)。 |
| `uv run --frozen python evidence/reviews/2.2/round-01/session-02/git_filter_probe.py` | 六场景完成，原六项未执行；[JSON](session-02/git-filter-supplement.json)。 |
| `scope_audit.py`首次/最终 | 均exit0，前后源码/依赖/构建和索引一致；[最终命令输出](session-02/scope-final.log)。 |

实际环境：Python3.14.5、SQLite3.50.4、Flask3.1.3、Werkzeug3.1.8、Flask-WTF1.3.0、Waitress3.0.2、pytest9.2.0、Node24.16.0/npm11.13.0、uv0.13.9；Edge158.0.4370.45。与冻结锁及交付种子相符。

保留开发原有focused-01、frontend-01—03、regression-01、runtime-01/03/04、manual-stop-01等失败，282原证据摘要未变化；不回改首轮。评审中的一次辅助读取误找不存在的`IdentityNotice.vue`、一次PowerShell的rg通配路径无效，随后从实际`LoginView.vue`读取内联提醒实现，均不计测试结果。工具给出的普通源码LF→CRLF提醒未涉及SQL，旧SQL及0008过滤证据另查，不据提醒推定迁移失败。

## 三条改进、后续义务及交接

R1：本人指南每批最多3项，已写绝对目录/窗口/虚构身份、动作、预期与停止反馈；只能确认材料落实，A尚未操作，效果未评价。R2：源码/构建/环境及限定进程预检已有证据，本次新增R22-02说明验证路径仍有同步缺口；修复时先解释影响，再明确复用的同指纹证据，不能简单让A重复全部批次。R3：本次一次普通主项目独立评审，原请求明确新聊天/参与关系/目录及返回原开发聊天，未重做X/Y流程；完成后带本报告回原开发聊天。三条仍不得提前关闭，留2.4闭环及第二轮回顾由A实际评价。

后续只需在获得开发授权的聊天处理R22-01/02，保留本报告及两次失败：R22-01补交错状态/Edge回归，R22-02修正原驱动并重跑原两模式/重启入口；按实际修改影响决定是否复用当前后端及NFR-2证据，源码指纹变化须重新捕获，不无故重算所有数字。没有用户意图待选择项，本次不请求修复权限、不执行任何修复。

完整他人共享/遗留提示/当前联系表随2.3；真实结束/更新、停用共同关闭/启用及终态保持随2.4—2.8；任免/降级/交接及E1-R4随史诗3。合法停用、终态和角色fixture不能代替这些真实流程；当前联动已实际覆盖E1-R1/R2/R3适用部分，不能报全系统NFR完成。

A人工15项、明确接受、个人库迁移、现实参与/外部价值和教师验收均未执行/未代填。故事及冲刺状态不变，仍review，不标done、不新增完成点数，不开始2.3。实验A观察仍至2026-12-07T19:56:03+08:00，未结算；本次没有对实验故事产品实施返工。两项发现属于新增2.2交付，旧Git模块债务另列，不把测试实体/版本适配或本次诊断冒充实验故事done后真实返工；如后续确有相关原产品缺陷返工，仍按原口径追加。

## 分流及驳回附记

分流为0项decision-needed、2项patch（仅记录，未修）、1项defer（D22-01既有测试债务）。评审视角由同一聊天顺序执行，不把它们称为多个独立agent结论。

- “按服务器独占，其他成员不能共享”：false，部分唯一键包含account_id，独立C类10轮两201且归属正确。
- “开发30轮以顺序执行冒充竞争”：false，同库独立连接/客户端及轮内Barrier、BEGIN调用和请求区间记录均支持实际竞争。
- “未知结果会重放POST或重复覆盖”：false，代码及模型/实际Edge丢响应核对路径只发一次POST，数据库不替换原行；这不否认另列的身份核实加载缺陷。
- 原样Edge两次失败不据此虚构新的密码/权限产品缺陷；根因通过补等待的诊断限定在验证驱动，见R22-02。

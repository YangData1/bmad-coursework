# 故事1.8：实施前核对与验证计划

本文件只记录本聊天实际完成的规则、基线及源码核对，以及拟执行计划。尚未实现产品、运行本故事业务测试、发真实邮件或取得任何人工验收结果。

## 基线与当前进度

- 用户给定基线与实际HEAD均为`823de9ab3ca313d9bbb418d137f168154676326a`，分支`main`；开始核对时工作区及Git索引干净。沿当前分支做未提交工作区改动，不自动建立其他分支。核对指纹见[preflight.json](preflight.json)。
- 最新提交主题为`feat: complete and accept story 1.6 membership revocation`。已读取1.6规格、接受决定和closeout；其中旧基线`76cf4a…`是1.6历史时点，不拿来充当1.8基线。
- 原生1.1—1.6 done、其余14条backlog，史诗1in-progress；T-01/T-02已接受但不计点；累计已验收业务42点。本次1.8为8点，未接受不计点。
- 正式冲刺顺序按D-125：1.6→1.8→1.9→实验门禁，1.7/2.1继续冻结。当前仅委托1.8，不开始其他故事或实验分组。
- 规则主文较早的进度段落属于历史快照，其自身要求以当前跟踪/接受证据为准。没有修改AGENTS或规则主文，也没有将历史“不要开始1.4”等指令当作覆盖本次明确授权。

## 原文入口与依赖

已完整读取[根AGENTS](../../../AGENTS.md)、[规则主文](../../../_bmad-output/project-context.md)。按来源索引核对：

| 来源 | 本次读取及适用内容 |
| --- | --- |
| [正式epics](../../../_bmad-output/planning-artifacts/epics.md) | 正式故事1.8全文、AC-01—12、依赖及未来联动；E1-R1—R4按当前已引入能力接续 |
| [PRD](../../../_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/prd.md) | FR-2/3/13、身份/资格及BR-5/8/15/16/17/19/23/24/25/27/28/31、NFR-1 |
| [重发修订M3](../../../_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/amendment-2026-11-21-verification-resend.md) | 合法生成新代即废旧，失败不恢复，未知如实说明，过早不影响旧码 |
| [架构主文](../../../_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/ARCHITECTURE-SPINE.md) | AD-1—AD-7、稳定身份、分层和事务负责人 |
| [技术契约](../../../_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/technical-contract.md) | §1/2/3/4/5/6；邮箱版本、流程绑定、锁后重验、验证码及SMTP、接口白名单和错误 |
| [测试契约](../../../_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/verification-plan.md)及[运行契约](../../../_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/local-runbook.md) | 临时文件库、独立连接/屏障/第三连接、故障/旧页/SMTP、正常模式和真实依赖分开留证 |
| [DESIGN](../../../_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/DESIGN.md)及[EXPERIENCE](../../../_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/EXPERIENCE.md) | P05同页步骤，F2，P01/P08联动；tokens、44px控件、焦点/Tab、三窗口、旧页和结果不明 |
| [决定日志](../../../decision-log.md) | D-018/020/021/022/035/055/057/077/079/080/083/097及D-125/D-159，未把历史审阅稿当正式正文 |
| [当前冲刺](../../../_bmad-output/implementation-artifacts/sprint-plan.md)、[状态](../../../_bmad-output/implementation-artifacts/sprint-status.yaml)、[准备跟踪](../../../_bmad-output/implementation-artifacts/preparation-tasks.md) | 当前进度和批准的先后顺序，以最新1.6接受接续为准 |
| [课程手册](../../../BMAD作业_单人逐步操作手册.md)、[README](../../../README.md)、[指标口径](../../metrics-protocol.md) | §10/11逐步实现/新聊天评审/本人验收；当前运行命令、隔离工具、指标真实性 |

核心前置1.1（账号、验证码及邮件）、1.2（本人登录）、1.5（独立当前联系查询）及其1.3/1.4/T-01/T-02前置均已接受；1.6真实撤销现已具备。1.7不是核心硬前置，当前只验证既有已核对关联保持；未来真实关联变更仍待接续。找回/登记/任免交接均不是本次核心前置。

技能的现有`epic-1-context.md`有效（标题正确、非空、没有planning文件更新于其之后），已读取，额外按用户要求核对原文。最高已接受前序故事为1.6，其Code Map、任务、设计边界及历史问题/接受说明已接续。本次不会执行技能默认的子agent、Git暂存、自动独立评审或自动done步骤；这些被本次明确指令和项目规则覆盖。

## 12项正式AC及拟取证方式

以下是对正式原文的摘要与验证映射，不修改正式AC；当前实际结果均为“待执行”。

| AC | 正式要求摘要 | 计划证据 |
| --- | --- | --- |
| 01 | 新地址验证成功前，发码/等待/失败/错误/过期/离开均保持旧联系及登录地址；不新建账号 | API/第三连接检查账号未改，P05当前/待验证分区、P08旧值、旧址仍能登录 |
| 02 | 新邮箱/键和email_version、消费、旧相关未完成flow同事务；原ID/登录名/密码/auth_version/资格/角色/head/profile保持，当前会话继续有效 | 原始与完成后允许字段快照及敏感字段仅摘要比较；新旧会话，head和profile读取 |
| 03 | 空/格式/换行拒绝；统一trim/IDNA域小写、本地部分保留；开始与完成均查占用，不覆盖其他账号 | 规范化及冲突参数集、注册↔换绑占用竞争、失败未消费/无半写、返回无占用者资料 |
| 04 | none/active/revoked合法本人可办；未登录/他人/旧版本/CSRF/伪造字段拒绝；本人/用途/目标/代次/原邮箱版本完整绑定 | 真实Cookie/CSRF请求矩阵、注册码跨用途和跨账号/目标/代次拒绝，锁等待后重验，无越权字段 |
| 05 | 六位ASCII保留0、600秒边界失效、连续5错落库失效、成功一次；库/响应/持久存储不含明文秘密 | 可控时钟/随机输入，错误提交后第三连接复核，消费/过期/已用拒绝，脱敏证据扫描 |
| 06 | scope共享60秒限制；过早/无效请求不换能力或废旧；合法新代废旧且不同紧邻旧值，失败不恢复；刷新丢能力 | 同scope独立会话、59.999/60秒边界、重发↔验证两序、重发并发，内存清理与无URL/持久恢复 |
| 07 | 锁外一次有界SMTP；prepared/accepted/failed/unknown区分，accepted非验证；晚回调不复活/改消费，QUIT失败仍accepted | 现有QQ适配器回归，本用途拒绝/超时/回写失败/晚回调；SMTP等待时其他写入可提交，无自动重发 |
| 08 | 同码最多成功一次；同账号两旧版本/不同账号同目标有且只有合法先提交成功 | 同临时文件库、独立请求/客户端/连接、同步屏障/受控重叠、第三连接检查响应/邮箱/version/消费；非顺序循环 |
| 09 | 换址/版本/消费/旧能力作废全部提交或全部回滚，旧版本flow不能继续改变账号 | 在换址后、消费后、旧flow失效期间注入异常并核对全部回滚；去故障后手动重测；不预建reset_grants |
| 10 | 新邮箱和原登录名用原密码进同一ID，旧邮箱不再定位该账号；P08新值、资格及关联保持；真实撤销者换绑不恢复权 | 正式P10撤销→原本人会话P05换绑→有效成员P08新邮箱及停用提示→撤销者共享拒绝；head保持；双入口及旧会话 |
| 11 | P05同页、标签/焦点/Tab/长地址/控件符合UX；普通输入保留、处理中防重复；结果不明先读取当前账号核对，不重放；旧响应不回填 | 前端状态机测试、实际稳定Edge的1280×720/100%、1440px及窄窗；响应丢失/身份核实失败/退出/切回/后退/晚响应；no-store |
| 12 | 真实新邮箱收信完成、P08/登录闭环、重启持久化；异常/并发/回滚及有共享数据的未授权0泄露，版本/基线证据齐全 | 先做MockSMTP的两模式运行、重启和当前NFR-1对照；真实QQ部分单列未验证，明确数据库/收件地址/用途并获A确认后才发送 |

本次NFR-1仅覆盖现已交付的P08及新增本人接口/旧页边界，不声称P06/P07或全系统完成；NFR-2的服务器登记三类30轮不适用本故事，不能拿本次验证码竞争替代它。

## 源码发现及实施方案

1. 数据结构已具备：`0002_registration.sql`已包含accounts.email_version、email_flows的change_email/account_id/email_version/auth_version及挑战代次/发送/消费字段。当前没有必要修改历史迁移或新增迁移/业务表，不为未来找回建reset_grants。
2. 邮箱统一入口是`services/registration_inputs.py:email_address`，使用已锁定email-validator 2.3.0；不另外猜QQ别名、不限制收件域。`services/auth.py:require_scope`/`current_account`和`data/database.py:transaction`供本人事务复用，取锁后重新核对。P08的`data/platform_lookup.py`直接JOIN账号当前邮箱，保持唯一读源。
3. 注册服务已实现HMAC、随机码/能力摘要、重发、错误数提交、锁外SMTP及回写；计划从`services/registration.py`提取可共用的验证码/发送原语到`services/email_verification.py`，注册保留原输入/完成语义和测试注入点，换邮箱单独承担身份/版本/目标校验与原子完成。`infrastructure/mail.py`沿现有QQSMTP/MockSMTP分类，不增加发送平台、队列或依赖。
4. 新增`api/services/data/email_change.py`，接口拟为`POST /api/me/email-change/start`及`.../complete`；本人ID只取会话，严格白名单。流程绑定本人ID、原邮箱版本和新目标；最终再核验目标唯一。GET `/api/me/account`沿既有本人读取用于结果核对；必要时仅增白名单版本字段，不引入额外身份或持久能力。
5. 新增`frontend/src/email-change.js`及`components/EmailChangePanel.vue`，扩展`AccountView.vue`。复用auth/api、FormField/StatusNotice及既有styles，替换“换邮箱尚未开放”占位。新目标与当前邮箱分别展示；切页/退出/身份不明时隐藏内容、丢弃过时响应；码和flow只在内存。换绑结果未知先核对当前邮箱及版本，不能用同一地址后来再次变动的旧结果误报本次成功。发送未知和保存未知分别说明。
6. 新增后端规则/并发测试与前端状态测试，复用隔离工具骨架但不复制旧证据：正式注册/登录/申请API→真实T-02 CLI→正式审核→正式撤销→本人换绑/查询/登录。只有现有普通admin等尚未具备真实业务的角色前置可明确标测试fixture，不冒充已实现任命/降级。
7. 新增本故事runtime/Edge/人工启动及capture脚本；源码交付以本次真实HEAD为基线，完整补丁包含所有新增文件，另列SHA-256和原字节大小、受保护文件及差异重放结果。只收集本故事材料和必要度量，不复制旧故事、不递归ZIP、不打包个人配置/数据库/凭据/依赖/构建/缓存。

## 顺序及停止点

| 阶段 | 要做的事 | 进入下一步的条件 |
| --- | --- | --- |
| 当前 | 原文/基线/源码核对、draft实施规格及逐AC计划 | 按已安装bmad-build的step-02规格确认检查点，A选择继续/停在就绪/先讨论 |
| 后端 | 共用原语、本人接口及数据事务，适用自动请求/真实并发/故障测试 | 断言与落库一致，失败与修复后重测分别保留 |
| 前端 | P05同页步骤、字段/未知/旧页反馈、状态测试 | 前端测试与构建通过，现有注册/登录/申请/审核/查找/撤销回归通过 |
| 运行 | 两种正常模式的实际Edge、三窗口/键盘、正式撤销联动及重启 | 真实操作及第三连接证据，版本记录；不拿截图替代后端断言 |
| 交付 | 逐AC报告、人工每批最多三项指南、新聊天独立评审请求、完整差异及指纹、跟踪同步 | 规格in-review/原生review，独立评审/人工记录及accepted_at留空，42点保持；不开始下一故事 |

拟运行既有命令：`uv run --frozen python -m pytest`、`npm.cmd --prefix frontend test`、`npm.cmd --prefix frontend run build`。本故事新脚本完成后再执行实际runtime命令；当前不称这些测试已运行或通过。

## 仍需保留的义务

- 本故事真实QQ收信：待另行安排。当前未指定真实收件地址、未获本用途发信确认，发信0；不读取个人config、数据库或SMTP秘密，不索取授权码/密码到聊天。
- 人工检查、新聊天独立评审及最终接受：全部未执行。本聊天后续只做开发自检，不把同一助手顺序检查称独立评审，不代填人工反馈或标done。
- 1.7实际关联修正、1.9找回/旧邮箱reset_grant失效、史诗2登记归属/各终态/当前联系方式、史诗3真实任命/降级/交接及新增共享入口矩阵：能力尚未引入，待对应正式故事接续；不预建、不计通过。
- 个人工时/等待/准确聊天ID等没有可靠数据时留空；不按墙钟/点数估算，不造人工取舍、PC事件或评审缺陷。

## 本轮工具记录

技能渲染按要求从项目根执行一次并成功，生成`_bmad/render/bmad-build/project-ad7df2caedf3/dbd125340f1603a1697d/workflow.md`，已顺序读取workflow、step-01、step-02及模板。没有启动子agent。初次rg把Windows文件通配写进路径参数，返回路径格式错误；已改为`-g 'test_registration*.py'`重读成功。另一次枚举不存在的根tests目录返回缺目录，实际测试在backend/tests与frontend/tests，已按真实目录核对。这些是只读检索工具错误，没有产品改动或测试失败，不编造产品缺陷。

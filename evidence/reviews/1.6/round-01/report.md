# 故事1.6首轮独立代码评审

结论：**通过，待修改产品问题0项。** 本轮未发现有证据的阻断问题；不是A本人验收或最终接受。执行规格保持in-review、原生故事保持review，accepted_at空，累计已验收业务34点不增加，1.7/2.1继续冻结。

评审日期：2026-11-24，Asia/Shanghai。本聊天根据A明确委托，使用已安装[bmad-code-review](../../../../.agents/skills/bmad-code-review/SKILL.md)，相对于原开发聊天独立读取源码、契约并复跑验证；顺序执行，子agent数量0。只新增本目录评审证据，产品、规则、原交付和人工记录均未修改，没有Git暂存、提交或推送。

## 范围和指纹

真实HEAD/main为`76cf4af5427a282fb740bb420bf9099ba765e293`，与送审基线一致；索引为空。1.6为未提交工作区，包含未跟踪新增文件，没有误用1.5历史基线。

独立读取[送审manifest](../delivery-01/manifest.json)、files.txt和source.patch，并从实际Git工作区重新枚举差异及全部未跟踪文件。结果见[scope-verification.json](scope-verification.json)：

- 234份输入文件及2份派生文件，共236份原字节大小/SHA-256全部匹配；manifest自身摘要另行记录，不自散列。
- 实际变更集合与交付清单完全一致，无遗漏或多列；23个变更源码文件全部纳入，包括全部新增源码、测试和工具。
- 完整源码补丁87634字节、1281行，新增1084行/删除10行。在独立临时目录从真实基线重放成功，23文件按Git规范化LF后逐一与当前源码一致；原字节摘要另核对。
- 根AGENTS、规则主文、依赖锁、.gitattributes及0001—0004迁移共9份保护文件匹配原指纹。
- 最终再次核对所有236份输入及原manifest，确认本轮没有改写开发证据或产品。最终范围见[final-checks.json](final-checks.json)，本轮新增文件摘要见[manifest.json](manifest.json)。

未复制旧故事证据、数据库、凭据、浏览器配置、依赖或构建缓存，也没有ZIP归档。源码完整差异继续引用原delivery-01；本轮记录其独立核对结果。

## 正式依据和流程调整

开始时完整读取根AGENTS.md、_bmad-output/project-context.md，再读取new-review-request.md。随后读取执行规格、正式epics的1.3—1.6及相关联合回归、PRD/M1、架构主文、technical-contract、verification-plan、local-runbook、DESIGN和EXPERIENCE，核对decision-log相关决定、课程手册§10/11、当前冲刺状态、1.5接受决定和开发失败历史。详细来源和摘要见[review-session.json](review-session.json)。执行规格不替代正式11项AC。

规则主文中的早期进度未覆盖当前状态；按其约定回查当前冲刺/接受证据，确认T-02及1.1—1.5已接受、1.6待评审，不自行刷新规则。

技能activation配置及步骤01—04均已读取。按A本次明确要求和PC/DOD约定作如下调整：

1. 已明确给出目标、规格、真实基线及记录目录，直接执行已授权评审，没有再索要范围确认。
2. 默认并行、无上下文子agent改为本评审聊天顺序执行通用缺陷、边界路径、验证缺口、验收契约四个视角；不冒称四位独立评审者或盲审。
3. 不使用默认问题数量下限，也不把零发现视为评审失败。
4. 不修复、不自动标done、不改故事/冲刺/度量/人工验收；只在本目录保存发现、证据和结论，不开始下一故事。

四个视角均完成；最终decision-needed、patch、defer、rejected及待关闭产品问题均为0。当前检查范围外的未来义务单列，未伪装成产品缺陷或已通过结果。结构化结果见[findings.json](findings.json)。

## 源码结论

后端新增API→服务→数据分层清楚。管理读取在只读事务内授权和取数，响应为所需字段白名单；撤销在BEGIN IMMEDIATE之后重新读取当前登录版本、资格、管理身份及目标角色/head归属。即使操作者是head，也不绕过admin/head目标保护。空正文、CSRF和统一错误边界保持。

资格与revocation_seq在同一条UPDATE、同一外层事务中保存；重复revoked只返回现状。撤销路径不改密码/auth_version、原账号、邮箱、profile、申请、head或其他账号，不依赖登记数量，也未预建服务器/登记表。业务错误、锁忙和注入异常均验证回滚或无写入，网络未知先读取当前结果，不自动重放。

前端P10同页选人，确认内容绑定所选账号，确认前重新核实当前身份及目标；取消不POST，处理中防双提交。身份核实同步清理成员资料和共享结果，晚响应受身份/请求代次约束。撤销后的旧Cookie仍可办理本人事务，共享新请求拒绝；确认提醒只更新会话已见计数，不能恢复资格。新增ack401分支可返回原账号登录，核实网络失败没有被误报为撤销。

## 逐AC独立核对

| 正式AC | 实际核对及结论 | 本轮证据 |
| --- | --- | --- |
| 01 选择/确认/取消 | P09→P10当前目标、原生小窗口、目标/影响/保留说明、无强制原因；Tab进入/循环、Escape取消、焦点返回、取消无变更均通过。 | frontend-01.log；runtime-01及runtime-ui-01两模式edge/results.json、dialog截图 |
| 02 当前收权/稳定身份 | 正式撤销后旧Cookie新共享请求403/零共享，伪造URL/JSON权限不能绕过；账号仅资格/seq改变，密码、auth_version、邮箱/profile/申请/head保持；P04/P05一致。 | backend-all-01.log；backend-revocation-02-utf8.log；independent-business-probe.json；两模式运行结果 |
| 03 旧页/本人/晚响应 | 原P08有内容及真实在途响应→正式撤销→focus/pageshow收权、先清后提醒；迟到响应和后退无回填。原会话可到P04；提醒后另清Cookie，真实ack401可登录原账号；网络核实失败仅重试。 | runtime-01及runtime-ui-01各模式matrix/timeline；frontend-01.log |
| 04 被撤销者可联系 | 另一active仍可查停用目标原邮箱/课题组和未确认提示；查询者本人revoked则拒绝。重申改平台账号时，pending/rejected/补正仍只共享旧profile，获批才替换。 | 两模式revoked-target-contact-visible.png；independent-business-probe.json |
| 05 当前权限/管理目标 | 匿名、成员、待审、旧登录版本、伪造字段、缺失/错误CSRF均拒绝且无写入/数据；head与合法普通admin目标受保护，普通admin可撤销合法member。 | backend-revocation-02-utf8.log；runtime-01直接head拒绝；普通admin前置边界见下文 |
| 06 并发/重复/等锁 | 两独立客户端、连接、同步屏障真实重叠，恰一MEMBERSHIP_REVOKED及一ALREADY_REVOKED；第三连接seq=1/auth_version=1。请求已真实等待写锁后，目标变admin或操作者失权/重置时按最新状态拒绝。 | backend-revocation-02-utf8.log含连接和结果；独立反例第二周期seq=2、重复不增 |
| 07 未收尾/遗留 | 当前撤销不读登记数量、无先结束/可联系前置；无servers/registrations表。当前实体保留通过，真实三类登记的归属/终态保留未执行。 | 后端专项、两模式business_tables和源码；后续义务见下文 |
| 08 原子/失败/未知 | UPDATE后RuntimeError完整回滚；补充在实际更新后、返回快照时注入IntegrityError，409 REVOCATION_CONFLICT且业务快照完全不变。真实锁忙503、解除后成功；浏览器真实保存后丢响应，POST次数1、主动GET核对revoked。 | 专项日志；independent-business-probe.json；两模式未知结果断言 |
| 09 真实重申/重审 | 原API注册验证/本人申请、真实CLI、审核→正式撤销→原账号重登/重申pending→真实拒绝/原因→补正pending→再次审核active/member→恢复查找。补充两模式全表单/键盘路径，无撤销/审批结果fixture。 | runtime-ui-01及ui-reapply-pending/ui-real-rejection/ui-corrected-pending/ui-reapproved-shared截图；独立业务反例 |
| 10 提醒/界面/缓存 | 实际稳定Edge158.0.4370.33，1280/1440/640×720、deviceScaleFactor1；弹窗520px、按钮46px、长资料、焦点/Tab、窄窗无横向溢出；no-store及持久存储为空。ack不授资格；重登不循环旧提醒；第二次撤销仍有新提醒。 | 两模式measurements/cached；截图人工读图；专项与独立反例 |
| 11 当前NFR/证据 | 有真实审核资料和active正向对照；撤销旧Cookie、伪造身份、存在/不存在目标、页面/晚响应、重申pending/rejected/补正pending每项零共享。不是以空库证明隐私。 | 后端矩阵；runtime-ui-01每模式5类×4请求共40项拒绝，页面共享值均0；独立反例 |

故事1.3 AC05、1.4 AC04、1.5 AC04—06均已在本轮由**正式撤销请求**接续，正常闭环没有直接改库。独立补充工具的业务SQL写入为0；其SQL仅作结果读取，故障通过函数注入。两周期反例再次确认原ID、密码/auth_version及head保持，未复制账号。

## 本轮实际执行

| 命令/范围 | 实际结果和原始证据 |
| --- | --- |
| `uv run --frozen python -m pytest -v -s` | 346通过，0失败/跳过；[backend-all-01.log](backend-all-01.log) |
| `npm.cmd --prefix frontend test` | 157通过，0失败/跳过；[frontend-01.log](frontend-01.log) |
| `npm.cmd --prefix frontend run build` | 成功；[build-01.log](build-01.log) |
| `scripts/verify_revocation_runtime.py --output evidence/reviews/1.6/round-01/runtime-01` | demo/development正式撤销、原账号重审、旧页/晚响应/未知结果、三窗口、重启均通过；[结果](runtime-01/results.json) |
| 本目录`independent-business-probe.py` | 独立注册/CLI/审核/正式撤销、异常回滚、关联冲突、草稿/旧profile、真实拒绝补正获批和第二资格周期共11组断言通过；[结果](independent-business-probe.json) |
| 本目录`independent-ui-runtime.py`及`independent-ui-driver.mjs` | 复用隔离生命周期，独立替换重申/拒绝/补正为P04/P10真实表单键盘操作；两模式及重启全部通过；[结果](runtime-ui-01/results.json) |
| `scripts/verify_review_runtime.py --output …/regression-review-01` | 原审核/原因/补正/版本、未知结果/旧响应、受控普通admin降级及重启，两模式通过；[结果](regression-review-01/results.json) |
| `scripts/verify_auth_context_return.py --output …/regression-context-01` | Waitress/Vite两路径、成功/未知登录/未知退出/再次核实失败/再次挂起恢复均通过；各自[result](regression-context-01/waitress/result.json)和[result](regression-context-01/vite/result.json) |
| `uv run --frozen python -m pytest backend/tests/test_membership_revocation.py -v -s` | 17通过；以显式UTF-8补充清晰中文并发/锁后日志，[backend-revocation-02-utf8.log](backend-revocation-02-utf8.log) |

环境实测：Windows、Python3.14.5、SQLite3.50.4、pytest9.2.0、Node24.16.0、npm11.13.0、uv0.13.9；锁摘要见运行结果与本轮指纹。浏览器为实际稳定Edge可执行程序的headless自动操作，CSS窗口用CDP设置，不冒称A手工拖动窗口或完成本人验收。

原运行工具结果中的`independent_review:false`是开发辅助器硬编码标签，本轮保留其原始输出，没有篡改为true；本轮执行归属以review-session.json、新输出目录/时间戳及本报告为准。截图已实际读图核对，静态截图不替代API/事务/键盘检查。

## 失败记录及未执行范围

开发原始失败历史完整保留：[failure-history.json](../../../acceptance/1.6/failure-history.json)。本轮核对其中原失败日志，确认包括测试快照取值、取消焦点/列表恢复、ack401、连接清理WinError32、联系方式定位、旧404前提及隐藏dialog尺寸探针；没有删除、覆盖或倒写首轮结论。

本轮产品测试/运行未发生失败。最初backend-all-01.log及runtime-01.log的中文输出受终端编码影响，原件保留，ASCII测试结果可读；另以显式UTF-8补跑17项专项并保存第二份日志，没有将原日志覆盖或把编码显示当产品缺陷。后续命令均显式设置PYTHONIOENCODING=utf-8。

证据收尾另有一次工具顺序失败：检查report的manifest链接时，本轮manifest尚未写出。原工具输出转录保留在[evidence-finalization-01.log](evidence-finalization-01.log)，随后先生成manifest、再检查全部链接并重新核对摘要，结果见evidence-finalization-02.json。这是证据工具修正，没有改产品或重跑已通过业务来掩盖失败。

- A本人14项操作、最终接受均**未执行**，不代填人工表，也没有运行人工prepare/start/open-login/open-browser或读取既有人工副本凭据。
- 服务器/登记尚未引入：真实未结束、self、server_disabled记录保留、归属/原因/终态、未确认提示和同人同台唯一性由史诗2/E1-R1/R2接续，**未执行**；NFR-2不适用。
- 找回密码后不恢复资格，由1.9接续，**未执行**。当前登录版本失效测试是隔离边界前置，不冒称真实找回。
- 普通admin、目标角色变化及等锁期间操作者变化使用正式契约允许的合法受控测试状态；原审核回归也有明确角色fixture。它们只验证当前授权防线，**不算史诗3真实任命/降级/交接**；E1-R4仍待真实业务回归。
- 本轮NFR-1结论只覆盖已交付P08及相关本人/管理拒绝边界；未来P06/P07和完整全系统矩阵未执行。没有宣称全系统NFR通过、现实跨组采用或老师门禁通过。
- 仅本轮新建虚构临时库/副本和MockSMTP。两次撤销运行各14次、原审核回归10次、独立业务反例3次，共41次MockSMTP；context工具另有测试通道原注册，按其证据单列，不推算总数。真实邮件0，个人配置/数据库及既有个人凭据未读写。

本轮没有修复动作或未关闭产品问题，不需要为凑数新增缺陷。后续由A亲自检查并决定是否接受；本评审不代替该决定。

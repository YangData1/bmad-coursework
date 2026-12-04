---
title: '3.3 向现有有效管理员移交唯一主管理员职责'
type: 'feature'
created: '2026-12-04'
status: 'done'
route: 'dispatch'
review_loop_iteration: 0
story_key: '3-3-向现有有效管理员移交唯一主管理员职责'
baseline_commit: 'f67f00e97d501a09cc03d481ede99f36df998a75'
baseline_branch: 'main'
context:
  - 'AGENTS.md'
  - '_bmad-output/project-context.md'
  - '_bmad-output/planning-artifacts/epics.md'
  - '_bmad-output/implementation-artifacts/sprint-2-plan-v1.1.md'
---

<frozen-after-approval reason="用户批准后锁定意图">

## Intent

实施正式故事3.3全部17项AC：当前唯一主管理员H在P12选择另一现有有效管理员B，核对双方后普通确认交接。成功B唯一在任，H仍为admin；失败H留任，双方原账号、会话、成员能力、资料和登记保持。

## Boundaries & Constraints

沿D-112快照及既有表。短BEGIN IMMEDIATE后核验当前操作者auth_version/active/admin、slot=1确指本人、head.version及目标原ID/非本人/active/admin/revocation_seq/demotion_seq；只UPDATE唯一归属account_id及version+1，同事务一次提交或回滚。无权先401/403；有权但旧快照409，不存在404，输入422，忙碌503。双方management_role仍admin，其他业务数据不变。

P09→P12同页处理；弹窗展示双方原账号/已核对关联、目标资格、前后角色、保留影响和无单方撤回权；取消无写。成功后H更新身份导航并移至P09，原会话仍可P10/P11及本人业务；B核实取得P12。交接不触发降级/撤销/改密提醒，不强制重登。

未知提交先核实本人context；仍head才能读P12，已admin只核对许可事实，不从当前状态倒推超时经过。不重放POST、不补套新快照；旧响应/旧finally不得回填、倒退权限、锁住新操作或夺走后续焦点。接续R31-01/R32-01及旧提醒ack保护。

仅3.3，顺序无子agent，虚构隔离库/MockSMTP，不读个人库/凭据、不真实发信或操作AutoDL。不增迁移、版本体系、审批、邮件、历史/撤回页；不改规则或Git索引、不提交推送。自检后review，独立评审及人工接受留空，接受量19条149点不变。Git六项/D22-01/O26-01/R1—R3继续，实验A至北京时间2026-12-07 19:56:03，不提前结算。

## I/O & Edge-Case Matrix

| 场景 | 输入/状态 | 结果与错误处理 |
| --- | --- | --- |
| 确认/取消 | H当前在任、B现有active/admin、旧页原快照 | 取消无POST；合法确认仅归属/version改变，响应只含本次授权的明确结果 |
| 无效/失权/周期 | 自交接、非admin、旧head版本或目标序号、旧登录 | 401/403/409/404/422分别反馈，零业务写入及无权数据 |
| 竞争/中断 | 两交接、交接与任免/改密、替换前后故障、锁超时 | 锁后重验；最多一次转移、共同回滚或503，不撤回已合法提交结果 |
| 旧页/未知 | 丢响应、目标切换、悬挂GET/POST/ack及晚回包 | 先context再有权读取，旧内容清理/当前操作不阻塞、不重放、不抢焦点 |

</frozen-after-approval>

## Code Map

- `backend/app/{api,services,data}/administration.py`：现有任命/降级已核验五项快照；复用target_snapshot、head_snapshot、require_scope、transaction，增加交接服务和单次UPDATE数据操作。API使用独立head blueprint并在`backend/app/__init__.py`注册。
- `frontend/src/administration.js`、`views/ManagementAdministratorsView.vue`：复用目标快照、operation/epoch/owner/pending及普通dialog。现accept要求head仍为owner，不能直接用它接收交接成功；单独校验交接结果并核实当前身份。
- `frontend/src/App.vue`、`router.js`、`views/ManagementHomeView.vue`：现生命周期会核实身份，但只自动处理匿名/三类提醒；补已失head旧P12去P09及准确成功/未知反馈。更新角色摘要和交接入口说明，不损害许可普通管理。
- `frontend/src/auth.js`、`api.js`、`action-focus.js`：沿已接受身份代次/所见签名ack、operation归属及用户活动保护；必要变更须验证全部受影响路径，不能新增权限版本或取消旧安全断言。
- `backend/tests/test_administration*.py`、`test_server_correction_concurrency.py::overlap`：复用真实任命/降级helper及独立连接真实取锁等待、trace与第三连接核对；`test_administration_demotion_continuity.py`的交接未交付404断言须随新入口更新为当前权限拒绝。
- `scripts/verify_administration_demotion_runtime.py`、`administration_demotion_manual.py`及现有Edge/CDP工具：借用隔离克隆、真实CLI/API、版本预检及限定PID启停机制；新3.3入口/输出，不复制旧故事结果、不操作旧人工库。

## Tasks & Acceptance

**Execution:**

- [x] `backend/app/{api,services,data}/administration.py`、`backend/app/__init__.py`：新增`POST /api/management/head/transfer`；JSON仅目标account_id及现有五项expected快照，拒绝多余字段/query；授权、业务、参数化UPDATE分层，结果在提交后返回。
- [x] `frontend/src/administration.js`、`views/ManagementAdministratorsView.vue`：增加有效admin交接入口、双方确认/取消、校验提交结果及未知核对；保留任命/降级及悬挂/晚响应/焦点隔离。
- [x] `frontend/src/App.vue`、`router.js`、`views/ManagementHomeView.vue`及必要身份共用入口：当前角色摘要、原H安全去P09、B原会话取得P12；成功/未知提示不携带后续无权读取的数据。
- [x] 新`backend/tests/test_head_transfer.py`、`test_head_transfer_concurrency.py`、`test_head_transfer_continuity.py`：逐AC权限/NFR、快照、真实取锁竞争/两序/回滚、归属与资格周期、三类登记/身份维护/F7/重启；同步受影响原测试。
- [x] 新`frontend/tests/head-transfer.test.js`、`head-transfer-pending.test.js`及适用原测试：确认/取消、真实auth模型、目标切换、核实恢复、丢响应/悬挂/晚成功失败、权限不倒退、旧ack及焦点。
- [x] 新`scripts/verify_head_transfer_runtime.py`、`verify_head_transfer_edge.mjs`、`head_transfer_manual.py`：独立虚构环境及真实前序API，两模式Edge/各自重启、长文本/键盘/窄窗、旧P12/共享/提醒在途和真实管理/本人业务；新人工副本预检后限定停服。
- [x] 新`scripts/run_head_transfer_check.py`、`capture_head_transfer_delivery.py`：日志/命令/源码指纹、失败修复重测历史，真实基线完整差异含新增全文；17份既有排除项/规则/锁/迁移/索引保护，不递归ZIP或重复大封存。
- [x] `evidence/acceptance/3.3/`、本规格、`README.md`、`sprint-status.yaml`、`epic-3-context.md`、`evidence/sprints/sprint-2/progress.md`：逐AC证据、执行/仅收集/复用分列、后续全系统清单、三项一批人工指南及新独立评审请求；仅自检就绪后in-review/review。

下表为执行索引，全部细节仍以`epics.md:3909`正式3.3原文为准，不缩减AC。

| AC | Given / When / Then |
| --- | --- |
| 01 | Given H在任及真实任命B；When同页选B/打开/取消/确认；Then双方可识别、影响明确，取消无写、不串目标。 |
| 02 | Given当前前置匹配；When交接提交；Then slot=1恰一行指B/version+1，全量账号/资料/服务器/登记及双方序号凭据不变，GET不写。 |
| 03 | Given本人/非active/admin/缺失/旧前置；When直请求或旧页提交；Then准确拒绝、H留任、零写，新动作需刷新明确确认。 |
| 04 | Given敏感数据及head正对照/各无权身份；When直读写、伪造或缺错CSRF；Then当前授权/白名单有效、拒绝零泄露，原H合法admin读取保留。 |
| 05 | Given真实交接及双方原会话；When核实并实际任免/普通管理；ThenB取得head/P12、H无head权但P10/P11/成员可用，去P09、不强制重登或假降级提醒。 |
| 06 | Given B当前head；When直接降级/撤销/删除归属、bootstrap或重启；Then唯一合法指向受保护，启动不覆盖回H，缺失/无效归属拒正常服务。 |
| 07 | Given独立客户端连接同库同head版本；When向同/异目标同时交接；Then仅一次提交、后者403、版本只+1，第三连接核对角色/登记，无BUSY假通过。 |
| 08 | Given真实H→B→H及旧任免/交接；When任免与交接两序重叠及回任后重放；Then先合法结果保留、失权403、回任旧版本409，不能单方撤回。 |
| 09 | Given真实降级B与向B交接；When两序取锁提交；Then降级先使交接409且H留任，交接先使旧降级403且B受保护，提醒仅实际降级分支。 |
| 10 | Given B降级→撤销→重申/重审→再任命，另只维护资料/邮箱/密码；When旧/新快照交接；Then周期旧请求409、新明确确认可成，仅身份维护不剥夺资格角色/改稳定ID。 |
| 11 | Given H真实改密及双方普通管理/本人写入；When各与交接两序等待；Then旧登录401且未交接或先合法交接保持；普通管理/本人前置有效仍可保存，不依赖head版本。 |
| 12 | Given双方真实未结束/self/server_disabled及他人数据；When交接后读取/本人创建更新结束/越权；Then原三类全字段保持、本人合法变化/唯一规则有效，他人拒绝、终态不重开。 |
| 13 | Given H离组；When先直接降级/撤销、再交接→降级→另行撤销及重审；Then越步拒绝、B保持head，H逐步失对应权限且资料登记保留，重审仅member。 |
| 14 | Given替换前/替换后提交前故障及真实持锁超时；When交接失败；Then原归属/version与所有业务完整回滚，503区别未知，不自动重试或bootstrap掩盖。 |
| 15 | Given丢响应/切目标/旧P12角色共享晚响应；When先context再当前有权核对；Then不倒推经过/不重放、不越权读候选、不回填倒退或阻塞新操作，失败可重试。 |
| 16 | Given记录版本稳定Edge、1280×720/100%、1440和窄窗及长资料；When键盘/Tab/Escape确认取消及角色更新；Then焦点/背景隔离/完整文字/可达性符合UX，旧收尾不夺焦点，no-store及无敏感持久存储。 |
| 17 | Given真实前序业务；When两模式完整F7及重启、全部竞争异常联动；Then最新唯一head持久、双方保留边界和第三连接结果对应，E1-R4交接补齐；全系统仍另验。 |

## Implementation Notes

2026-12-04用户明确批准并继续、保留完整规格；批准前重读与规划指纹一致，冻结意图保持。顺序直接实施，用户禁止子agent/Git暂存优先于技能默认派发及暂存步骤。

## Spec Change Log

## Review Triage Log

## Design Notes

无待用户裁决的需求空白；使用完整dispatch规格覆盖单一交接目标的跨层影响。现有结构足够，无迁移、删除、部署或外部副作用。具体接口稳定code及安全结果提示在实现中一致细化；不增加用户步骤。

成功响应与后续当前身份核实须分开：只有本次明确提交结果能展示双方变更；当前context只证明当前权限。原H已无head时不得通过重读候选补全未知结果。公共路由/身份调整须覆盖原ack、降级/撤销/改密及普通管理旧页。

## Verification

- 根目录`.venv/Scripts/python.exe -m pytest -v -s --ignore=backend/tests/test_git_checkout.py`：先专项再按影响完成必要后端回归；保留Git六项/D22-01未执行，不把收集数或分批重复相加称一次全量。NFR-2三类30轮按登记/共用授权影响选择复用或重测，交接竞争不能替代。
- 空npm配置/独立缓存执行`npm.cmd --prefix frontend test`及`npm.cmd --prefix frontend run build`；先新增模型及适用旧集，公共身份/路由改动覆盖原降级/ack、撤销/改密/登录退出及管理/共享旧页；每次记录实际版本与指纹。
- 独立请求/连接、屏障/取锁trace、第三连接核对并发交接、任免/降级/改密及普通管理七类/本人三类两序；资格和归属周期全部走真实API，故障注入只制造异常不伪造业务联动。
- 两模式真实Edge及各自重启，实际DOM/键盘/焦点、后退切回、悬挂/晚成功失败、结果不明、新身份/新操作不受旧请求阻塞；R31-01和R32-01适用边界接续，失败/修复/重测各留新标签。
- R1每批最多三项且写目录/窗口/账号角色/动作/预期/差异反馈；R2新人工副本核对源码构建/角色/三类登记/启停、补查说明影响及复用；R3新空白独立评审聊天给绝对目录/参与关系/完整提示和返回本聊天位置。人工/独立结论不预填。
- 汇总FR-1—15、NFR-1/2、E1-R1—R4、F1—F7、运行/恢复/复现和外部价值义务，逐项链接已执行、可复用、待补验、未决证据，形成后续全系统验证清单；本故事通过不自动关闭全系统/史诗/冲刺。

## 规划核对记录

完整读取根AGENTS.md/规则主文、正式epics故事3.3/D-112/113及E1-R4、PRD、架构/技术/验证/运行、DESIGN/EXPERIENCE，第二轮计划/R1—R3、3.2规格/接受及R32-01独立复验；原始契约优先于旧缓存。用户禁止子agent、Git写入及个人环境操作优先于技能默认步骤。

HEAD与本地origin/main均为f67f00e97d501a09cc03d481ede99f36df998a75/main，标题feat: demote administrators while retaining member access；未联网核验远端服务。开始时跟踪/暂存无差异，17份未跟踪文件均在用户指定四组排除内。索引、298份现有源码、181份保护文件及排除项原字节摘要见`evidence/acceptance/3.3/before-state.json`。本阶段只新增规格/核对记录，产品未改、产品测试未执行、原生3.3仍backlog；等待规格检查点。


## 开发自检交接（2026-12-04）

已按完整规格顺序实现；新增head-transfer-result.js只保存本次原操作者的内存文字，并把当前确认焦点交给许可P09，后续用户活动/生命周期/换账号取消焦点意图。无新角色/登录版本或持久记录。

最终后端相关390通过（新增100＋既有290），NFR-2三类30轮在同次执行内；1099仅收集，其他709本轮未重跑，Git六项未执行。前端619/最终构建、最终两模式各19组及各自重启、真实后退/共享晚响应各4组、原角色焦点34总组/旧ack各9组/降级各16组及重启/改密两模式及重启通过。计数/执行谱系见[验证汇总](../../evidence/acceptance/3.3/verification-summary.json)。

保留首轮91通过/7工具断言失败、两轮Edge工具失败及已复现的导航最新提醒遗漏；修前旧bundle与修后最终两模式均留证。没有把顺序自检写成独立评审。新人工副本最终版本预检匹配、未任命/交接、双方三类登记保持，已限定停服；本人0/18/接受空。

按用户明确要求止于review/in-review，不执行技能默认评审子agent、自动done或Git暂存。新空白聊天独立评审及三项一批指南已交接；19条149点、R1—R3、Git六项/D22-01/O26-01和实验A原截止保持，后续全系统清单不触发全系统收尾。


## 正式接受收口（2026-12-04，D-220）

A在18项本人检查及逐AC最终验收汇总展示后明确“接受故事3.3”（D-220）。新聊天独立首评通过、有保留项，新增待修产品问题0；18/18本人操作符合各批预期，17项正式AC的人工/独立技术证据已对应。原生/规格done，本故事13点，累计20条162点；第二轮10条94点已全部接受，但史诗/冲刺/回顾/项目状态未关闭，全系统最终验收仍待后续任务。Git六项未执行、D22-01 medium/defer/open、O26-01 open/root-cause-unknown、R1—R3 in-progress及全系统/运行交付义务继续。实验A仍观察至北京时间2026-12-07 19:56:03，不提前结算。当前虚构库唯一head为ID2/version4，原H ID1重审后active/member、auth_version1；H登记7已self结束，B登记8/version1未结束，原self/server_disabled终态保持。副本已停服、数据库保留；源码/构建/规则/迁移/锁/Git索引保持。无个人库/个人凭据/真实邮件/AutoDL或Git暂存提交推送，不自动执行全系统收尾。

[接受决定](../../evidence/acceptance/3.3/acceptance-decision.json)、[正式收口](../../evidence/acceptance/3.3/closeout.md)、[逐AC最终汇总原件](../../evidence/acceptance/3.3/manual-session-01/final-acceptance-summary.md)。冻结规格意图保持，原开发/评审/人工待接受描述为其当时时点，不回改历史。独立评审实际1099与开发390/仅收集1099口径分别保留。本次未执行产品测试、不以故事全部接受推定全系统通过。

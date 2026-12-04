# 故事3.3开发自检交付：review，待独立评审与本人验收

仅实施正式故事3.3“向现有有效管理员移交唯一主管理员职责”，13点。用户已明确批准完整实施规格并继续；本助手顺序实施，无子agent。**本报告是开发自检，不是独立评审或本人接受。** 原生状态review、规格in-review；人工0/18、接受空，累计仍19条149点。史诗/冲刺/回顾/项目未自动关闭。

## 基线、范围与实现

- HEAD/分支：`f67f00e97d501a09cc03d481ede99f36df998a75` / `main`；提交标题`feat: demote administrators while retaining member access`。本地origin/main同值，未联网核验远端服务。开始时跟踪/暂存无差异，17份未跟踪项均在用户指定四组日志/缓存排除内。见[before-state.json](before-state.json)。
- 所有3.3变更仍在未提交工作区；完整源码差异含全部新增文件全文、文档差异、当前源码/构建原字节SHA-256及排除项见[交付manifest](delivery/manifest.json)。不复制旧故事材料，不生成ZIP或递归封存，不暂存/提交/推送。
- 新增`POST /api/management/head/transfer`，仅原目标account_id及既有五项expected快照。短BEGIN IMMEDIATE后核当前登录版本/active/admin/head、固定slot=1归属/version与目标非本人/active/admin/revocation_seq/demotion_seq；唯一UPDATE归属及version+1，在提交后返回结果。失败共同回滚，当前无权401/403、有权旧前置409、缺失404、字段422、忙碌503。
- 双方accounts.management_role仍admin，head从归属推导；不改双方资格、auth_version、撤销/降级序号、资料/凭据/申请、服务器或登记。无新迁移、版本体系、角色表或邮件；规则、规划契约和锁文件原字节保持。
- P12复用同页目标选择及普通确认，展示双方原账号/已核对关联、有效目标、前后角色/保留影响及无单方撤回权。成功原H核实后到P09仍admin，新B原会话核实取得P12；交接不强制重登、不冒充降级提醒。
- 未知结果先context，再按当前权限核对。已非head不读P12候选，不从当前事实倒推超时经过，不自动重放POST或套新快照。旧operation/epoch/owner、在途归属及后续用户活动保护保留；许可P09结果仅内存文字，当前确认可移交焦点，后续活动/生命周期变化取消自动聚焦。

## 实际验证与边界

| 本次执行 | 实际结果/证据 |
| --- | --- |
| 后端最终相关回归 | **390通过**，含3.3新增100项及既有相关290项；[日志](backend-regression-01.log)、[完整命令和运行前源码指纹](backend-regression-01-command.json)。覆盖原任免、auth、bootstrap、撤销/改密、边界/隔离、身份清单整合及登记并发 |
| NFR-2 | 同一次390内实际三类各10轮，共30轮，不另加为30个pytest用例；[逐轮摘要](nfr2-summary.json)与原日志含独立请求/连接/取锁trace、第三连接、反馈及内容核对 |
| 全后端仅收集 | **1099项仅收集**，[日志](backend-collect-only-01.log)。其中709项本轮未重跑，不能称1099全量通过；Git原六项另行排除、仍未执行 |
| 前端最终全套/构建 | **619通过，0失败/跳过**，[日志](frontend-final-03.log)；[最终构建](build-final-03.log)。原583加新增36；早先72/609不重复累加 |
| 3.3最终两模式Edge | [runtime-final-05](runtime-final-05/results.json)：demo构建同源和development代理各19组，均含各自同库重启；真实任命/交接/角色往返、双方原Cookie、普通管理及本人更新/结束/新建、未知/悬挂/晚响应/旧ack/焦点、最新导航失权提醒 |
| 实际后退/前进及共享晚响应 | [back-shared-final-02](back-shared-final-02/results.json)：两模式各4组。真实history.back/forward旧P12、交接→降级→撤销后的旧共享晚回包、焦点/no-store及localStorage/sessionStorage空；原三类登记及服务器/资料保持 |
| 原角色页焦点 | [role-focus-regression-01](role-focus-regression-01/results.json)：最终版两模式共34组，无焦点夺取 |
| 原R32-01旧ack矩阵 | [notice-ack-regression-01](notice-ack-regression-01/results.json)：最终版两模式各9组，新旧完成两序、悬挂旧请求不阻塞新确认/关闭、免密码继续及焦点 |
| 原降级流程及重启 | [demotion-regression-final-02](demotion-regression-final-02/results.json)：最终版两模式各16组及各自重启；保留成员能力/原Cookie/三类记录及原head不变的前序断言 |
| 原改密流程及重启 | [password-regression-01](password-regression-01/results.json)：最终版两模式、两个独立旧登录、真实撤销/换邮箱、未知结果及各自重启通过；真实邮件0 |
| 新人工副本 | [manual-preflight-01](manual-preflight-01/results.json)：最终源码/构建匹配、未任命/未交接、双方三类登记及初始唯一head；机器预检不改业务数据，已限定停服，数据库保留。本人结果仍空 |

后退探针在差异自检中补齐独立调用的隔离目录检查；无效目录在读取虚构口令文件前拒绝，语法/隔离负例及最终两模式重测通过，见[工具边界检查](tooling-isolation-check.json)。产品、人工工具和构建没有因此改变。

精确计数、执行ID与源码一致性见[verification-summary.json](verification-summary.json)。前序3.2首评999全量等历史只作为可复用证据，不改写为本轮执行；本轮390已包含100项新增最终用例，早先98专项不重复相加。相关回归按当前head授权/角色/路由/焦点的实际影响选择，未机械重复全部无关邮件/输入/服务器故事套件。

实际环境为Python3.14.5、SQLite3.50.4、Node24.16.0、npm11.13.0、稳定Edge158.0.4370.45，锁与依赖详见[versions.json](versions.json)。Edge使用Windows稳定版headless原生CDP驱动真实Vue/DOM/键盘；1280×720 CSS/100%、1440/900/640宽度、Tab/Escape/焦点和实际前后退均留证，不能当作A人工操作。并发使用同一临时文件库、独立请求/连接、屏障/真实取锁重叠及第三连接；无全局Python业务互斥锁，无SQL伪造任命/降级/资格/归属周期。

## 逐项AC证据

完整权威仍为`epics.md`正式3.3的17项AC。下表为开发自检覆盖，不代替人工接受；通用后端函数位于`backend/tests/test_head_transfer*.py`，浏览器检查名称及状态见对应results.json。

| AC | 本次实际证据与核对结果 | 人工接续 |
| --- | --- | --- |
| 01 同页核对/确认/取消 | 最终Edge长L确认四种窗口，双方账号/关联/有效目标/前后角色/不可单方撤回完整，Tab/Escape取消零POST；前端确认/取消/防重复及六字段快照测试 | M03—M06 |
| 02 原子替换 | `test_transfer_only_head_and_version_old_sessions_and_request_boundary`、最终Edge before/after-transfer：全量快照仅slot1指向/version+1，双方账号/序号/凭据/资料/申请/服务器/登记不变；GET无写 | M06，技术第三连接复用 |
| 03 无效/旧前置 | `test_invalid_target_or_snapshot_never_mutates`十分支，自身/member/none/revoked/不存在及旧版本/两序号/状态拒绝，零写；目标周期和刷新新确认另实测 | M05/M12，技术矩阵复用 |
| 04 head独占/CSRF/零泄露 | `test_nfr1_current_roles_positive_and_zero_unauthorized_data`十二身份及真实共享对照；strict字段/query/缺错CSRF；原H合法admin共享/管理保留；新Edge撤销后新请求403无内容 | M07/M12 |
| 05 原会话/界面 | 最终Edge原H P09/admin、B原Cookie取得P12并真实任免，双方普通管理/本人更新结束新建；后端三类记录与管理链条及原请求拒绝 | M06—M11 |
| 06 归属/初始化保护 | `test_latest_head_guard_bootstrap_restart_and_invalid_fault_copy`，新head不能直接降级/撤销/删除/置空，已有head bootstrap拒绝、正常启动保留最新B、明确损坏副本拒绝启动；最终两模式重启 | M12/M17 |
| 07 并发最多一次 | `test_concurrent_transfers_one_commit`同/异目标×两种先后，两个请求独立连接取锁重叠，200/403、version仅+1，第三连接全量快照；BUSY未算通过 | 技术证据，不要求本人制造竞争 |
| 08 跨归属周期旧请求 | `test_real_role_action_and_transfer_both_lock_orders`、`test_returned_head_rejects_all_old_head_requests`：任免先合法保留、交接先则等待旧请求403，真实H→B→H后最初任命/降级/交接409 HEAD_VERSION_CONFLICT；Edge真实往返 | M13，受控时序复用 |
| 09 目标降级两序 | role_action的demote_target真实降级→交接409/H留任、交接→原H旧降级403/B受保护；提醒仅实际降级，第三连接核对 | M09/M12，技术竞争复用 |
| 10 目标周期/身份维护 | 等待资格周期真实降级→撤销→重申重审→再任命；仅降级/再任命不撤销的独立旧快照测试；真实profile/Mock邮箱/改密三分支后合法交接，旧目标自身登录只在改密时失效 | M03/M13/M16；身份维护复用技术及前序接受 |
| 11 等待失效/普通写入 | H真实改密与交接两种锁序：401/H留任或先合法转移保留；普通管理七类/本人三类×双方×两序共40项，均按自身前置办理，不错误依赖head版本 | M07—M11；真实等待技术复用 |
| 12 双方三类登记/本人边界 | `test_both_parties_three_states_real_member_and_management_work`、three_states真实前置及全字段对比；双方创建/更新/结束、同人唯一/多人同台、他人拒绝、原self/server_disabled不重开；最终Edge原Cookie操作 | M02/M10/M11 |
| 13 完整离组 | `test_complete_f7_transfer_then_demote_then_revoke_reapply`正常先收尾/未收尾两分支；越步拒绝、独立交接→降级→撤销→重申/拒绝/补正/获批仅member；最终Edge额外真实失权/重审 | M14—M16 |
| 14 故障/忙碌 | 替换前、替换后提交前两处RuntimeError，500/无data且全量回滚；IntegrityError409共同回滚；独立连接持锁超时503 DATABASE_BUSY；连接退出关闭 | 技术证据，不让本人破坏数据库 |
| 15 未知/旧响应 | 最终Edge交接响应丢失先context、失head无候选GET、不倒推经过/不重放；未送达未知核对；同/换目标悬挂POST晚成功/失败、旧P12 GET、旧ack跨head周期及真实撤销后的共享晚回包，旧内容不回填/焦点不夺取 | M06/M07/M13；精确时序由技术证据 |
| 16 浏览器可操作性 | 最终Edge四宽度长资料/普通dialog/Tab/Escape，当前关闭到许可P09操作，用户后续活动/生命周期取消自动聚焦；原R31/R32矩阵、实际history后退/前进、Vue转义/no-store/空持久存储 | M04—M07，前序视觉同版本适用部分复用 |
| 17 完整交接/重启/跨史诗 | 最终两模式各19组、各自最新head同库重启；后台完整F7/真实任免/资格与归属周期、服务器/三类登记、身份维护、NFR-1及NFR-2实际联动；[全系统后续清单](system-verification-checklist.md) | M01—M18及后续全系统任务 |

## 失败、修复与重测

完整历史见[failure-history.json](failure-history.json)，原件均保留。

1. 首轮后端专项91通过/7失败。三类测试工具问题：默认Flask将注入异常转500而非向pytest抛出；并发事务包装未还原就发普通重放；共享输出实际是member_disabled而非membership_status。按真实响应/契约修正测试前置，回滚/保护断言保留，第二轮98通过；最终新增两个真实周期/ack边界后并入390通过。
2. runtime-01在身份核实失败页选错刷新按钮；runtime-02在旧ack悬挂用整页导航销毁原Promise。分别改准确按钮与站内SPA导航，保留失败、截图和部分进度。它们不是产品交接事务缺陷。
3. 开发自检实际发现导航边界：交接后P09导航核实悬挂时，原人再被真实降级/撤销，旧导航收尾吞掉应进入P01的最新提醒。`navigation-before-fix-01`在**build-01修前bundle**复现停在无管理权P09；[构建谱系](navigation-before-fix-artifact.json)明确当前源码已补修但该demo故意使用旧已构建版本。App导航完成后继续核对最新去向，修后runtime-final-04和最终runtime-final-05两模式同场景通过。未把修前/工具失败改成首次成功，也未自行作独立评审关闭。
4. 依正式关闭焦点要求补充当前确认到许可P09的焦点交接，新增10项用户活动/生命周期/换账号/卸载/旧finally测试；最终619、构建和两模式明确焦点断言通过。没有虚构这项曾有红测或人工故障。

## 交接与剩余责任

- [新空白聊天独立评审请求](independent-review-request.md)：同一项目目录、未参与开发的新聊天，顺序评审，无子agent；完成后返回本开发聊天。当前不冒称已独立通过，review不等于done。
- [人工指南](manual-check-guide.md)按六批、每批最多三项；[本人记录](manual-acceptance.md)0/18/接受空。新虚构副本预检匹配最终版本且已停止，尚未任命/交接；不要复用已操作的技术测试库。
- [全系统清单](system-verification-checklist.md)逐项列FR-1—15、NFR-1/2、E1-R1—R4、F1—F7、运行/恢复/复现和外部价值的本次执行、可复用、待补验及未决。完整F7/E1-R4技术接续不等于单故事已人工接受，更不等于全系统通过。
- Git六项/D22-01 medium/defer/open、O26-01 open/root-cause-unknown保留。R1—R3仍in-progress，不代评效果；实验A观察至北京时间2026-12-07 19:56:03，不提前结算或补缺测工时。
- 本次没有个人数据库/个人凭据读取、真实SMTP、AutoDL、依赖升级、规则修改、Git暂存提交推送、史诗/冲刺/项目关闭或全系统收尾。SQLite故障仅另一路径明确损坏副本；正常角色/资格/归属和三类登记均走真实业务流程。

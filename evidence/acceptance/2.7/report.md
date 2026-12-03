# 故事2.7开发自检交付报告

结论：按已批准规格完成2.7开发及适用自检，送新聊天独立评审。规格in-review、原生review；本报告是开发者自检，不是独立评审或本人验收。人工检查和明确接受均为空，不标done。累计仍15条107点、剩5条55点。

## 基线、授权与实际变更

真实HEAD为`80c13074600b38b2690c4da6ff2bd328489bafb0`，main，标题`feat: correct original server details and preserve registrations`；本地origin/main同值，未联网刷新远端。[基线](baseline.json)记录初始工作区、索引、规则/迁移/依赖原字节指纹；[规格批准](spec-approval.json)记录A明确“批准并继续”及冻结块SHA-256。只实施2.7，无子agent、Git暂存/提交/推送、个人库/个人凭据读取、真实邮件或AutoDL操作。三个既有npm缓存保留并排除，新的工具npm缓存仅在被忽略的.analysis中。

新增管理原服务器停用POST及当前结果GET。最外层BEGIN IMMEDIATE后复核当前会话/管理权、原目标/状态及实际变更版本；清单停用和该台当时全部未结束登记使用同一时刻、同一提交。包含revoked遗留和管理者本人，固定server_disabled/服务器停用/当前管理操作者，递增版本，保留最新预计/说明和稳定归属。self和其他服务器不变；合法重复只现状。

P11增加同页核对、确认/取消、当前结果与未知结果核对。账号/目标/操作代次隔离数据和busy收尾；焦点检查本次操作归属和用户后续交互。仅身份核实网络失败时清管理内容并保留数字原ID/未知标记，恢复后核对，不误报失权或重放。P07合并已知登记终态/版本和较新服务器状态，防旧写/共享快照复活未结束显示；原ID核对区分self/server_disabled。仅服务器停用不强制回登录。

无需迁移、依赖或规则修改；不增加重新启用、通用代关闭、历史页、平台控制或资源释放证明。P07复用ServerDetailView.vue既有的原ID/结束原因显示，终态合并保护集中在usage-registrations.js，无需修改该模板。完整源码含新增全文、文档差异、磁盘原字节和最终构建指纹见[交付清单](delivery/manifest.json)，差异重建、批准冻结块/索引/规则指纹及交接链接核对见[最终机械检查](final-audit.json)。

## 验证结果与范围

实际环境：Windows、Python3.14.5、SQLite3.50.4、pytest9.2.0、Vue3.5.46/Vite8.3.8，Edge158.0.4370.45。依赖继续由原uv.lock及package-lock.json锁定，未安装或升级依赖。

| 检查 | 实际结果及证据 |
| --- | --- |
| 后端完整适用运行 | [backend-full-02.log](backend-full-02.log)：838项中837通过、1项旧“停用接口尚未实现”预期失败；原失败不回改。含NFR-2三类各十轮真实并发、既有身份/服务器/登记回归。 |
| 修正后针对性复验 | [backend-target-03.log](backend-target-03.log)：52通过，包含全部本故事后端、修正旧用例和新增普通admin正向；原中段故障/并发预期修正后通过。后补撤销后当前邮箱核对，两种先后[revoke-contact-04.log](revoke-contact-04.log)2通过、14非本次目标被选择排除。 |
| 去重覆盖与排除 | 最终[collection-final.log](collection-final.log)收集839项；覆盖由上面837个通过项、修正1项、新增admin1项组成，重叠不相加；不冒称最后重新跑839全套。Git原六项所在test_git_checkout.py整模块排除，未执行、不计通过。 |
| 前端/构建 | 首轮479/485，修复后485；后补已知终态三项488，最后核实网络失败保留原ID一项后[frontend-04.log](frontend-04.log)489/489、[build-03.log](build-03.log)构建通过。 |
| 本故事两模式 | [runtime-01/results.json](runtime-01/results.json)首轮通过；仅新增网络核实失败恢复分支后，最终[runtime-02/results.json](runtime-02/results.json)两模式均通过，各自同库重启、独立快照、真实页面/键盘、8个晚响应场景和恢复分支。初轮与重测不累加为更多独立场景。 |
| 共同登记模型的影响回归 | [usage-regressions-01/results.json](usage-regressions-01/results.json)：原创建/共享/本人结束各两模式及各自重启通过；[update-regressions-01/results.json](update-regressions-01/results.json)：原更新/共享/结束两模式及重启通过。全部新虚构环境实际运行，不复制原故事证据。 |
| 既有修正焦点保护 | [correction-focus-regressions-01/results.json](correction-focus-regressions-01/results.json)：两模式实际DOM、键盘及数据/busy保护通过。随后仅2.7身份核实网络失败分支改变，P11原修正焦点及共同登记源码同字节，按影响复用；最终2.7两模式另重跑。 |
| 本人环境准备 | [manual-preflight-01/result.json](manual-preflight-01/result.json)：最终源码/构建匹配，四角色预检、两次启动/停止、同库重启状态完全保持；服务已停止。human_checks=[]，human_acceptance=null。 |

每条命令的同名`*-command.json`保留开始/结束观测、完整HEAD、命令、退出码及源码指纹。后端请求测试经真实迁移、外键/CSRF与公共隔离审计，个人文件/数据库/网络尝试阻止列表为空；运行工具显式虚构路径、干净应用环境及MockSMTP，真实邮件0。首轮自写测试曾打印虚构账号散列，后续日志改用服务器/登记白名单；没有个人凭据，原失败记录保留。

共同登记模型和P11受影响，故复验创建/共享/更新/本人结束及既有焦点保护；服务器修正后端、依赖、迁移和身份模块无产品改动，除适用后端全套及真实联合链外不机械重跑所有旧故事验收。原完整2.6长流程不另复跑：本次真实停用后修正、后端原修正测试与原DOM焦点矩阵覆盖其受影响部分。未改变业务唯一约束，但全套实际执行了原30轮NFR-2；本故事停用竞争不冒充替代该指标。

## 逐项正式AC证据（开发自检）

本表对应正式epics AC-2.7-01—16，无缩减。自动/机器证据符合当前开发预期，独立评审及A本人操作仍待执行。

| AC | 实际观察与证据入口 |
| --- | --- |
| 01 | `server-disabling.test.js`首项及最终runtime两模式：原ID/版本核实、完整长名/影响/AutoDL边界；Escape、按钮取消及四宽度取消均零POST；确认才写。切换原目标清确认，新目标不能套用旧S。 |
| 02 | `test_complete_limited_close_repeated_original_results_and_other_server`逐字段比较全部账号/profile/head/服务器/登记；测试3条、runtime4条未结束含管理者/遗留/更新共同终结，统一UTC毫秒，self及T保持。`test_successful_read_snapshot_never_half_closed`独立读请求仅见提交前或后。详见backend-target-03及runtime两模式before/after-disable.json。 |
| 03 | runtime实际P06/P07显示停用/暂无未结束，甲不被注销、T本人可维护；本人原ID1/2核对区分self/server_disabled；共享已关闭行消失，无空闲保证。后端完整关闭测试再次核对登录资格和他台合法创建。 |
| 04 | 后端旧创建SERVER_DISABLED、旧更新REGISTRATION_ENDED且终态不变；伪造字段拒绝。`server-disabling-known-state.test.js`、usage两项新用例验证已知停用/终态后旧创建/更新/共享响应不复活；最终runtime旧写拒绝，原更新两模式联合回归。 |
| 05 | `test_actual_two_connections_both_commit_orders[0-disable/1-disable]`两连接重叠仅一次变更，后到ALREADY_DISABLED；重复旧版本不改server/登记任何终态字段。runtimeafter-repeat独立快照与after-disable相等；BUSY单列。未来启用周期旧请求由2.8补。 |
| 06 | 后端七类无权身份覆盖原ID和不存在ID的停用/结果读取，401/403、no-store、无data/共享标记且无写入；head/admin正向、缺失/错误CSRF及十类伪造关闭范围/操作者字段拒绝。取锁前身份/版本变化、真实Mock重置旧登录另测；runtime成员直请求、失权清内容。 |
| 07 | `test_actual_two_connections_both_commit_orders[0-create/1-create]`真实2.2创建和停用两个独立客户端/连接重叠；创建先则新原条纳入关闭，停用先则无新条；第三连接核对计划、归属及零未结束。轨迹在backend-target-03。 |
| 08 | 同测试update两序：更新先保留最新说明/预计再管理关闭（登记v4），停用先拒绝旧更新（v3）；服务器管理版本不受计划更新驱动。实际独立连接/COMMIT轨迹和第三连接逐字段核对。 |
| 09 | 同测试end两序：本人先self原时间/操作者保持，停用先后到ALREADY_ENDED、不改成self；其他目标未结束正常关闭，原self保持。完整关闭测试重复本人结束及原ID结果亦符合。 |
| 10 | 同测试correct两序：先修正后旧停用409，手动读取新版本后停用；先停用后旧修正409，再手动当前版本修正保持停用及全部终态。另测停用名仍唯一。runtime真实停用后修正+独立终态快照相等。 |
| 11 | 同测试revoke两序：真实撤销与停用重叠，遗留纳入、停用后撤销不改终态，head/角色等保持；补充两序后P08当前邮箱读取正向，见revoke-contact-04。无通过撤销管理者绕过规则。 |
| 12 | `test_fault_rolls_back_all_rows_and_closes_connection`三阶段分别在改清单后、关闭首条后第二条UPDATE失败、全部关闭但COMMIT前故障；完整前后快照恢复且连接已close。忙碌503 DATABASE_BUSY独立用例。全部实际在backend-target-03通过，不逐条提交，无网络持锁。 |
| 13 | 最终runtime两模式U真实已提交丢响应，先未知不自动重放，再模拟身份核实网络失败清内容但保留数字原ID，恢复后原ID当前事实核对；GET失败不假空。各8个GET/POST悬挂/晚成功失败、切T/返回S，旧收尾不改新目标/busy/焦点，POST次数受控。模型另测畸形结果不假成功。 |
| 14 | `test_real_closed_terminal_survives_full_identity_chain_and_restart`真实关闭→撤销→原账号重申→拒绝→补正→再审→已核对关联→Mock换邮箱→Mock找回→新身份原ID核对及重启；server_disabled/self整行保持，旧登录401，再获批只member，S仍停用不能新建。无fixture冒充该联合业务链。 |
| 15 | 最终Edge158.0.4370.45，1280×720/100%、1440、900/640px；长名转义、可读影响、Tab循环、Escape/取消、正常成功焦点、旧响应零focusin及后续键盘可继续。截图人工AI视觉自检确认1280和640完整可读，无截断；CSS/视图未变的初轮截图亦保留。敏感响应no-store、无持久浏览器存储。不是A本人验收或无障碍认证。 |
| 16 | runtime最终demo同源及development代理完整取消→确认→共同关闭→旧写拒绝/原因→重复→停用后修正，第三连接和各自同库重启完整状态相等；后端真实五类竞争/回滚/身份链及原业务联合回归齐备。最终本人副本机器预检停止，不控制AutoDL或编造外部效果。 |

测试代码及完整参数名可由[完整源码差异](delivery/source.patch)定位。正式故事、依赖和原始契约索引见[start-and-plan.md](start-and-plan.md)，不是以此表替代原AC。

## 保留失败、排除项与剩余事项

[失败历史](failure-history.json)保留真实首轮、修复和复验，不把后续通过回写原失败。开发自检发现及修复不冒称独立评审关闭。当前没有自检已知未修复产品阻断，仍需新聊天独立审查。

- O26-01继续open/root-cause-unknown；本次通过不证明原间歇身份核实/人工首次焦点现象原因已解决。
- Git六项未执行，D22-01 medium/defer/open保持；test_git_checkout.py仍含固定0006_probe.sql，未修复或默认为通过。普通迁移测试使用动态后续编号，已在本轮适用全套通过，两者不能混同。
- 2.8重新启用及跨周期旧停用、启用后旧关闭不恢复/完整业务备份恢复由后续接续；史诗3真实任命/降级/交接及E1-R4、最终全系统FR/NFR/外部价值仍待。当前角色fixture仅用于权限边界，不宣称正式任免已实现。
- 实验A继续观察至2026-12-07T19:56:03+08:00，不提前结算；R1—R3仍in-progress。未测个人分钟/等待/准确消息时刻留空，点数不折算工时或容量。
- A人工M01—M15及明确接受全空。先按[新聊天独立评审请求](independent-review-request.md)切到同目录新空白聊天，评审后回本开发聊天；然后按[每批最多三项人工指南](manual-check-guide.md)执行。不要把机器预检当本人操作。

用户指令优先于bmad-build默认委派/自动评审/最终done流程：本聊天顺序直接实现，无子agent；差异以无索引文件生成，不暂存；跳过默认三层子agent评审及任何发现数量下限，不造缺陷。停在review，不执行自动done或代填人工结果。项目规则文件、批准规划原文、锁/迁移及Git索引保持。

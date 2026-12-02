# 故事2.4开发自检报告

本报告只记录开发自检。正式14项AC沿[epics故事2.4](../../../_bmad-output/planning-artifacts/epics.md#故事24确认结束本人登记并保留原记录)，规格经A明确“批准并继续”后顺序实施，无子agent。独立评审、A本人操作及明确接受尚未发生；不标done，累计接受仍12条86点。完整使用闭环及R1—R3效果评价在2.4正式接受后接续，当前未完成。

## 基线、隔离与实现

真实HEAD为`4c299d5c5f1a3f4710e2971e3ed19a4945df6ece`，分支`main`，标题`feat: view shared server plans and current contacts`。初始工作区干净，本地origin/main一致，仅检查本地引用，未联网fetch。开工采集[基线/原源码/索引/15项保护指纹](preflight-baseline.json)，没有复制旧故事材料。所有产品变更为本次未提交工作区，Git索引、提交、推送均未操作；完整差异及新增全文见[delivery/source.patch](delivery/source.patch)，全部现行源码/构建、变更和保护文件原字节见[manifest](delivery/manifest.json)。

后端复用既有registrations及分层，新增`POST /api/registrations/:id/end`和`GET /api/registrations/:id`。写事务取`BEGIN IMMEDIATE`后核对当前登录版本/active及原ID本人归属；首次终结设self、固定“本人结束”、当前本人操作者、统一结束/更新时间及version+1，不改计划/归属/创建时刻。重复只返回ALREADY_ENDED及原终态；GET同一只读事务授权/取值，不写时间。没有新增表、迁移或依赖，不提前更新计划/停用/角色能力。

P07沿原tokens和原生模态dialog，先重读目标，再弹出完整服务器/本人/计划和收尾责任；取消不写，确认才POST固定ID。结果不明时单独保留本次原ID的内存上下文，通过只读接口核对；不能因当前无本人条目断言结束成功，也不能用新条替代原ID。结束响应后重读共享快照，新条可与旧结果同时正确显示；目标/身份代次丢弃过时响应。敏感资料不写浏览器持久存储/URL/日志，接口no-store。

正常收尾提示本人先在AutoDL关闭自己账号下该服务器本次使用相关实例/容器、释放本人占用，再结束人工登记。按钮不自动控制、检测或证明释放，不操作真实AutoDL，不新增容器ID/逐容器登记/勾选证明。

测试沿公共pytest配置隔离（收集期及每用例空配置根），真实文件SQLite/迁移/外键/CSRF、虚构API账号及MockSMTP。正常模式验证复制本次源码/构建到新`.analysis/review-isolated-*`，原注册/申请→真实CLI初始head→真实审核/新增服务器；每轮新库，不读取个人库或凭据。SMTP适配强制Mock，真实邮件0；无AutoDL调用。Edge使用独立临时浏览器配置/Cookie，不用两标签伪装不同人。

## 命令与实际结果

根目录：`D:\UserData\Documents\ChatGPT\软件工程项目`。Python3.14.5、SQLite3.50.4；Windows稳定Edge实际为`158.0.4370.45`，由真实Edge二进制以headless/CDP执行（不是纯DOM模拟），A交互验收仍待。窗口1280×720 CSS/100%基线、1440px参考及900px窄电脑窗口，设备倍率1；字体/CSS沿原正式tokens。未升级锁定依赖。

| 实际执行 | 结果和原证据 |
| --- | --- |
| `uv run --frozen python -m pytest --ignore=backend/tests/test_git_checkout.py -q -s` | [适用回归](backend-regression-01.log)：658 passed，含35项新增结束检查、前序真实身份/创建/共享联动和原NFR-2三类30轮。公共隔离最终blocked列表为空；合成哨兵负测试不是真实个人文件。Git六项明确排除，不称所有测试全量通过。 |
| `npm.cmd --prefix frontend test` | [最终frontend-05](frontend-05.log)：354通过，无失败/跳过。18项新增结束模型检查覆盖真实createAuth短暂空身份、确认/取消、拒绝、未知原ID、新条、晚响应、目标切换、失权和只读核对被打断。 |
| `npm.cmd --prefix frontend run build` | [最终build-04](build-04.log)：exit0。最终前端命令显式使用新空user/global npm配置与独立cache，不安装/升级依赖。 |
| `uv run --frozen python scripts/verify_end_registration_runtime.py --output evidence/acceptance/2.4/runtime-06` | [最终两模式结果](runtime-06/results.json)：demo同源和development/Vite代理各完整小流程、各自同库重启及第三连接核对通过；[demo Edge](runtime-06/demo/edge/result.json)、[development Edge](runtime-06/development/edge/result.json)、各自restart.json保存实际版本。 |
| 原共享及创建浏览器入口影响回归 | [shared-regression-01](shared-regression-01/results.json)及[usage-regression-01](usage-regression-01/results.json)：两模式Edge及各自重启均exit0；共享回归含每模式96项NFR-1。后续仅结束反馈清旧提示，创建/读取逻辑未变，按影响复用上述刚执行的入口证据，不冒称这些脚本验证了后补结束分支；结束最终另由runtime-06复测。 |
| 本人环境工具机器预检 | [manual-preflight-01](manual-preflight-01/result.json)：prepare/start/status/stop/start/status/stop/status八命令均exit0；5有效虚构账号、唯一head、4目标、0登记，源码/迁移/构建逐文件一致，同库重启数据保持，最终无本故事运行进程。未打开人工GUI、未代填A操作。 |

首次后端定向34项中33通过1失败、前端352项中346通过6失败、Edge前三轮失败均保留；修复后的86项定向、352项前端及runtime-04为中间复测，最终表格以现行字节的最后验证为准，数字不相加。[failure-history](failure-history.json)区分产品问题、测试前置和工具错误。早期终端重定向存在部分中文编码损坏，原文件不覆盖；最终后端、前端/构建和各runtime子日志按UTF-8保留，错误编号/数量及后续证据可核对。没有把失败历史写成首次通过。

## 逐项AC证据（当前适用段开发自检）

下表不是人工验收签字。后端测试源均位于`backend/tests/`，前端位于`frontend/tests/`；实际通过包含在上述日志中。额外真实更新/停用/角色分支另列待验证。

| AC | 已执行的可观察结果与证据 | 余项/人工 |
| --- | --- | --- |
| 01 | `end-registrations.test.js`确认/取消及目标切换；最终Edge的at完整长目标、本人账号/R/计划/实例容器提示，ShiftTab/Tab环回、Escape及按钮取消POST=0；确认才POST=1。无输入名称/勾选/新页面。 | A待按M07—M09操作；不测试真实关机。 |
| 02 | `test_real_end_shared_removal_repeat_new_id_and_old_request`三种预计（未来/已过/unknown）真实create→end，核对self原因/操作者/时间/version及原计划字段不变；另一成员保持。 | A待M10。 |
| 03 | 同测试及最终Edge另一成员/第三人读共享，R移除、乙保持、unknown目标真实空表只报“暂无未结束登记”，新建可用；同页明确原ID方式/时刻。 | A待M10—M12。 |
| 04 | `test_two_independent_end_requests_one_terminal_and_repeat[False/True]`同一文件库独立Cookie/CSRF/连接、Barrier重叠、第三连接；初始未结束返回一ENDED一ALREADY，初始已结束两ALREADY；原终态整行保持。`test_server_disabled_repeat_keeps_legal_original_terminal_fixture`只测合法管理终态重复。 | 真实停用→重复本人结束留2.7，不算已执行。 |
| 05 | 请求真实结束R→按2.2新建N→旧R重复只反馈R且N逐字段保持；前端模拟晚响应及Edge已提交R响应暂停、另一独立本人会话真实创建N、放行后新条仍在。 | A待M12；不新增恢复功能。 |
| 06 | `test_nfr1_end_and_result_current_identity_zero_leak`8身份×存在/不存在ID×GET/POST=32项；active真实R及联系资料正向对照，每项登记/课题组/邮箱泄露0。普通成员/admin合法角色前置/head对他人原ID均403，伪造结束字段拒绝，缺失/错误CSRF零写，非法ID422、不存在404，GET/no-store/额外查询拒绝；原共享入口矩阵另在本次适用回归执行。 | admin角色仅权限前置，不计3.1真实任命；A不替代直请求矩阵。 |
| 07 | `test_real_identity_api_before_or_after_end_transaction[identity/end,revoke/reset]`使用既有真实撤销/找回API。结束请求等待获事务前先完成身份提交则403/401且原行不变；结束先提交则后到身份变化不回滚/重开self。Edge旧弹窗遇真实撤销后切回清共享/关闭旧操作，原IDGET403无data。前端代次/核实交错测试丢弃晚响应。 | 真实角色变化仍留史诗3。 |
| 08 | `test_ids_csrf_get_no_write_and_old_version_tolerated`合法新版计划前置version7/说明，结束不提交expected_version，保存version8且新说明/计划保留；重复不再改时间。 | 仅结束端旧版本容忍；2.5真实更新先提交→结束、结束先提交→更新拒绝仍待验证。 |
| 09 | `test_end_create_real_lock_order[create/end]`两独立请求/连接，暂停持锁路径/第二请求真实BEGIN等待，两种确定顺序及第三连接：创建先有R则EXISTS随后R结束；R先结束则创建新ID，未结束最多一条。日志有连接/事务时间与结果，BUSY未算重复。 | 原NFR-2三类30轮另实际执行，不由本项代替。 |
| 10 | `test_write_fault_busy_and_constraint_roll_back_whole_original`真实写结束后注入异常、CHECK半终态无效写、真实锁超时；前两项原整行回滚，BUSY503且确定未保存；解锁后正常成功。最外层transaction单一SQL COMMIT/ROLLBACK，teardown显式关闭。 | 不把模拟故障当生产故障发生。 |
| 11 | 前端“已提交/未提交”两未知分支，原IDGET失败继续未知、不重放POST，核对仍未结束只允许重新打开确认；错误ID/缺终态字段不采信。最终Edge真实commit后抛掉响应，页内未知→原IDGET读到self且POST仍1；当前本人条目/后来新条不能替代原ID。 | 当前失权按原身份入口办理，敏感操作上下文不持久化；A普通点击不替代故障注入。 |
| 12 | `test_actual_terminal_reapplication_profile_email_reset_new_and_restart`真实self R及另一台未结束N→撤销→重申/拒绝/补正/重审→profile核对→Mock换邮箱→找回→新登录→新建不同ID→旧R重复→重启；关键节点第三连接原R/N逐字段保持。共享不列R、未获批无权、旧登录401。E1-R1/R2当前self分支有真实业务链。 | server_disabled、服务器修正/停用启用及角色真实联动留对应故事。 |
| 13 | 最终Edge三窗口、长目标、at/unknown、Tab/ShiftTab、取消回焦、成功回本人结果区、提交防连点/结果不明/CSRF/失权；Vue转义恶意形似文本、no-store及localStorage/sessionStorage空。前端网络/权限/代次测试实际通过。 | A键盘/布局体验待M07—M10，不冒充全无障碍认证。 |
| 14 | 新虚构环境经原API注册/申请、真实CLI初始head、真实审核及管理员API新增→两成员Edge创建→第三人共享→取消/确认→刷新→再创建→旧请求/晚响应→撤销/重申重审→两模式各自重启；第三连接核对4个self+3个未结束原行、归属/外键/head。 | 独立评审/A人工接受待；完整使用闭环及改进效果在正式接受后接续。 |

## 新接口/NFR与原业务接续

新增32项结束/核对拒绝有有效数据正向对照，并非“库里无数据所以不泄露”。8身份为未登录、none、pending、rejected、revoked、原账号重申pending、原账号重申rejected、真实重置后的旧登录；全部403/401且无data，无权错误不携带他人终态。合法成员只能读自己已知ID，未新增历史列表或公共结果token。普通admin前置只用于权限边界，其他角色管理未实现。

E1-R1/R2通过真实self终态链接续；E1-R3新增写/读取当前授权及旧页；E1-R4真实任命/降级/交接继续未来。当前测试不宣称全系统NFR、完整生命周期或真实外部价值通过。正常开发/演示模拟邮件不替代真实收信，本故事没有新增真实邮件义务或发信授权。

## Git六项、D22-01及排除影响

`backend/tests/test_git_checkout.py`六项仍未执行：模块会在临时仓库`git add/checkout-index`，本任务禁止暂存，故整模块排除，不默认通过。D22-01继续medium/defer，固定`0006_probe.sql`与现0008迁移链重号尚未适配。本故事无新迁移、不改过滤/属性；全部8个旧SQL及规则、锁、包声明、.gitattributes共15项按基线原字节核对，Git索引也保持。但这些指纹不证明真实索引检出，未来获明确隔离暂存授权后仍须适配并实测原六项。原历史迁移测试本次未排除，包含在658项内。

其他明确待验证：2.5真实更新/结束两种先后；2.7真实停用共同管理关闭及self保持；2.8启用不恢复/完整业务恢复；史诗3真实角色变化；A本人验收、独立评审、教师验收及外部使用价值。未在本故事提前实现这些能力，不借fixture记通过。

## 交付与下一步

[新聊天独立评审请求](independent-review-request.md)已给准确绝对目录、根AGENTS加载、完整真实HEAD、完整源码/新增文件及指纹入口和参与关系；需新空白聊天评审，之后返回原开发聊天顺序处理发现。未调用消息工具发送给其他人/聊天。[人工指南](manual-check-guide.md)每批最多三项，明确目录/窗口/虚构角色/动作/预期/不符反馈；评审后再逐批执行，本人结果留空。

不增加接受点数；规格in-review和原生review只表示送评审。R1—R3继续in-progress，不能由本次指引编写或自动测试推断改善有效。2.4正式接受后接续完整使用闭环，再请A评价三项；不开始2.5。实验A观察至`2026-12-07T19:56:03+08:00`，本故事未接受前产品修复、测试/工具修正不混入已接受实验故事的done后返工；当前未确认新增相关已接受原缺陷，不结算最终次数或预填最终0。

交付收尾工具观测：`2026-12-02T22:10:12.431916+08:00`（非准确消息时刻/个人工时）。完整源码差异已分段读取并对照实际调用/测试；源码层自检不冒称独立评审。按用户要求不运行技能默认子agent评审层，不凑发现；下一步为新聊天独立评审。全部服务在自动验证结束/机器预检后停止，虚构本人预检库保留。

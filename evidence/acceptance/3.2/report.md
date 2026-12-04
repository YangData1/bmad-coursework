# 故事3.2开发自检报告

本报告是开发自检，独立评审和A本人验收/接受另行进行。当前只实施3.2，不交付3.3，不自动关闭史诗/冲刺；累计接受仍18条136点，3.2/3.3余26点。

## 真实基线与范围

- HEAD：`323820e704002d5b372215d0295cd0c61606a21c`；分支`main`；标题`feat: appoint active members as administrators`。开始时本地origin/main指向相同提交，未联网核验远端服务。全部3.2变更为未提交工作区。
- 起始状态见[before-state.json](before-state.json)：已跟踪差异与暂存为空，17份既有未跟踪文件都在用户指定四组排除中，原字节保留；索引SHA-256、270份源码及规则/0001—0008迁移/锁已记录。
- 用户已明确“批准并继续，保留完整规格”。完整冻结意图及检查点见[实施规格](../../../_bmad-output/implementation-artifacts/spec-3-2-demote-administrator.md)、[批准记录](spec-approval.json)。记录观测时刻不是用户消息准确时间，不推算个人工时。
- 未改规则、迁移、依赖或锁；无Git暂存/提交/推送、远端写入、子agent、个人库/凭据、真实邮件或AutoDL操作。测试使用隔离库和MockSMTP；正常模式进程亦来自新虚构副本。

## 实际行为

P12复用原目标读取和3.1任命，增加同页降级确认/取消。服务端在短BEGIN IMMEDIATE取锁后复核操作者当前登录版本/资格/head，原目标ID/active/admin/非head及D-112两序号/head版本；只共同保存management_role=member和demotion_seq+1。唯一head指向/version、资格、auth_version、撤销序号、原账号/资料/密码/申请/邮箱/服务器/全部登记保持。重复或过时角色请求409，不递增第二次提醒。

原Cookie新管理读写按当前角色拒绝；共享与本人登记仍按active成员权限。旧管理页核实后清内容与导航、回P01准确提醒，“以普通成员身份继续”免密码到P06。资格撤销、改密仍各走原分支，重新任命时按当前admin显示，不用历史降级倒退权限。

本人context返回签名的已展示事件快照；ack只推进该事件的既有已见计数，不借空体吞掉最新计数，不恢复资格/管理权。签名绑定原账号/登录版本/提醒类型/既有序号，不新增版本机制或数据库字段。旧ack响应不采纳为当前身份，随后新context核对；新核实、后续用户活动及旧操作失效后不抢焦点。P12保留R31-01操作/身份/生命周期/活动保护，未知按原ID核对事实、不自动重放。

## 逐项AC追溯

完整权威为epics故事3.2原文；下表为实际执行入口，不代替或削减原AC。后端文件名统一在`backend/tests/`，前端在`frontend/tests/`。

| AC | 开发自检证据与观察 |
| --- | --- |
| 01 | 两模式Edge真实P09→P12，长目标/关联、前后角色/保留影响、确认与Tab/Escape取消；取消计数零POST。后端真实3.1任命后正式降级。 |
| 02 | `test_administration_demotion.py::test_only_role_and_demotion_seq_saved_original_cookie_member_capabilities`前后完整业务快照；Edge第三连接只允许角色与序号差异。 |
| 03 | `test_head_invalid_and_old_snapshots_zero_writes`覆盖head/member/none/revoked/缺失/旧head和两目标序号，409/404零写；既有数据库head兜底回归。 |
| 04 | `test_nfr_current_roles_real_shared_positive_no_management_leak`的11类身份，有真实共享正向对照；`test_strict_fields_and_csrf`伪造/缺错CSRF/额外字段，拒绝无无权详情。 |
| 05 | `test_administration_demotion_continuity.py`真实任命正向管理后降级，原Cookie七类管理读写403且零业务变更，本人/共享仍许可。未交付交接路由仅404，不冒称3.3授权已实现。 |
| 06 | 两模式原Cookie旧管理页→清内容/P01→免密码P06；`auth-notice-snapshot.test.js`确认快照与身份分支，重新登录不重复旧事件。 |
| 07 | continuity实际self/server_disabled/未结束三类记录，降级全字段保持；本人真实创建/更新/结束、新ID/唯一、共享与他人ID拒绝。 |
| 08 | `test_real_same_and_different_demotion_requests`四组独立请求/连接、BEGIN重叠、提交/回滚轨迹及第三连接：同目标一次、不同目标均可。 |
| 09 | `test_real_management_and_own_write_both_orders`七类管理写入各两序；先合法提交结果保持、降级先提交则等待写入锁后403零写，停用共同关闭不半保存。 |
| 10 | 同一测试的本人创建/更新/结束各两序：降级不废成员写权，按原版本/唯一/原ID终结；原三类登记及head核对。 |
| 11 | continuity真实admin不能直接撤销→正式降级→另行撤销→重申→拒绝/补正→再获批仅member；三类归属终态保持。 |
| 12 | continuity真实降级后管理员关联修正/Mock换邮箱/找回，原ID/member/head/登记保持；只有真实改密401 SESSION_RESET、后续撤销按撤销分支。原身份相关全套回归。 |
| 13 | `test_atomic_failure_after_each_write_and_busy_then_retest`分别在仅角色写后/序号写后提交前故障，共同回滚；独立持锁503与修复后重试，原数据保持。 |
| 14 | `test_real_cycles_old_role_requests_ack_only_seen_snapshot`真实任命/降级/再任命/再降级与撤销再获批，旧任命/降级409；旧ack不吞第二次，签名/账号/登录版本/未来快照拒绝；等待中的旧任命真实周期另测。 |
| 15 | `administration-demotion.test.js`、`auth-notice-snapshot.test.js`与两模式实际DOM：悬挂写可主动GET核对/换目标，未知不重放，晚成功/失败在新核实后不回填或抢焦点，旧管理GET及旧ack晚响应边界。 |
| 16 | 实际稳定Edge记录版本，1280×720 CSS/100%、1440/900/640宽度，长目标和课题组、Tab循环/Escape、安全焦点/文字状态；白名单/no-store沿接口与原安全测试。 |
| 17 | 两模式真实CLI/API前置→实际P12任命→原会话管理→降级→旧管理拒绝→成员继续及各自同库重启；第三连接核对。原R31-01必要焦点回归、新人工副本准备单列。 |

## 执行数量、版本和失败历史

最终送审核对：后端当时适用全套995通过，随后最终降级专项64通过（含新增4项）；仅收集999，分批去重覆盖999，未声称最后重跑全套999。前端最终572通过/0失败/0跳过，`build-final-05.log`构建通过；最终`runtime-final-07/results.json`两模式各16组及各自重启通过，包含原Cookie实际本人更新→结束→再创建。Edge为`Edg/158.0.4370.45`；R31-01原焦点回归两模式34组、原密码重置完整两模式/重启通过。项目Python3.14.5、SQLite3.50.4，实际版本与锁摘要见运行JSON。

最终人工副本见`manual-preflight-final-02/result.json`：源码/迁移/构建匹配，新虚构前置/三类登记就绪，尚未任命或降级；机器预检业务数据不变，限定PID已停止，数据库保留，A本人0/15、接受空。旧预检副本因构建变化已被新副本取代，旧库也保留，不沿旧版本开始人工检查。

最终准确计数、命令/退出码及来源版本见[verification-summary.json](verification-summary.json)；每条命令都有独立`*-command.json`和同名日志，包含开始/结束代理时刻、基线和执行开始源码指纹。最终收集只用于确认覆盖登记，不当作执行。

已经实际完成的适用全套为`backend-all-01.log`的**995通过**，含NFR-2三类各10轮共30轮真实并发；Git原六项模块排除。全套开始后增加4项安全/等待边界并强化部分专项落库断言，须以最终专项执行补足；不能把995与重跑子集简单相加，也不能称后来又一次执行999全套。

首次后端专项`backend-target-01.log`因新文件未导入依赖setup fixture产生32项setup error，测试正文未执行；已补齐fixture加载，`backend-target-02.log`60项实际通过。原失败不删除、不改成产品失败或通过。首次前端569与build-01、runtime-01两模式各12组及各自重启通过是当时状态；后补提醒焦点/核实失败保护、长目标课题组及增强晚响应后，使用最终新标签复测，不能把旧运行冒充最终版本。

完整失败/修复/重测索引见[failure-history.json](failure-history.json)，矩阵运行审计见[matrix-audit.json](matrix-audit.json)。独立评审、本人15项检查及正式接受目前为空，不以机器操作或截图代填。

新增密码重置安全焦点探针曾出现571通过/1失败，修正提醒关闭包装的上下文捕获时点后，保留原期望的探针恢复并572通过；中间临时缺探针的571通过不作为最终完整结论。本人登记追加Edge探针的日期输入方式/新建表单等待遗漏，以及汇总工具漏识别pytest点号前缀，均修正工具并保留失败，不伪装成产品业务故障或省略历史。最终产品/构建一致性由最终运行源码指纹和新人工预检核对。

开发顺序自检已核对完整差异，不是独立代码评审。依用户明确要求，本聊天不启动技能step-04默认的三个子agent评审层（blind-hunter、edge-case-hunter、verification-gap），不生成独立评审结论、不运行step-05收口为done；将其交给同目录新空白评审聊天按已安装bmad-code-review及项目规则执行。此处无待用户再次授予的开发权限，送review后只待独立评审/本人流程。

## 剩余义务和交付

- `backend/tests/test_git_checkout.py`原六项未执行，其内部含git add/checkout-index，继续受用户禁止；D22-01 medium/defer/open、固定0006_probe及真实检出/原库启动/未来迁移门禁不因其他测试通过放行。本轮未新增旧迁移用例排除。
- O26-01仍open/root-cause-unknown；本轮受控核实/恢复通过不证明旧间歇问题根因解决。保留context网络/HTTP/解析、request_id和生命周期取证要求。
- 真实唯一head交接/归属周期、3.3、E1-R4交接余段、完整F7与最终全系统义务继续；本轮不声称全系统/教师门禁/外部价值完成。
- R1具体三项一批、R2版本/前置和必要复测、R3目录/新独立聊天参与关系/返回位置已纳入材料，效果待A反馈，不关闭行动或编造零重复。
- 实验A继续观察至北京时间2026-12-07 19:56:03，不提前结算或重做X/Y，缺测个人工时/等待/准确消息时刻不补造。

完整基线差异含新增源码全文与原字节指纹见[交付manifest](delivery/manifest.json)和其source.patch/documents.patch；本轮证据清单见delivery/evidence-manifest.json。不生成ZIP或递归封存，不复制旧故事证据。

下一步使用[新聊天独立评审请求](independent-review-request.md)。评审完成回原开发聊天，核对版本后按[每批三项本人指南](manual-check-guide.md)安排；人工副本仅机器预检，不代表本人操作或接受。

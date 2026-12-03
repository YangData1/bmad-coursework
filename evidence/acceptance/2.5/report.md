# 故事2.5开发自检报告

本故事实现P07同页更新本人计划、适用延期说明、旧版本防覆盖及原ID结果核对。当前规格in-review、原生review；这是开发自检交付，独立评审、A人工操作与明确接受均待执行；不标done，不增加已接受故事或点数。

## 基线、来源和实现

真实HEAD为`a0b9dfd65b29c27b0bc6f30f90e53d8ab1331c0a`，分支`main`，标题`feat: end own registration and preserve original record`；当前产品为此基线上的未提交工作区，不能用HEAD冒充当前源码。初始工作区只存在已授权排除的2.4 npm缓存目录。[初始基线/15个保护文件/索引指纹](preflight-baseline.json)、[规格批准与冻结块指纹](spec-approval.json)、[来源及逐AC计划](start-and-plan.md)。

正式契约是epics故事2.5的14项AC及其PRD/架构/技术/UX来源，D-106已批准；本次A另明确“批准并继续”实施规格（D-204）。规则文件未修改。后端沿原三层新增PATCH `/api/registrations/:id`，只改原行预计、说明、version和updated_at，未增加迁移/依赖/表。取写锁后核对当前授权、原归属、未结束和enabled，先验版本后判说明/未来；最外层单次提交或回滚。

前端草稿保存编辑时的原版本，后台身份核实/重读不悄悄换版；冲突后必须显式刷新并手动修改。动态必填提示遵循同一原预计规则，说明的提交拒绝由服务端在版本检查后返回，避免旧页先报缺说明。保存和原ID核对均检查身份/目标/请求上下文代次，未知不重放、不根据后来保存值推断超时请求历史；原结束操作仍无旧版本限制。AutoDL不受控，预计不是释放承诺。

## 执行结果

所有命令均在项目根目录、已有锁定`.venv`执行；每轮命令/退出码和当轮源码指纹为同名`-command.json`。npm使用空用户/全局配置与独立缓存；后端公共conftest在收集期即隔离个人配置、数据库及真实网络。版本见[environment.json](environment.json)：Python3.14.5、SQLite3.50.4，实际稳定Edge为158.0.4370.45（CDP无头运行），人工有界面检查另待A操作。

| 检查 | 实际结果及证据 |
| --- | --- |
| 新规则/API初测 | [backend-rules-01.log](backend-rules-01.log)：62通过。六组原/新预计、空/空白/长说明，严格未来/原预计过期、版本先验、8身份NFR-1、归属/伪造/CSRF、故障/忙碌、终态/新条隔离。 |
| 新并发/真实身份闭环 | [backend-concurrency-01.log](backend-concurrency-01.log)：8通过。同库独立请求/连接受控重叠、第三连接和事务轨迹；真实撤销/找回及重申/补正/重审/核对/换邮箱保持原计划/self。 |
| 适用后端回归 | [backend-regression-01.log](backend-regression-01.log)：728通过，包含上述70项及原NFR-2三类各10轮共30轮；Git六项排除。公共隔离blocked列表为空。 |
| 角色本人正向补核 | [backend-manager-positive-01.log](backend-manager-positive-01.log)：2通过。自检补齐admin/head本人可更新；普通admin仅合法角色前置，不冒称真实任命。此两项在728全套之后新增并单独执行；不声称全套已跑730，也不把重叠测试相加。 |
| 前端 | [frontend-targeted-01.log](frontend-targeted-01.log)原39通过/4失败保留；修复后[定向43通过](frontend-targeted-02.log)，[全部423通过](frontend-all-01.log)，含原2.4 R24-01模型回归。 |
| 构建 | [build-01.log](build-01.log)：Vite构建成功；前端产品源码与当轮构建一致，构建指纹另见delivery。 |
| 2.5两模式主流程/重启 | [runtime-02/results.json](runtime-02/results.json)及各模式`edge/result.json`和`edge/restart.json`：demo构建同源、development代理均通过，均同库重启。原runtime-01脚本失败保留。 |
| 2.5晚响应矩阵 | [late-runtime-02/results.json](late-runtime-02/results.json)及两模式`edge/result.json`：每模式20场景，PATCH/GET×成功/失败×参数路由/历史后退/卸载/切走停留/原页面；R真实更新后结束、新建N、原终态和新N逐字段保持，N仍可正常取消/结束。原late-runtime-01的同步失败保留。 |
| 第三连接补核 | [third-connection-field-audit.json](third-connection-field-audit.json)：对runtime-02真实已保存请求/第三连接快照逐字段补核，计划/说明/版本/创建/更新/终态时刻一致；这是离线补核，不冒称又跑一次Edge。 |
| 原创建/共享/结束浏览器回归 | [related-runtime-01/results.json](related-runtime-01/results.json)、[related-edge-01.log](related-edge-01.log)：原2.2/2.3/2.4脚本分别两模式及各自重启全部通过。执行入口`verify_update_registration_regressions.py`；仅复用原脚本，在新虚构库执行，不复制旧证据。 |
| 本人环境机器预检 | [manual-preflight.json](manual-preflight.json)：新虚构副本源码/构建一致，4服务器/5有效账号/唯一head/零登记；start→status→stop→start→三角色Edge登录/只读→status→stop→status通过，数据库保持且process=null。未打开A的GUI或口令文件，不代表A已人工检查。 |

## 逐项AC证据

表中结论均为技术自检；A人工结果全部空，不用截图/AI结论代替接受。

| 正式AC | 实际断言和入口 | 自检结论 |
| --- | --- | --- |
| 01 | `test_note_rules_and_saved_fields_shared_and_read_only`及runtime-02：原ID/归属/创建/结束字段保持，只有成功保存version+1、服务端时间，P07摘要及共享重读一致。 | 通过 |
| 02 | `test_invalid_new_estimates_zero_write`、`test_exact_now_old_overdue_and_expiry_reads`、`test_legal_update_before_real_revoke_kept_and_time_after_lock`：缺失/非法/无时区/矛盾拒绝；等于/过去及锁等待后到期拒绝；原已过期仍可合法更新；北京时间/UTC毫秒。 | 通过 |
| 03 | 六组原新预计×三类说明矩阵：具体延后/具体→unknown必填；提前/unknown→未来、不变的合法更新不额外强制。Edge实际四种切换和缺说明拒绝，长文本不截断。 | 通过 |
| 04 | `test_version_before_note_and_newest_old_estimate`与`test_actual_controlled_update_end_and_two_old_pages[update-update]`：20→18先成功，旧19先409；刷新后18→19才须说明。两独立连接重叠及第三连接证明胜者内容/时间不变；缺少/非法版本无fallback。 | 通过 |
| 05 | `test_current_identity_matrix_no_leak`的8身份×原ID/不存在ID×PATCH/结果读取，有真实共享及active正向对照；其他member/admin/head不能代改、admin/head本人正向、伪造字段/CSRF拒绝。权限先于字段/版本反馈。 | 通过 |
| 06 | 受控`first=update/end`真实API两序和事务轨迹：更新先提交后结束保留新计划再self；结束先提交后更新409且原终态不变；他人行不变、共享移除。补齐2.4 AC08及FR6真实联动，不用单连接顺序调用冒充。 | 通过 |
| 07 | 真实R结束→真实N创建→旧R更新/重复结束，原行和新行保持；前端晚响应矩阵验证不作用新N。server_disabled仅合法隔离终态前置，真实停用/启用链仍待后续。 | 当前范围通过，未来链待验 |
| 08 | `test_waiting_rechecks_actual_identity_and_enabled`、合法更新先于真实撤销：等待前状态不沿用，撤销/重置先提交拒绝，先合法保存则保留。enabled拒绝仅隔离状态前置；Edge撤销旧页和原回归重置提醒，失权草稿/共享清除。 | 当前范围通过，真实停用/角色待验 |
| 09 | 规则测试只读前后原行一致、runtime-02共享新值/说明/时间与本人一致；真实短期新预计到时派生提示但计划/版本/时间不变，unknown不过期。 | 通过 |
| 10 | 模型43项和Edge主流程/40个晚响应场景：防重复、普通字段保留、显式刷新重改、未知按原ID且不反推历史/重放；换目标/身份/新条隔离成功与异常。F25-01修复及重测历史保留。 | 通过 |
| 11 | `test_terminal_new_id_disabled_and_fault_rollback`：写后提交前sqlite故障共同回滚；字段/冲突保持整行；独立连接持锁超时503 DATABASE_BUSY，后续合法请求仍可成功。连接/事务继续由原公共finally退出。 | 通过 |
| 12 | `test_actual_updated_plan_and_terminal_identity_cycle_restart`：真实更新+self旧条→撤销/重申/拒绝/补正/重审→核对/Mock验证换邮箱/找回→新密码登录/后续更新/同库重启；原ID/归属/计划/时间/终态保持，联系读当前资料。 | 当前身份链通过，未来管理关闭/角色待验 |
| 13 | Edge158.0.4370.45、1280×720/100%、1440/900/640宽度，Tab/焦点/字段错误/长说明及字面script转义；保存前摘要不改、显式刷新清旧草稿；no-store、不持久存储。查看截图已做开发视觉自检，不能代替人工实际操作。 | 技术自检通过，A人工待验 |
| 14 | 真实API/CLI准备账号/资料/head/服务器；创建→共享→四种更新→共享→结束及新条/异常/身份链；独立会话/连接/第三连接、demo/development及重启持久。源码/构建/锁/版本/失败记录和逐AC交付。 | 技术自检通过，独立评审/接受待办 |

## 失败、修复与复测

[failure-history.json](failure-history.json)按实际发生记录F25-01、T25-01—04。F25-01是产品恢复遗漏，修复观察registration/busy/uncertain，使旧请求结束后新条草稿可用；原39/4日志不覆盖。另四项为UTF-8控制台、CDP重复变量声明、等待Vue可操作状态和默认Git检查不识别CRLF的工具问题，各自保留失败与新轮通过。均为本故事开发自检阶段问题，不倒填为已接受故事done后返工，不结算实验A。

## 排除、剩余事项和交接

- `backend/tests/test_git_checkout.py`六项仍未执行，因为内部会在临时仓库git add/checkout-index，本任务禁止暂存。D22-01继续medium/defer，固定0006_probe与现有迁移链重号未修；15保护文件及索引一致不替代真实索引检出。
- 真实服务器修正、停用/启用、管理关闭原子链及角色任免/交接、E1-R4和全系统最终NFR合并、完整业务备份恢复继续对应故事。合法状态/角色fixture只验证当前拒绝边界，不计未来功能已交付。
- 本次全部虚构隔离库/MockSMTP，不读取个人配置凭据、个人数据库，不真实发信或控制AutoDL；未请求现实管理员参与/真实邮件，不据此宣称现实外部价值。
- 当前13条94点已接受、剩7条68点保持；2.5虽开发自检通过仍待独立评审与A本人检查/明确接受，不增加8点。R1—R3继续in-progress；本故事按三项指引、环境/指纹/启停预检、按影响复测和一次讲清聊天交接落实，效果待后续实际评价。
- 实验A继续观察至北京时间2026-12-07 19:56:03，未结算最终返工数；不改X/Y历史、不推算个人工时或速度。

交付包含[完整源码差异/新增全文/指纹](delivery/manifest.json)、[本人指南](manual-check-guide.md)和[新空白聊天独立评审请求](independent-review-request.md)。无递归ZIP或旧故事大封存副本。评审使用同一项目目录的新空白聊天，完成后回本开发聊天按每批最多三项安排人工检查；当前不启动本人操作或2.6，不暂存、提交或推送Git。

## 交付核对接续

已实际读取临时完整源码差异1454行（17个变更源码，其中12个新增文件全文），核对规格任务/矩阵与测试日志；[verification-audit.json](verification-audit.json)为顺序开发自检记录，不是独立评审。已确认构建/测试/Edge当轮产品源码指纹与当前一致。最终交付manifest再次核对原HEAD/分支、15保护文件、冻结块及Git索引，既有2.4 npm缓存保持排除；未开始2.6。

默认git diff --check的两处CRLF提示及退出2保留；命令级启用cr-at-eol并保留默认空白检查后退出0，未修改Git配置、规则或索引。[原输出](git-diff-check-01.log)及[行尾识别后检查](git-diff-check-02.log)。

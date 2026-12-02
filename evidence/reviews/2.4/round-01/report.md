# 故事2.4独立代码评审（首轮）

**结论：需修改。发现1项经独立复现的medium/P2产品问题R24-01，待原开发聊天修复及独立复验；D22-01继续medium/defer、未关闭。** 开发自检通过不等于本轮评审通过。故事保持review/in-review，人工验收与明确接受均未执行，累计接受仍12条86点，不开始2.5。

评审日期：2026-12-02（Asia/Shanghai）。评审者为本次新聊天，未参与故事2.4开发或产品修复。本轮只读产品代码、运行新虚构隔离验证、写入评审证据及故事Review Findings；没有修复产品。按A明确要求，使用已安装bmad-code-review的上下文收集→审查→核实/归并→记录流程，由同一评审者顺序执行；未启动子agent，未按默认发现数量凑数，未把多个顺序视角冒充多个独立评审者。A的明确完整评审委托及“只评审记录、保持review”覆盖技能默认确认菜单、自动修复/状态转换/下一故事选项。

## 范围与真实代码状态

- 项目绝对目录：`D:\UserData\Documents\ChatGPT\软件工程项目`。先完整读取根AGENTS.md和`_bmad-output/project-context.md`，随后读取本次独立评审请求。
- 真实完整基线/HEAD：`4c299d5c5f1a3f4710e2971e3ed19a4945df6ece`，分支main，标题`feat: view shared server plans and current contacts`。评审目标为此HEAD上的2.4未提交工作区，未使用2.3旧故事基线。
- 完整读取`delivery/source.patch`全部1,259行（14文件，新增8个；+1110/-9），包括新增测试与脚本全文，结合当前调用方/共用授权/事务/身份客户端/路由/页面复核；另读完整documents.patch、正式2.4规格及开发报告/计划/失败历史。
- 独立重新构造含未跟踪新增文件的源码差异，与交付source.patch逐字一致。逐个复核218项现行源码/依赖文件、3项构建、18项交付变更、15项保护文件、2个patch及305项开发证据指纹，初始全部一致。计数是各manifest分组，存在重叠，不能相加称独立文件数。
- Git暂存差异为空；索引SHA256为`2442bc5ef7c3a982409d37590c73a82e92ddbfe24d63b6133ea3fd0ecdfc092c`，与交付一致。只使用status/diff/show/ls-files/rev-parse/branch等读取；未暂存、提交、推送、检出或联网fetch。
- 可复核证据：[scope-verification.json](scope-verification.json)、[audit_scope.py](audit_scope.py)。最终记录引起的文档变化另见final-state.json；不回写原交付manifest来掩盖评审发生。

契约直接读取：正式`epics.md`故事2.4全部14项AC/依赖/约束及E1-R1—R3接续索引；PRD、原账号重新申请修订；ARCHITECTURE-SPINE、technical-contract、verification-plan、local-runbook；DESIGN、EXPERIENCE（含P07/F4/异常/小弹窗/焦点）；decision-log D-103—D-105；第二轮sprint-2-plan-v1.1、首轮retrospective及当前sprint-status/progress。旧规划文档中的“未实施”按其历史时点理解，不覆盖当前实际接受记录。

## R24-01：晚到异常回填已清理上下文，锁住后来新登记的操作

**严重程度medium（P2），分流patch，未修复/未关闭。来源：顺序边界审查、契约核对及独立验证。**

定位：`frontend/src/usage-registrations.js:236–237`（原ID核对GET异常）、`:258–263`（结束POST异常）。关联`:183–196`的matches/clear/目标watch，以及`frontend/src/views/ServerDetailView.vue:74`的原ID按钮、`:85`的结束按钮、`:91`的新建禁用条件。

成功响应在234/254行核对generation；异常分支只调用matches(context)，比较当前账号与服务器。这不能识别“目标已切走又切回”的旧操作。目标watch已clear掉state.context，晚到异常仍把uncertain写回true。此后canEnd为false；checkResult又因没有context直接返回false，页面也不显示核对原ID的按钮。若已有新条N，其结束按钮被旧R异常禁用；若没有新条，新建表单同样会被禁用。普通“核对已保存结果”只刷新usage模型，不清结束模型的孤立未知状态。

真实Edge复现（新虚构隔离库、构建同源模式、稳定Edge158.0.4370.45/CDP）：

1. 经真实API注册/申请、真实CLI初始head、审核及管理员新增服务器，独立本人会话创建R（ID1）。P07确认结束R，拦截已实际提交的POST响应，暂缓返回。
2. 另一个独立本人浏览器会话真实创建同台N（ID2）；通过现有Vue Router把详情目标S切到T，再切回S。路由守卫和当前身份核实照常执行，组件复用。
3. 放行一个晚到网络异常。当前页面显示N（ID2、version1、未结束）和“暂未确认提交结果”，结束按钮禁用；原ID核对按钮数量为0。再点普通“核对已保存结果”仍不恢复。POST计数仍1。
4. 独立有权API及第三数据库连接确认R已self结束、N完整保持未结束；没有越权或误结束N。影响是旧响应污染当前操作状态/恢复路径，不夸大为数据库损坏。

证据：[模型POST与GET两分支](late-error-probe.json)、[模型复现脚本](late-error-probe.mjs)、[真实Edge结果](late-error-edge-01/edge/result.json)、[页面截图](late-error-edge-01/edge/owner/late-error-blocks-new-registration.png)、[第三连接](late-error-edge-01/third-connection.json)、[浏览器脚本](late-error-edge.mjs)、[隔离启动脚本](late_error_edge.py)。复现脚本退出0表示成功观察到缺陷，不能计作产品通过。浏览器操作为AI自动验证，不是A本人验收。

违反AC-2.4-05/11/13及PC-08/13：旧R晚响应不得影响N的本人操作；结果不明应能按原ID核对；当前页面须有可操作的恢复路径。

必要修复/复验范围：异常返回也必须验证请求所属代次及仍存在的原操作上下文，丢弃已被目标/身份切换废弃的异常，不能回填孤立uncertain。补POST和GET两条“切走→切回→晚异常”回归，覆盖R已结束/另会话新建N及无N分支，确认无自动重放，N可继续正常操作、需要保留的未知结果仍可按其原ID核对。复验真实Edge路由复用和现有身份核实/未知结果交错；必要前端回归/构建及两模式受影响流程，不因修复扩大为未来2.5能力。修复由原开发聊天处理，本评审者没有提供或应用产品补丁。

## 本轮实际执行的独立验证

Python3.14.5、SQLite3.50.4；稳定Edge158.0.4370.45，1280×720/100%、1440px参考和900px窄窗；Vue/Vite等仍为原锁定版本。前端命令使用空user/global npm配置和独立cache，未安装/升级依赖。命令/时刻/退出码见各`*-command.json`；后端和前端/构建日志为UTF-8。

| 实际命令或验证 | 结果及证据 |
| --- | --- |
| `uv run --frozen python evidence/reviews/2.4/round-01/audit_scope.py` | 完整基线/新增文件/原字节及证据指纹一致；[scope-verification.json](scope-verification.json) |
| `uv run --frozen python -m pytest --ignore=backend/tests/test_git_checkout.py -q -s`（由run_check.py用同一锁定Python执行） | **658 passed**，Git六项排除；[backend.log](backend.log)、[命令](backend-command.json)。包含35项新增结束检查、真实身份联动、NFR-2原三类各10轮；隔离blocked列表为空 |
| `npm.cmd --prefix frontend test` | **354 passed / 0 failed / 0 skipped**；[frontend.log](frontend.log)、[命令](frontend-command.json)。既有18项结束模型检查未覆盖R24-01交错，不能据此给评审通过 |
| `npm.cmd --prefix frontend run build` | exit0；[build.log](build.log)、[命令](build-command.json)。产物与原manifest同字节 |
| `scripts/verify_end_registration_runtime.py --output evidence/reviews/2.4/round-01/runtime-01` | demo同源、development/Vite代理各真实创建→查看→取消/确认结束→再次创建→旧请求/晚成功→撤销重申重审；各自同库重启与第三连接通过。[results.json](runtime-01/results.json)、[demo](runtime-01/demo/edge/result.json)、[development](runtime-01/development/edge/result.json)、各自restart.json |
| 新独立模型探针、真实Edge故障复现 | **R24-01复现**，POST/GET共根因合并1项。上述复现文件和截图均独立新增，不覆盖开发失败历史 |

以上按顺序执行，没有并行运行评审agent。`run_check.py`是记录和清理环境的包装器，没有替换测试断言；原pytest命令排除范围可直接从命令JSON核对。正常模式仅复制当前app/迁移/构建到新`.analysis/review-isolated-*`，随机虚构口令只在临时副本中使用，SMTP适配Mock且禁止真实SMTP；副本验证后删除，相关验证服务均已停止。没有访问个人数据库/个人凭据，真实邮件0，AutoDL操作0。

## 重点与逐AC结论

| AC | 独立核对结果及实际证据 |
| --- | --- |
| 01 确认/取消 | 源码及两模式Edge核对完整目标/本人/计划；Escape和按钮取消POST0，确认POST1，焦点/Tab及三窗口执行。正常收尾明确先在AutoDL关闭本人本次相关实例/容器、释放占用，再结束人工登记；无自动控制/检测/证明或新增勾选 |
| 02 self终态 | 后端三种预计真实create→end；服务端固定self/原因/操作者/时刻，保留原ID/计划/归属；其他成员行保持 |
| 03 移出共享/再创建 | 独立后端与两模式Edge确认本人/另一成员刷新移除R、保留他人行、真空表只报暂无；可创建新ID。R24-01影响特定晚异常后的操作恢复，普通路径通过不消除此问题 |
| 04 重复/双结束 | 独立客户端/连接+Barrier、同一文件库+第三连接：未结束一ENDED一ALREADY；已结束两ALREADY；原整行不变。server_disabled仅合法fixture重复，不称真实停用已测 |
| 05 旧ID/新条 | 后端旧R不写N、普通晚成功Edge保持N；**晚异常路由往返分支不符合，见R24-01** |
| 06 当前权限/CSRF | 锁内require_scope(shared)→原ID本人归属；admin/head不能代结束；8身份×存在/不存在×GET/POST32项拒绝，有有效数据正向对照、共享字段零泄露；非法ID/不存在、伪造字段、缺失/错误CSRF均拒绝无写。GET同一只读事务、no-store |
| 07 失权先后 | 真实撤销/Mock找回业务；结束取锁前身份先提交则拒绝且原行不变；结束先提交则后续身份变化保留self。两模式Edge旧弹窗遇撤销清理。未来真实角色变化未测 |
| 08 旧计划版本 | 受控合法version7/说明前置，结束后version8且计划说明保留；不要求expected_version。2.5真实更新/结束两种先后未执行 |
| 09 结束/创建 | 两独立请求/连接真实BEGIN等待，两顺序分别EXISTS→END或END→CREATE；第三连接核对最多一条未结束，不用BUSY替代成功；原NFR-2三类30轮另已实跑 |
| 10 回滚/BUSY | 写后故障、CHECK拒绝、真实锁超时；原整行回滚，BUSY503且未写；最外层显式SQL COMMIT/ROLLBACK、teardown关闭，数据层不提前提交 |
| 11 原ID未知核对 | 普通已提交/未提交、GET失败保留未知、错误ID/缺终态不采信、不重放的既有模型和真实丢响应Edge通过；**目标往返后晚异常丢原ID核对入口，R24-01未符合** |
| 12 真实身份维护 | 本轮实际执行test_actual_terminal_reapplication_profile_email_reset_new_and_restart：真实self R+未结束N→撤销→重申/拒绝/补正/重审→关联核对→Mock换邮箱→找回→新登录→新建→旧R重复→同库重启；第三连接逐字段保持。不是fixture代替身份业务；未来管理关闭/服务器/角色链未通过 |
| 13 可操作性 | 普通弹窗/焦点/提交中/权限拒绝/长名转义/三窗口在两模式Edge通过，敏感响应no-store、持久存储检查；**R24-01使当前操作不可恢复，故本项不能整体判通过** |
| 14 小流程/持久化 | 两模式管理员真实新增→两成员创建→第三人查看→取消/结束→新建→旧请求→重启，各7条登记（4 self+3未结束）、归属/外键/head核对通过。独立首评仍需修改；A人工接受未发生，完整使用闭环及效果评价尚未完成 |

E1-R1/R2当前self终态与真实身份维护分支有本轮运行证据；E1-R3新接口后端边界通过，但当前前端晚异常恢复缺陷未关闭；E1-R4及其他未来业务不提前通过。

## Git六项、D22-01与后续义务

**D22-01保持medium/defer（既有），不默认通过、不关闭。** 直接阅读`backend/tests/test_git_checkout.py`确认六个参数化检查会调用临时仓库git add/checkout-index，本任务禁止暂存，因此整模块未执行。固定`0006_probe.sql`（第49/151行）与已有0006_servers重号，`backend/app/data/migrations.py:19`起要求0001连续编号，未来迁移探针仍需适配。该文件与基线同字节，本故事无新迁移或Git过滤变化；15项保护文件和8旧SQL原字节一致，降低本次新增漂移疑虑，**不能证明真实索引检出路径通过**。本次未执行该探针失败，也未修复原债务；以后须有明确隔离暂存授权再适配并实测六项。[原债务](../../2.2/round-01/report.md)、[延后接续](../../../../_bmad-output/implementation-artifacts/deferred-work.md)。原历史迁移相关测试未排除，包含在658内。

本轮没有重跑原2.3完整共享浏览器脚本、原2.2完整创建浏览器脚本或本人环境八命令预检；读取并核对其开发交付指纹/原结果，可作为同字节辅助证据，**不冒称本轮新执行**。本轮658项适用后端回归及2.4两模式浏览器覆盖当前受影响主链；后续修复按真实影响决定复用/补跑范围。

未执行且不能自动关闭：2.5真实更新→结束和结束→更新；2.6服务器修正联动；2.7真实停用/管理关闭及已self保持；2.8启用不恢复和完整业务恢复；史诗3真实任命/降级/交接；最终全系统FR/NFR合并、A人工检查/明确接受、教师验收与真实外部价值。普通admin、server_disabled、旧计划版本只为注明的合法测试前置，不冒充未来真实业务。

R1—R3在sprint-status仍in-progress。人工指南三项一批、隔离版本/启停及独立聊天交接已可核对，但效果需A在2.4正式接受后的完整使用闭环及第二轮回顾实际评价，本轮不代填、不提前关闭。

实验A观察仍至`2026-12-07T19:56:03+08:00`。R24-01为尚未接受的2.4新功能问题，属于本故事接受前待修，不计实验已接受故事done后返工；当前没有由此证实1.7/2.1的相关原缺陷。若后续修复证实影响已接受实验故事，按原口径追踪实际发现/修复/复验；不预填最终0、不结算最终次数、不重做X/Y或改原首评。DEV24-01—03/TEST24-01/TOOL24-01及所有开发失败历史保持原件。

## 交回与分流

0项decision-needed，1项patch（R24-01仅行动项），1项既有defer（D22-01），0项关闭或修复。结果已写故事未冻结的Review Findings，状态按A要求保持review/in-review；没有修改正式epics/规则/验收/开发失败封存。请将本报告交回同一项目目录的原2.4开发聊天，先顺序处理R24-01、补证据并安排独立复验，再决定本人检查。评审者若后来参与产品修复，须披露参与关系，不能再自称未参与修复的独立关闭。

### Rejected

无另行提交后驳回的发现；没有为达到数量下限制造问题。未把原ID终结不要求旧version、锁内授权后的数据层写入条件、明确保留的未来联动或D22-01误报成本故事新产品缺陷。

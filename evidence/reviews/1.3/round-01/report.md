# 故事1.3独立代码评审 · round-01

**结论：需修改。确认1项P2，未修复、未关闭。首轮不通过。** 后端221项、前端64项、构建及已有浏览器回归通过，但新增独立反例显示P04把旧成功提示与当前资格结果同时展示。通过的既有测试不能抵消该反例。

2026-11-23，Asia/Shanghai。使用已安装的 `bmad-code-review`，按本次请求及根规则顺序审阅，无子agent。此聊天与开发聊天不同；会话ID、观测时刻及完整基线见 [baseline.json](baseline.json)、[review-session.json](review-session.json)。这是新聊天独立评审，不将开发自检改称本轮评审。

## 基线、输入与规则

- 实际目录：`D:\UserData\Documents\ChatGPT\软件工程项目`；分支 `main`；完整HEAD及基线均为 `49c0d668d1ad6ad13bc99ae3f665d8616e708598`。代码在原工作区未提交，索引为空；本轮未暂存、提交或推送。
- 起始246个改动文件逐项与delivery-01清单/大小/SHA-256相符，包含未跟踪源码；没有遗漏的当期工作区改动。25个源码文件的补丁为 **+1137/-25**，6个说明/追踪文件为 **+118/-12**。从基线逐段重建两份补丁并与实际文件比较，全部一致；严格原字节指纹另存，不将文本换行比较当原字节比较。见 [input-verification.json](input-verification.json)。
- 完整读取根AGENTS和规则主文；依据正式epics的故事1.3全部11项AC、依赖和边界，并核对最新PRD/M1、架构主文、technical-contract、verification-plan、local-runbook、正式DESIGN/EXPERIENCE的P04/P05及身份/失败流程、冲刺/准备/原生状态、metrics协议、README、1.1/1.2收口及1.2时序修复。执行规格只作索引，不替代正式AC。交付报告、自检、当期文档差异和失败/重测记录均作为待验证叙述。
- 未发现需要先改变批准标准才能审阅的业务/架构冲突。规划文档中较早的“尚未实现”及规则主文2026-11-22的阶段总述是历史时点；D-141/142及当前跟踪明确1.1/1.2已接受、1.3送review，不据旧总述推定当前未交付，也不将送review当接受。
- 0001/0002、根规则、SQL LF属性、两份依赖锁、注册输入/IDNA及 `auth.js/api.js` 等11项保护文件与基线原字节一致；0003同样是LF。申请仅增加当前申请及最小verified_profiles，无服务器/登记/head或产品测试/自批准入口。
- 技能默认的并行、最低问题数、修复菜单、自动状态迁移由本次明确请求覆盖；本轮采用顺序的代码/边界/证据/AC核查。原生规格仍in-review、冲刺仍review，不改人工结论，不进入T-02/1.4或其他故事。

## 成立问题：S13-REVIEW-001 · P2

**同页读到已通过及有效资格后，仍显示“待管理员人工核对；尚未授予成员资格”。**

**位置：** `frontend/src/membership.js:49—54`。`load()`接收并采用最新结果后，仅在普通读取中清理error/fields；同一账号的 `state.notice` 没有失效处理。此前 `submit()` 在第92行设置的pending成功提示持续保留，`MembershipView.vue:44`始终渲染该notice。

**可达触发与本轮实证：**

1. 在test临时库/MockSMTP worker中通过真实注册/登录和P04 POST保存本人首次申请，得到pending/version=1；页面出现“本人申请已保存，待管理员人工核对；尚未授予成员资格。”。
2. 页面保持挂载。独立连接在一个事务中准备合法的本人approved/active/member及对应profile结果，补齐reviewer/reviewed_at，版本递增至2；第三连接核对。此步骤只构造AC允许的申请人分支，不是实现或执行1.4审核。
3. 在实际Edge触发App已注册的focus生命周期事件。当前身份及申请均重新GET核实；数据库与API返回active/approved，P04标题显示“当前成员资格有效”，结果显示“通过”，顶部却仍显示“尚未授予成员资格”。

**实际影响：** 同一页面对当前资格和下一步给出矛盾结论，已获有效资格的人仍被告知等待核对、尚未获资格。后端权限并未因此越权；这是当前状态反馈错误，不能以页面其他位置正确或尚未交付管理员网页消除。AC-03/10明确要求现有合法结果分支当期可独立验证。

**依据：** AC-1.3-03（申请与当前资格分别、准确展示）、AC-1.3-10（只显示当前内容和适用下一步）；EXPERIENCE的Voice and Tone、State Patterns及F1结果；PC-13的前端反馈与落库结果对应。没有证据认定AD架构偏离，也不重复归为PC-08旧响应问题：身份核实和新响应有效，残留的是本地旧notice。

**最小建议：** 在采用新的本人申请快照时，使与旧版本/旧状态绑定的成功notice失效，或依据新状态重新生成反馈；保留确定拒绝所需的字段错误和普通输入、未知提交的GET核对及旧响应保护。增加“同一组件首次提交pending→合法approved/active结果→重新读取”的状态转换回归；至少断言不会同时显示“有效”和“尚未授予”。不需要新增审核API或改变AC。

**证据：** [独立探针源码](status_feedback_probe.py)、[浏览器探针正文](status-feedback-probe.mjs)、[实际页面/API结果](status-feedback-runtime/result.json)、[独立连接及第三连接结果](status-feedback-runtime/database-result.json)、[实际截图](status-feedback-runtime/stale-success-notice.png)、[执行日志](status-feedback-probe.log)。探针进程退出0表示成功复现缺陷，**不是产品通过**。

状态为 **open**；分桶patch只表示建议可直接处理，本轮没有修复授权、没有修复或复验关闭。

## 独立运行与环境

真实版本：Python3.14.5、SQLite3.50.4、Flask3.1.3、Werkzeug3.1.8、Flask-WTF1.3.0、Waitress3.0.2、pytest9.2.0、email-validator2.3.0、Node24.16.0、npm11.13.0、uv0.13.9；Edge158.0.4370.33。前端按锁使用Vue3.5.46/Router4.6.4/Vite8.3.8/plugin-vue6.0.7。完整环境与锁摘要见 [checks.json](checks.json)；最终检查另核对实际安装版本。

| 本轮执行 | 结果与原始输出 |
| --- | --- |
| `uv run --frozen python .../run_checks.py`顺序调用后端、前端、构建 | 后端221通过、0跳过；前端64通过、0失败/跳过；构建成功。[backend.log](backend.log)、[frontend.log](frontend.log)、[build.log](build.log) |
| `verify_membership_runtime.py --output .../membership-runtime` | Waitress完整申请人分支与Vite首次申请路径通过；真实注册/登录/POST/刷新/重登，合法结果fixture、隐私、未知后GET核对、失败恢复、晚响应；[运行结果](membership-runtime/runtime-results.json)及其Waitress/Vite结果 |
| 实际Edge窗口/键盘/长文本 | 1280×720、1440×900、640×720，deviceScaleFactor=1，无整页横向溢出，输入高46px，长原因632字符；Tab/Enter/字段焦点及转义通过。实际查看1280和640补正截图、P2反例截图；不等同A人工操作。 |
| `verify_auth_context_return.py --output .../auth-context-runtime` | Waitress/Vite各5个准确POST之后context在途场景通过；包括未知登录/退出、补读失败、再次挂起；GET恢复、不重放密码/POST、核实前遮挡。[Waitress](auth-context-runtime/waitress/result.json)、[Vite](auth-context-runtime/vite/result.json) |
| `verify_registration_runtime.py --output .../registration-runtime` | 原两步/键盘/丢响应核对、两账号、Vite、重启持久及第三连接通过；[实际结果](registration-runtime/runtime-results.json)。IDNA回归包含于本轮221/64，原输入模块未改。 |
| 本轮另写 `backend_probes.py` | 真实请求已进入BEGIN IMMEDIATE等待后，独立连接推进申请version，旧expected_version=3请求返回409 APPLICATION_VERSION_CONFLICT；另一合法approved/active/admin/profile前置返回403 MEMBERSHIP_ACTIVE。第三连接确认新版本/原因或admin均未被旧请求覆盖。[请求/库结果](backend-probes.json) |
| 原并发/故障请求重跑 | 双首次/双补正分别200/409、独立连接屏障与第三连接；等待auth_version变化/关联被占用拒绝，busy503，中段异常回滚并保留旧原因。详细原始输出在本轮backend.log，不把这些申请竞争当NFR-2。 |
| 新P2独立Edge反例 | 已复现，产品该场景未通过；与上表既有回归通过分开记录。 |

运行工具中的 `independent_review:false` 或旧故事文字是复用工具的静态自检标签，原件保留；本轮执行归属、代码状态和结论以本报告、baseline、review-session为准，未改写工具原输出冒充它自身能认证独立评审。

所有新运行均是临时文件库/MockSMTP；未使用个人数据库、未真实发信。随机1.3工具口令只在被忽略.analysis本机文件和进程内存中传递，不写本轮证据。派生CDP helper同样留.analysis，证据只存自身探针正文及来源指纹。没有新增源码快照、ZIP或递归封存历史证据。

本轮收尾工具有1个机械检查失败：`finalize_review.py`在生成final-checks/files之前验证其链接，误判两个待生成文件缺失。首次控制台错误原文保存为 [finalize-first-failure.txt](finalize-first-failure.txt)，首次工具原字节保存为 [finalize-first-source.py.txt](finalize-first-source.py.txt)，同原脚本复现日志另存 [finalize-first-reproduction.log](finalize-first-reproduction.log)。只调整评审工具检查时序，生成后再完整检查；重测见final-checks。此为S13-REVIEW-TOOL-001，不是第二个产品缺陷、PC/ADR事件或done后返工，不重跑无关产品测试。

## 逐AC核对

| 正式AC | 本轮结论及证据边界 |
| --- | --- |
| 01 首次/持久 | 通过当期自动检查：只写会话本人唯一pending，原ID/邮箱/none/member保持；刷新/退出重登可读，profile不写。 |
| 02 输入/现实核对 | 通过当期检查：空/纯空白前后端拒绝；平台trim、保留内部字符/大小写，长文本/参数化SQL；普通输入保留和现实核对提示。不新增业务长度/额外资料。 |
| 03 当前资格/申请分开 | API及合法状态读取通过，历史approved不推导active、P05摘要当前；但同页新结果与旧成功提示矛盾，**S13-REVIEW-001需修改**。 |
| 04 原因/补正 | 同原账号/唯一申请更新、版本/提交时间/清旧审核字段通过；失败完整回滚保留旧原因，独立会话原因不串号。真实管理员拒绝及重审未执行。 |
| 05 原账号重申 | revoked合法fixture下原账号/profile/资格保持，真实申请POST变pending、非恢复权限；不创建登记表。真实撤销/登记联动待原故事。 |
| 06 平台关联 | 他人已核对占用拒绝且无占用者数据；本人原关联允许；两份同键pending草稿不预占profile；平台键独立唯一。未来审核再查重待1.4。 |
| 07 本人授权/隐私 | 当前会话对象、额外ID/邮箱/审核/资格/角色字段、GET目标参数/对象路径、未登录/旧Cookie/CSRF及他人原因检查通过；bootstrap不开放共享/管理。不是完整NFR-1矩阵。 |
| 08 并发/旧版本 | 双首次/双补正、等待取锁后身份/资格/关联及本轮额外申请版本变化均实际拒绝旧请求并第三连接核对。不把fixture当真实审核竞争。 |
| 09 原子/失败/不明 | 申请内容/版本/时刻共同提交或回滚，busy/冲突/校验区分，未知只GET核对、无POST重放；GET不写业务数据；故障保留原因/profile/账号。 |
| 10 同页/可操作性 | 既有视觉/三窗口/键盘/长文本/no-store/无持久敏感存储/错误恢复/旧响应检查通过；**同一P2使“只显示当前内容和适用下一步”未满足**，不重复计问题。 |
| 11 独立证据 | 两独立账号及合法结果fixture、请求/连接/源码和锁/Edge证据具备；独立评审真实执行并发现缺陷，不能因此称11项全部通过；人工接受仍未发生。 |

## 不成立的疑点与排除依据

以下是本轮逐项核查后排除的候选判断，不是额外缺陷数：

- **“申请成功会写profile或自授active/admin”不成立。** 服务写路径仅调用membership数据层save；accounts/profile读前后值及数据库测试一致，bootstrap权限仍关闭；伪造字段被拒绝。
- **“等待锁后沿用旧资格/申请版本/关联”不成立。** 当前账号、申请及占用查询均在BEGIN IMMEDIATE之后；已有独立连接测试及本轮额外version/完整active-admin前置得到403/409，第三连接新数据保持。
- **“补正响应丢失会重放POST或把历史approved当active”不成立。** 真实Edge丢响应后POST一次，手动GET核对；revoked+approved明确无有效资格、重申后仍revoked。新P2是旧notice残留，不能据此升级成授权泄露。
- **“切回或退出后旧申请响应会回填”不成立。** Membership的sequence/owner与共用API身份代次共同拦截；原及本轮Edge退出后释放旧响应均无回填，1.2精确context修复两路径保持。
- **“本轮说明中的无head/未完成规划与bootstrap申请互相冲突”不成立。** R§3与正式故事明确本人申请可在bootstrap独立验证；正常模式head检查未移除，未以fixture代作T-02。

## 记录、未执行项与交接

本轮只在原生执行记录追加未解决评审项，并按metrics-protocol同步真实会话/问题/观测记录。**独立缺陷1个；PC计数1个(event_id=S13-REVIEW-001, PC-13)；已审适用范围内ADR冲突0。** 不与普通缺陷数相加，不重复计算AC-03/10；原开发自检“读取失败旧error”和“换账号空卡片”保持其自检历史，新事件是已成功提交后的旧notice跨状态残留。未测的消息数、个人分钟、外部等待、accepted_at及done后返工保持空缺。

尚未执行：A本故事人工验收/明确接受、真实1.4跨角色审核及1.6撤销联动、T-02、E1-R1—R4后续实体/角色回归、完整NFR-1矩阵；NFR-2不适用于本故事。没有真实管理员参与、完整F1或全系统通过结论。

结论交接：修复上述P2后，沿S13-REVIEW-001复验，不新建同一事件、不把修复后通过改成首轮通过。当前仍review/in-review；本次评审没有修改产品源码、原批准规则或人工记录，没有开始任何下一故事。最终原字节不变核对、授权记录变更范围及本轮文件指纹见 [final-checks.json](final-checks.json)、[files.json](files.json)。

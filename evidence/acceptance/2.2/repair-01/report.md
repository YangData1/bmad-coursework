# 故事2.2首轮评审修复：开发自检后待原评审复验

本轮只按原报告的实际编号 **R22-01、R22-02** 修复，两项开发自检已通过，**未自行关闭评审发现**。首轮独立评审结论仍为[需修改](../../../reviews/2.2/round-01/report.md)，报告、复现、失败和诊断原件全部保留。故事原生review、规格in-review不变，未标done、未填写A人工验收，累计接受仍十条68点。

本轮首次工具时钟观测为2026-12-01T17:36:14+08:00，修复自检交付前工具观测17:45:42（北京时间），均不是消息精确时间或工时。真实HEAD仍为`cd620e756c4252d56ad210e646dbf7bedfcd3fec`，分支main；是在上一轮未提交工作区继续修复，不将该HEAD冒称本次修前源码。修前完整源码/构建/原证据指纹及索引摘要见[preflight.json](preflight.json)，修后见[delivery/manifest.json](delivery/manifest.json)。

已完整读取根AGENTS、project-context及首轮报告，按来源重核正式2.2、AC-01/10/13/14/15、技术契约当前授权/旧页/事务、UX提醒/焦点和公共测试隔离；继续采用本故事已加载的bmad-build顺序修复分支。本轮没有新意图缺口，不改变批准范围或冻结规格，不再次索要已明确获得的修复授权。按A要求不启动子agent、不代做独立复验，不执行技能默认done/Git提交。

## 先复现，再修复

| 编号 | 本轮修前实际执行与失败证据 | 修复及自检状态 |
| --- | --- | --- |
| R22-01 | 新增有效恢复测试，以真实createAuth及与ServerDetailView相同的同步watch复现：最新focus核实先完成，旧核实过时后返回false，详情停idle。`node --test frontend/tests/usage-identity-overlap.test.js`退出1，断言`idle !== error`，见[模型修前失败](r22-01-model-before.log)。另在全新虚构库/Edge158.0.4370.45复现：两个context完成、身份有效、显示加载，无表单/重试，刷新恢复、数据库前后相同；见[本轮浏览器记录](r22-01-browser-before/edge/result.json)和[截图](r22-01-browser-before/edge/identity-overlap-stuck.png)。复现脚本退出0仅表示缺陷复现成功，不是产品通过。 | 模型读取包装finally仅在“当前操作、当前目标、未dispose、内容仍idle/loading”时转明确error并提供现有重试按钮；旧结果仍不采信。已开发修复，待原评审复验。 |
| R22-02 | 原样执行`uv run --frozen python scripts/verify_usage_registration_runtime.py --output evidence/acceptance/2.2/repair-01/r22-02-before`，demo新密码重新登录处再次退出1，`Tab应到密码`，弹窗/提醒确认尚在途。见[原命令失败](r22-02-before.log)、[具体栈](r22-02-before/demo/edge.log)、[截图](r22-02-before/demo/edge/failure.png)。development及两模式重启在这次运行未执行。 | Edge脚本点击提醒确认后，同时等待`dialog[open]`消失、identifier存在及fieldset可操作，再调用原登录函数。没有加长sleep、跳过Tab断言或直接写Cookie。已开发修复，待原评审复验。 |

本轮仅四个源码/测试/工具路径有相对上一交付的增量：`frontend/src/usage-registrations.js`、新增`frontend/tests/usage-identity-overlap.test.js`、`scripts/verify_usage_registration_edge.mjs`、`scripts/usage_registration_edge_helpers.mjs`。没有改变后端、迁移、授权/身份客户端、共用LoginView或日期/唯一规则。原ServerDetailView已有error重试结构，直接复用，未造另一套页面/状态。

## R22-01的恢复和保护

过时核实或读取结束后，当前详情明确提示“本次读取已被新的身份核实打断，请重试核对已保存结果”，创建保持禁止；用户可以重试GET，核实后显示本人原结果。若最新核实仍在途，页面仍由当前身份状态隐藏敏感区域；失权、SESSION_RESET、网络核实失败的原提醒/拒绝分支保持，不能把error状态当新授权。

finally检查操作编号、目标和dispose，不覆盖后来新操作，也不恢复旧账号/旧目标结果。该恢复不自动请求登记POST；保存前的读取被打断时不提交，保存后未知结果沿原GET核对。没有自动重放、覆盖胜者或通过忽略过时响应来强行“成功”。

新增七项模型回归均实际通过：最新核实先完成后旧核实完成时明确重试；旧核实先完成而最新仍在途时保持隐藏、最新完成可恢复；最新结果分别为网络失败、撤销、密码重置、另一账号时旧active不回填；保存前核实被取代时不发送/重放POST。保留真实createAuth分步清理/恢复及组件watch交互，不以永远返回true的假身份替代。

实际Edge两模式均以真实fetch响应闸门重现focus及pageshow交错，先核对error/重试存在、无旧登记/表单、登记POST数为零，再键盘重试并核对原ID。见[demo结果](runtime-after-03/demo/edge/result.json)、[development结果](runtime-after-03/development/edge/result.json)及[重试页截图](runtime-after-03/demo/edge/overlap-retry-focus.png)。

## R22-02的状态同步与补测历史

原脚本只等待键盘事件派发，不能代表closeNotice异步清理旧Cookie完成。现在按可观察页面条件等待；补测在真实`/api/auth/logout`响应上加闸门，确认响应未释放时fieldset仍禁用、不提前开始新登录；释放后等待弹窗关闭/表单可用，再执行原键盘登录/原ID回读。没有固定sleep或盲目增加重试次数。

补测过程中新增的两个失败均保留，未当成通过：

- [runtime-after-01](runtime-after-01.log)：补测误假设“响应在途时提醒弹窗一直打开”。实际LoginView会先清提醒，但fieldset仍禁用；改成检查真实可操作状态，继续保留“弹窗关闭且表单可用”的完成条件，不修改产品行为或放宽登录断言。
- [runtime-after-02](runtime-after-02.log)：demo和其重启通过，development在rejected/P08导航后白屏超时，原[日志](runtime-after-02/development/edge.log)/[截图](runtime-after-02/development/edge/restricted/failure-restricted.png)保留；当轮development后段/重启未执行，不算通过。该白屏的底层原因未得到独立确定，未伪造产品权限问题。检查发现原导航助手仅等Page.navigate返回，会容许上一页的拒绝文字满足下一页断言；因此新增旧文档marker失效、新文档complete及SPA标题存在的等待，防止旧文档假满足。导航错误原样抛出，没有忽略拒绝或加长等待上限。

最终[原入口runtime-after-03](runtime-after-03.log)退出0，demo构建同源和development代理各自完整执行全部原断言、新增交错/提醒响应闸门以及重启后真实Edge读回。`Page.navigate`就绪修正属于本故事验证驱动时序修复，未改产品流程。完整结果由[results.json](runtime-after-03/results.json)及各模式edge/result.json、edge/restart.json共同支持，不用早期开发或评审诊断副本通过冒充本轮原工具通过。

## 实际验证与影响范围

| 本轮执行 | 结果及证据 |
| --- | --- |
| `npm.cmd --prefix frontend test` | 321 passed，含原前序/登记314及新增7，0 skipped；[日志](frontend-after-01.log)。旧响应、未知结果核对、目标/账号切换和前序身份/资格/资料客户端继续通过。 |
| `npm.cmd --prefix frontend run build` | exit0，[日志](build-after-01.log)；源码/构建指纹在新交付单列。 |
| `uv run --frozen python -m pytest backend/tests/test_usage_registrations_continuity.py backend/tests/test_auth.py backend/tests/test_membership_revocation.py backend/tests/test_member_profile.py backend/tests/test_email_change.py backend/tests/test_password_reset.py -q -s` | 172 passed，公共隔离无个人文件/库/网络阻断尝试；[日志](backend-predecessor-regression.log)。实际原登记→撤销/登录/重申拒绝/找回不恢复/补正重审，member/head原登记→关联核对/换邮箱/改密/旧Cookie/双入口/重启保持均重跑。 |
| 原两模式运行入口，输出`runtime-after-03` | 两模式及各自重启通过，实际稳定Edge158.0.4370.45，1280×720/100%、1440/900/640、两种预计、真实到时、未知只POST一次、身份/目标/旧页/后退及每模式49项NFR-1继续执行。新增focus/pageshow的POST计数为零，原记录保持；无真实SMTP。 |
| `git_filter_supplement.py` | 六个无索引过滤补验场景通过；[日志](git-filter-supplement.log)/[结果](git-filter-supplement.json)。不是原六项测试通过，详见下节。 |
| 人工隔离环境prepare/start/status/stop/start/stop/status | 全部exit0；日志位于本目录`manual-*.log`。最终源码/迁移/dist逐文件一致，副本无使用登记，最终process=null；仅环境预检，A本人操作仍空。 |

本次只改前端读取终态和验证驱动，后端/app、迁移、后台测试和依赖与修前逐字节一致，故复用首评[599项后端回归](../../../reviews/2.2/round-01/session-02/backend-regression.log)、开发/独立各一次30轮并发、原迁移/回滚/数据库边界证据，不机械重跑未受影响的NFR-2，不把两份30轮相加。172项为本次前序影响复验，不写成本次599项全量执行。复用范围及当前同字节核对见修后manifest和preflight；若复验再改创建/约束/后端或发现疑虑，应按影响重新验证。

## Git六项原测试、替代补验和剩余缺口

原`backend/tests/test_git_checkout.py`六项本次仍**未执行**：3个autocrlf真实索引检出参数、无保护负对照、输入CRLF/实际变化拒绝及未来CRLF迁移升级。它会在临时仓库git add/checkout-index，仍不在本次不暂存边界内，未写入通过数量。

已完整核对原评审无索引脚本和六场景结果；原0001—0008、gitattributes及相关后端校验/启动源码与评审时一致。本轮又以相同脚本（只改ROOT层级和新输出目录，原评审文件未修改）实际执行hash-object clean及cat-file --filters smudge：autocrlf true/input/false有保护时原摘要保持、无保护CRLF摘要不匹配被拒绝、输入CRLF归一化及真实内容变化在validate/upgrade/启动被拒绝、动态0009未来脚本升级及v8备份。每场景证明临时对象仓库没有index，主项目索引前后摘要一致。

这证明当前SQL的Git过滤/摘要机制，不能等同原checkout-index六项。**D22-01**保持原评审的基线既有测试债务：固定0006_probe与0006_servers重号，原文件未修；以后在明确允许临时仓库暂存的范围适配探针编号并执行真实索引检出。剩余缺口为原索引/checkout-index路径未重跑，不是“原六项已有补验就算通过”，也不自行关闭D22-01。

## 保留、状态和交接

修前/修后失败、原交付282项证据及整个首轮评审树均在preflight按原始字节登记；最终采集再次逐文件复核，不改首轮“需修改”、不覆盖原delivery、不递归ZIP或复制旧源码树。新交付给出累计[完整source.patch](delivery/source.patch)、[documents.patch](delivery/documents.patch)、相对真实修前工作区的[repair.patch](delivery/repair.patch)、新增文件完整内容和当前源码/构建SHA-256，支持原评审独立核对。

R1的人工指南原十五项内容可沿用；R2因本次构建变化须用本轮已预检的新虚构副本，不能沿用旧运行副本指纹。A尚未人工操作，不要求无故“重做已验收批次”；复验通过后另按每批三项指南开始。R3本次交回**原评审聊天**，不另开新评审、不由参与修复的本聊天关闭；[准确复验请求](recheck-request.md)给目录/文件/用例和返回位置。三条行动保持in-progress，实际效果仍待A反馈。

未来2.3共享、真实self/server_disabled终态/更新结束/停用启用/角色联合回归仍待对应故事；不提前开发或降低当前AC。没有个人库/个人凭据读取、真实邮件、AutoDL、子agent或Git暂存提交推送。实验A观察继续至2026-12-07T19:56:03+08:00，未结算；本次修复属于尚在review的2.2，不记为实验故事done后返工，不改写实验历史。

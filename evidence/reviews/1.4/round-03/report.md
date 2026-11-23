# 故事1.4第三轮独立复验

**结论：通过。S14-REVIEW-004独立复验关闭，未发现新增产品问题；原001—003关闭保持。** 这只是本次修复及相关回归的技术复验通过。规格仍in-review、原生故事仍review，A本人检查/最终接受空，累计已验收23点，不计本故事8点。

原评审聊天`01a20805-5805-7dd1-887d-633c743a0bb4`顺序复验，无子agent。本轮首次可靠落盘观测为2026-11-24T00:10:06.729673+08:00，本次记录为2026-11-24T00:16:28.629901+08:00（Asia/Shanghai），不是个人工时、用户点击或准确聊天起止。首轮和第二轮“需修改”、原报告/问题/反例全部保持原字节，未倒改首次通过率。

## 输入和修复范围

已读取最新[复验请求](../fix-002/recheck-request-02.md)、[最终修复报告](../fix-002/report-02.md)、fix-only-02、完整source.patch、当前源码/新增测试及Edge探针；重读根AGENTS和完整项目规则主文，沿正式1.4/AC07—11、授权/版本契约与EXPERIENCE普通输入/身份/失败规则核对。前两轮已载入的正式契约仍适用，规则的历史进度按当前跟踪接续。

真实HEAD/main和本地origin/main均为`289a9a443a31e95a308a2eacaad70b3f2e02b939`，1.4及修复仍是完整未提交工作区，索引空。最新`fix-002/delivery-02/manifest.json` SHA-256为`a3e4341f1c2b39ce2d6098a92e353867ddba9f4978fd591a65437b8e90fba194`。962条输入/派生文件的原字节大小/SHA-256全部匹配，无额外或缺失修改；前两轮清单内274条文件匹配，round-02 manifest自身另核。完整补丁（含未跟踪）和本次增量均独立在临时目录重放一致，原字节核验与CRLF/LF规范化后的重放比较分开记录，见[input-audit.json](input-audit.json)。

与round-02相比已有源码仅`membership-review.js`、恢复测试和差异采集工具变化，另有4份fix-002探针新增；产品只改审核草稿状态模块。当前采用账号ID+申请version+当时资格绑定，目标快照经adoptTarget统一检查，select/load读到新版本或已处理状态先清旧决定/原因/字段；retry清旧草稿后重新采纳当前pending快照，使重新填写的新决定仍可提交。submit再次检查绑定，成功后展示真实已保存结果。

后端、auth.js、导航修复、迁移0001—0004/SQL LF、锁及规则保持。本轮没有修改产品/产品测试/开发工具；仅新增评审证据并更新当前记录文档/CSV。

## 004原触发与新增边界

| 独立复验路径 | 预期与本轮实际 | 证据 |
| --- | --- | --- |
| 原004列表重选 | 原API注册/登录/申请及T-02真实CLI→v1填写未通过→真实SQLite写锁503→GET重核恢复同版本草稿/列表→另一合法管理会话拒绝v2→本人P04读原因并补正pending v3→原页同账号列表重选。两模式均清空决定、不显示旧原因，并提示版本已变/重新核对 | [demo逐请求](selection-01/demo/edge/result.json)、[Vite逐请求](selection-01/development/edge/result.json)、[截图](selection-01/demo/edge/new-version-draft-cleared.png) |
| 新版空决定与重新填写 | 清空后点击保存仅字段提示，审核POST仍1次（原503），没有自动重放。重新选择未通过/填写新原因后手动保存，实际第2次POST带expected_version=3及新原因，返回200，落库rejected v4 | [空决定截图](selection-01/demo/edge/new-version-requires-new-decision.png)、[保存截图](selection-01/demo/edge/new-decision-saved-as-v4.png)、[第三连接](selection-01/results.json) |
| retry先读新版 | 确定503后先由另一会话拒绝/本人补正到v3，再通过主动核对入口读取新版；旧草稿清空，空决定无POST，新填写可正常提交v3→v4。开发117/1遗漏的绑定静默拦截不再出现 | [demo](retry-boundary-01/demo/edge/result.json)、[Vite](retry-boundary-01/development/edge/result.json)、[第三连接](retry-boundary-01/results.json) |
| 同版本输入保留 | 原恢复后再次select同版本保留完整未保存原因，只1次POST；5组原独立响应式模型（3类确定拒绝及retry/select新版对照）全部通过 | selection两模式sameVersion字段；[独立模型](independent-state-result.json) |
| 同根因入口/晚响应 | 118项全量测试覆盖普通编辑/503恢复后select和load读新版、同账号已处理、同版本状态/资格变化、详情读失败后换入口、同账号旧响应晚到、新版重新填写与提交；均通过 | [frontend.log](frontend.log) |

列表与retry两条Edge路径各使用3个独立浏览器配置、两个正常模式。只有真实SQLite锁超时是故障前置；拒绝/本人补正/重新选择/保存均走真实业务，不使用状态fixture或模拟BUSY响应替代004。第三连接确认新原因而非旧原因持久保存，账号资格仍none，profile/head及其他账号保持。稳定Edge158.0.4370.33，1280×720/100%；正常runtime另实跑1440/640窗口、键盘及长文本。

004按同一event+PC13关闭，不新增或扣减历史PC计数；该事件的首个发现/原反例保持在round-02。结构化决定见[finding-resolution.json](finding-resolution.json)。本轮没有待修复产品问题或未经验证强列的问题。

## 原关闭条件与正常回归

原001同版本确定失败恢复/尚未保存提示、002非busy临时空账号无未处理Promise异常、003 P09/P10管理导航，均在本轮两模式实跑通过。两模式unhandled数组为空，管理导航恰为“管理”；真正生命周期暂停清草稿、失权清管理内容并原Cookie403、版本/状态改变不套旧决定仍符合。正向普通admin/降级仅沿用明确隔离fixture，不冒充真实任免业务。见[原保护汇总](original-fix-01/results.json)、[demo](original-fix-01/demo/edge/result.json)、[Vite](original-fix-01/development/edge/result.json)。

正常runtime两模式再次完整执行原API虚构前置→停止bootstrap→真实交互CLI→真实通过/拒绝→本人原因/原会话P04/P05→补正重审→未知提交先核对三对象/一次POST→旧响应/身份提醒/退出后退→重启持久保持。原pending旧提示清理、当前资格与申请结果区分、键盘/三种窗口、长文本保持。见[runtime汇总](runtime-01/results.json)、[demo](runtime-01/demo/edge/results.json)、[Vite](runtime-01/development/edge/results.json)。未用空共享入口证明全系统NFR。

## 实际命令与未执行范围

- `npm.cmd --prefix frontend test`：118通过，0失败/跳过，见[日志](frontend.log)。
- `npm.cmd --prefix frontend run build`：成功，见[日志](build.log)。
- `uv run --frozen python evidence/reviews/1.4/round-03/run_selection_fix.py …/selection-01`：两模式原004流程通过。
- `uv run --frozen python evidence/reviews/1.4/round-03/run_selection_boundary.py …/retry-boundary-01`：两模式新版retry重新填写提交通过。
- `node evidence/reviews/1.4/round-02/independent-state-probe.mjs …/independent-state-result.json`：5组本聊天原独立模型通过，原脚本未改。
- `uv run --frozen python scripts/verify_review_fix.py --output …/original-fix-01`及`verify_review_runtime.py --output …/runtime-01`：两模式原保护与正常链路/重启通过。

本轮未重跑全301后端、35项后端审核、IDNA7组、完整旧注册/本人申请/准确登录context专用脚本；这些源码未改，沿round-01/02原独立证据引用，不冒称本轮执行。当前118前端包括相关输入和身份保护，正常runtime包含本次所需真实注册/申请/审核联动；没有把模拟测试或截图当人工验收。

未来1.5/1.6、E1-R1—R4尚未引入的真实撤销/登记/任免交接、完整共享NFR-1正向对照/全入口矩阵、NFR-2三十轮、未来全系统恢复、现实管理员/使用者参与及价值仍待原故事。个人库/秘密配置未读写、真实SMTP 0，全部新写入在被忽略的隔离临时副本/MockSMTP中；随机工具口令只在私有文件/子进程内存，不进证据/Git。

## 证据真实性与记录

本轮新工具没有失败。复验工具另存round-03，Python仅将允许输出边界由fix-002改为round-03，JavaScript探针原字节复制，见[来源及改动指纹](tool-adaptations.json)。固定developer-check-passed/independent_recheck:false标签保留；独立性由原评审聊天、新轮路径、真实执行与指纹证明，不直接采纳开发结论。

开发修前106/7、新增retry边界117/1、系统Python缺依赖及最终冻结标签检查工具错误均在fix-002原件保留；round-01/02失败/反例/问题及关闭历史不覆盖。本轮技术复验通过没有抹去这些历史，也不改首轮/第二轮“需修改”。

规格只勾选004技术关闭并追加本轮入口；README/当前计划/准备与CSV仅按实际记录。原生review/in-review及A人工接受空保持；两个故事聊天不因第三轮复验新增计数，历史PC7/ADR0保持，个人有效分钟/等待/准确消息数及done后返工缺测留空。没有暂存、提交、推送或开始下一故事。当前复验边界/原证据保持和指纹另见final-checks.json/current-manifest.json；manifest不散列自身，无新ZIP/递归补丁包。

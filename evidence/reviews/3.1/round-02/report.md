# 故事3.1 R31-01原评审独立复验：通过，有保留项

2026-12-04，北京时间。本轮由产生round-01首评的原独立评审聊天执行，顺序工作、未启动子agent。**R31-01由open转为closed；新增待修产品问题0项。** 关闭依据为本轮独立读取代码、原字节核对及实际执行，未采用开发自检替代。首轮“需修改”、原open快照及全部失败保持原字节；本报告追加当前复验结论，不回改历史。

技术结论为“通过，有保留项”：Git六项未执行、D22-01与O26-01及未来义务继续。故事原生review、规格in-review、人工0/15、接受空、累计17条128点保持；本报告不表示故事完成或人工接受。没有修改产品、规则、规格或冲刺状态，没有暂存/提交/推送，没有开始3.2。只新增本round-02目录的评审材料及忽略的.analysis隔离运行/缓存。

## R31-01逐项复验与关闭依据

| 要求 | 本轮独立结果及证据 |
| --- | --- |
| 原首评两个复现分支 | 只读运行原round-01/focus_probe.mjs；demo同源、development代理各旧GET/旧任命POST，共4组focus_stolen=false。前后activeElement均为refresh-administration；POST各1次。见[原探针新结果](original-probe/results.json)及两模式edge/results.json。 |
| 旧GET/POST晚成功或失败遇新身份/目标核对 | 两模式各4组，包含focus和pagehide/pageshow，实际新context请求及真实DOM焦点检查；旧响应释放后按钮焦点保持，当前已任命角色保持admin，POST各1次。见[焦点矩阵](focus-matrix/results.json)。 |
| 新读取仍忙碌 | 两个GET分别悬挂；旧GET结束后，新读取仍为加载中、无旧目标回填、当前按钮焦点保持；释放新GET后正常完成。 |
| 后续用户活动 | 实际CDP键盘活动后即使焦点仍在body，当前GET/POST结束也不强移焦点；恢复身份期间有后续活动时，许可读取仍完成，目标可见、焦点保持。指针活动、显式.focus、渲染间隙及卸载另外由本轮前端测试覆盖。 |
| 当前正常与错误反馈 | 实际DOM验证正常选择、任命、弹窗初始焦点、Tab循环、Escape/取消、选择错误、读取恢复、任命409冲突及恢复、身份错误恢复。当前模型返回false的错误仍定位反馈，没有以布尔值一刀切跳过。 |
| 不阻塞新操作/不退化权限和写入 | 模型operation/epoch仍保护目标和busy，焦点辅助只决定收尾定位；原540项全部回归、15项新增测试通过。两模式完整业务矩阵及各自重启通过，原member会话经真实P12任命后仍能实际审核/新增清单，保留本人登记及管理边界；未知原ID核对、不自动POST重放和身份失效清内容保持。 |

**代码判定：**

- `frontend/src/administration.js`在当前请求自身的身份核对成功时记录checkedEpoch，captureOperation闭包核对operation、原账号/目标、当前head权及已核实epoch。外部身份核对、模型新操作或卸载使旧闭包失效。该闭包没有改变任命请求体、D-112目标序号/head版本、目标合并或事务规则。
- 新`frontend/src/action-focus.js`同时核对本次焦点操作、生命周期代次、后续keydown/pointerdown、当前DOM焦点及卸载；在await action和DOM渲染之后重新检查。生命周期/新操作使旧收尾失效，后续用户活动只抑制焦点，不取消许可读取；未以action返回的真假决定是否定位。
- `ManagementAdministratorsView.vue`使用统一焦点收尾；恢复身份的prepareRefresh阶段暂缓自动加载监听，结束后恢复，避免恢复动作被自动load取代。真实DOM检查确认普通恢复能定位、恢复期间用户活动不吞掉许可读取。

原首评要求已满足，R31-01独立关闭。没有观察到必须另列的新产品问题；没有为扩大数量补造问题或把两个复现分支重复计数。

## 实际执行、版本与计数

全部命令根cwd为`D:\UserData\Documents\ChatGPT\软件工程项目`；命令参数、起止工具时刻、退出码、执行前源码指纹和执行后变化清单在同名`*-command.json`。5次命令均退出0，送审文件执行前后无变化。工具墙钟不是A工时。

| 本轮独立执行 | 结果 | 证据 |
| --- | --- | --- |
| 前端全套 | 555通过，0失败/跳过/取消：原540+新增15；不是540+555累加 | [日志](frontend.log)、[命令](frontend-command.json) |
| 构建 | 通过；三份产物与修复送审manifest原字节一致 | [日志](build.log)、[命令](build-command.json)、scope-after.json |
| 未修改的原首评探针 | 两模式4组通过，无抢焦点，真实任命POST各1次 | [结果](original-probe/results.json)、[命令](original-probe-command.json) |
| 扩展实际DOM焦点矩阵 | 两模式各17组，共34组通过 | [结果](focus-matrix/results.json)、[命令](focus-matrix-command.json) |
| 原两模式完整流程及各自重启 | demo、development均通过六组原检查及持久化；新虚构库、真实CLI/API前置/P12任命、原Cookie、第三连接 | [总结果](runtime-01/results.json)、[命令](runtime-command.json)、各模式edge/results.json及restart.json |

原探针4组与34组矩阵存在场景重叠，分别说明复现脚本一致性和扩展覆盖，不把它们叠成38个不同AC。原流程六组也不是新的pytest用例数。

实际稳定Edge为`Edg/158.0.4370.45`，headless/CDP、独立浏览器配置。焦点矩阵1280×720 CSS像素/100%；原完整流程另含1440/900/640宽度、长目标及键盘弹窗。实际读取document.activeElement并核对请求数及目标，不仅比较模型数据；查看了本轮demo final-current-focus截图。机器操作不冒称A本人可见窗口验收或完整无障碍认证。

本轮没有执行后端pytest，也没有重新收集935；后端源码、迁移和测试与首评相同，按影响复用首评独立90及开发原全套/专项证据。历史932+3=935为分批去重口径，最终90及首评90是重跑子集；均不再累加、不写成本轮935全量通过。两模式真实后端联动也不等于执行935个pytest。

## 真实基线、完整差异与保护

完整重读根AGENTS.md和项目规则主文，接续原首评报告/问题/探针、修复请求/report/before-state及完整交付；重新核对正式AC-3.1-13/14/15、UE状态/生命周期/焦点和T当前权限/旧响应契约。继续使用已加载的bmad-code-review评审/triage规则，按用户指令不启动子agent、不执行自动修复或状态转换。

HEAD/基线仍为`158e915b3b7ca58f1384b9f9aef3e52a13867cf2`，main；实现和修复均是未提交工作区。新旧两轮范围核验见[scope-before.json](scope-before.json)、[scope-after.json](scope-after.json)。

- 287份源码/依赖、3份构建、32份完整故事变更、修复8份源码/4份文档、228份fix-001证据全部摘要/大小匹配。
- 修复before-state保护的318份原开发/原首评/规则/锁等文件，以及17份既有排除日志/缓存，原字节保持；冻结规格块摘要一致。没有覆盖原首评或开发失败证据。
- 核对完整故事source.patch（1837行）、documents.patch（247行）以及fix-only.patch（528行）、fix-documents.patch（58行）；全部从真实Git基线或已校验修前源码/文档前缀独立重建，逐字一致、指纹匹配。以首轮完整审阅为基础，逐块比较累计差异：18个源码块与首轮完全相同，另8块变化逐一审阅，包含全部新增全文；完整文档和4份修复文档接续也已核对，没有只看开发报告或修复摘要。
- 产品差异仅action-focus.js新文件及administration.js、角色页面两份修改；新增测试和4个运行/交付脚本在相应8份修复源码中。后端/迁移/原测试、共用auth/API、依赖锁及规则与首评相同。
- Git索引SHA-256仍为`10aa9b0535f950d474c8608992f8e84305cf4bca899677c4cf01b56083a10aef`，暂存路径为空。命令级`git -c core.whitespace=cr-at-eol diff --check`退出0，不修改Git配置；换行警告不代替检出测试。

开发最终frontend-03、build-03、focus-matrix-05的开始指纹与当前送审完全一致；开发runtime-regression-01后只有交付生成器capture_administration_focus_delivery.py变化，产品和运行脚本相同。本轮重新执行构建、焦点矩阵与完整流程，命令前后指纹均一致，不把生成器差异误报产品回归，也不声称所有历史文件完全同版本。

## 历史失败与剩余义务

| 项目 | 本轮处理 |
| --- | --- |
| 首轮需修改及修前失败 | 原首评材料原字节保留；fix-001/before-focus-01四组focus_stolen=true且外层退出1已核对。关闭发生在本轮追加记录，未把原失败改为通过。 |
| 修复中间失败 | focus-matrix-01/02工具失败、03身份恢复反馈焦点失败，以及04中间通过与05最终通过均保留。本轮正常错误恢复与后续活动恢复实际重测通过。 |
| Git六项与D22-01 | 六项继续未执行，内部含临时仓库git add/checkout-index，仍受本任务禁止。D22-01 medium/defer/open；固定0006_probe重号未修，指纹不能代替Git检出/原库启动/未来迁移验证，不放行相关门禁。 |
| O26-01 | open/root-cause-unknown；本轮受控恢复和普通切回通过不说明旧间歇失败原因已找到。保留可用性风险及后续context网络/HTTP/解析、request_id、生命周期时间线取证义务。 |
| 未来联动与最终验证 | 正式降级/角色周期、真实交接/归属周期及E1-R4余段、完整F7和最终全系统FR/NFR按3.2/3.3接续。任命隔离反例不冒称正式降级/交接通过；不开始3.2。 |
| 人工副本与验收 | 未操作旧人工副本或位置文件。其构建仍旧，不能据本报告直接沿旧版本开始人工；需由原开发聊天后续准备/预检新版。人工0/15、接受空，不能标done。 |
| 实际依赖与外部动作 | 未干净重装依赖，未读写个人库/个人凭据，未真实邮件/AutoDL或现实管理员参与。只用新虚构隔离库/MockSMTP，技术证据不等于外部价值。 |
| 实验与改进 | R1—R3保持in-progress；实验A继续观察至北京时间2026-12-07 19:56:03，不提前结算或修改X/Y历史，不补缺测工时。 |

本轮执行未出现新的失败；原首评的错误路径读取/GBK打印失败及修复中间失败仍在原件中，不因本轮通过删除。未修改原findings.json或fix-001的open送审快照；当前关闭状态另记本轮[findings.json](findings.json)。

交回原开发聊天的可转贴摘要见[handoff.md](handoff.md)。原评审独立复验已完成，R31-01关闭；后续新版人工准备与本人验收仍由原开发聊天接续，不自动授予故事接受或下一故事开工。

# 故事2.6 R26-01独立复验：通过，按原编号关闭

2026-12-03，北京时间。本聊天是原首评聊天，未参与R26-01产品修复；接续已安装的`bmad-code-review`，顺序复验、未启动子agent。**R26-01由本轮独立验证关闭，无新增待修产品问题。**首轮“需修改”及原open记录、开发修前失败全部保持原字节；当前关闭决定另存本目录，不回改历史。

本结论限本次焦点修复及相关回归。**O26-01仍open/root-cause-unknown**；Git六项未执行、D22-01 medium/defer/open及未来联动义务保持。人工验收/明确接受未执行，规格仍in-review、原生review，接受量仍14条102点。实验A继续观察至北京时间2026-12-07 19:56:03，不提前结算。

## R26-01关闭依据

| 核对事项 | 独立实际结果与证据 |
| --- | --- |
| 首轮原失败反例 | 按原`focus-editable.mjs`的动作重跑：S原ID 1的真实PATCH响应悬挂→选择可编辑T原ID 2→T名称框输入→释放S。demo/development均保持`active=correction-name`、同一T/草稿/可编辑状态，随后CDP键盘输入落入T名称框。见[demo前后值](original-runtime/demo/edge/result.json)、[development前后值](original-runtime/development/edge/result.json)。 |
| 旧成功/失败、T编辑或新请求忙碌 | 两模式分别执行PATCH/GET×晚成功/晚失败×T可编辑/T新PATCH忙碌8种组合。实际activeElement及focusin记录不变，T ID/草稿/busy保持，旧finally不解除T新busy；T自己的请求完成也不抢用户后来选定的焦点。见[完整28项DOM矩阵](focus-runtime/results.json)，每项前后值在各模式`edge/late-*.json`。 |
| 同目标用户后续活动 | 原DOM矩阵覆盖同目标移焦、切走返回同一ID；本评审另独立补键盘Shift、实际鼠标指针事件、输入、移焦后返回，旧保存完成不移动焦点，focusin为空；可输入场景继续实际输入验证。见[新增两模式12项结果](extra-runtime/results.json)和各模式`edge/same-target-*.json`。 |
| 延迟选择和卸载 | 本评审另验证选择GET悬挂时用户转往新增输入区、SPA卸载后原PATCH仍悬挂；释放旧操作后仍是同一个DOM元素，没有focusin。见各模式`extra-runtime/*/edge/selection-after-activity.json`及`unmount-old-save.json`。 |
| 正常选择/保存/错误恢复 | 当前选择完成进入名称；空白名称定位错误字段并有aria关联/可见外框；Tab到说明、再到保存；正常保存聚焦结果；另一项重名定位名称，纠正后保存聚焦结果。两模式均实际通过，见`focus-runtime/*/edge/result.json`、[错误恢复结果焦点截图](focus-runtime/development/edge/normal-error-recovery-focus.png)。 |
| 放弃草稿及取消 | P11选择另一目标放弃普通草稿后，进入新目标名称，无新增确认弹窗。P07原结束流程实际验证弹窗焦点进入取消、ShiftTab/Tab环回、Escape取消零提交并回`ask-end`、按钮取消零提交、确认后到结果区；两模式及重启通过，见[end-runtime/results.json](end-runtime/results.json)和`end-runtime/*/edge/keyboard-trace.json`。 |

代码复核：`frontend/src/server-correction.js:131`的`captureOperation()`捕获原操作代次、目标和账号，沿原`same()`核对当前归属、管理权限及dispose状态；操作结束不会自行递增代次，正常完成仍有效。切换后再返回同ID也不会重用旧操作权限。`ServersView.vue:22—51`在组件挂载期间捕获keydown/pointerdown/input/focusin；`completeCorrection`在action同步建立代次后捕获归属，await与nextTick后同时核对归属和用户活动，再移动焦点。卸载移除监听并dispose。没有取消所有反馈焦点、阻止新目标操作或修改原success/catch/finally和数据/busy保护来掩盖问题。

首轮反例的输入、请求闸门和目标切换动作保持；**评审在新`original-recheck.mjs`中将原“必须观察到夺焦点”的缺陷观察断言改为“不得夺焦点”，并增加实际键盘输入断言**，原脚本未改。原首评脚本退出0的含义仍是当时观察到缺陷，不能机械用于判定修后通过。新脚本及生成过程见[run_extra_dom.py](run_extra_dom.py)。新截图仍沿原脚本文件名`focus-stolen-from-editable-T.png`，文件名不是本轮结论；其JSON明确`reproduced:false/keyboard_continues:true`。

本轮新DOM探针只写本目录，未修改产品文件或开发验证脚本。两模式的28项交付DOM矩阵、原反例2次、附加12项互有重叠，不相加冒称独立AC数量。实际查看了本轮原反例T输入框焦点及正常错误恢复结果区焦点截图；判断同时依赖实际DOM与键盘执行，不只凭截图。

## 范围、基线与指纹

先完整重读根`AGENTS.md`、`_bmad-output/project-context.md`、本轮`repair-01/recheck-request.md`；再读原首评报告/发现、正式故事2.6及批准执行规格、相关技术/UX契约、本轮修复报告、失败历史和验证/最终审计。重读完整故事源码补丁及全部新增全文，并核对修复增量和文档差异；历史proposal没有替代正式故事。

- 唯一真实HEAD/基线仍`4770e726599a96be39b43f61b5913d10b08fc8db`，main，存在且为commit。本故事仍是未提交工作区。
- 完整`source.patch`20份文件/1848行（14份新增源码全文）、`documents.patch`6份文件/192行；修复`source-increment.patch`7份文件/356行、`documents-increment.patch`6份文件/86行。使用独立脚本在内存从真实基线/首交付原补丁重建并重新生成四份补丁，均与当前文本一致；没有索引暂存、检出或重建索引。LF文本与磁盘原字节SHA-256分开核对。
- [开始核验](scope-before.json)与[验证后核验](scope-after.json)：247份源码/依赖、3份构建、26份变更、246份修复证据均与修复交付清单一致；524份原开发/首评证据及15份保护文件保持。100份后端源码/测试与首评同字节。
- 相对首交付，既有文件变动仅两份产品、前端归属测试及检查运行器；另新增3份修复交付/DOM验证脚本。产品修复只在两份前端文件，无后端、迁移、依赖、规则变动。
- Git索引SHA-256始终`b3361cb4cccc1d85ef69e632e1361efaa1d2c17a5e019ac090182f47eb99f703`，暂存差异为空。既有2.4 npm缓存继续排除，无其他未解释产品变化。
- 本轮重新构建后三份产物仍符合repair-01送审指纹；源码、故事/冲刺状态、原证据未因复验改变。`git diff --check`实际退出0，换行提示不等于Git检出测试通过。

## 本轮实际执行与复用

所有命令使用项目绝对根目录`D:\UserData\Documents\ChatGPT\软件工程项目`，已有`.venv`和锁定依赖；完整参数、起止工具时刻、退出码及247份源码指纹在同名`*-command.json`，不将墙钟计为A工时。npm使用round-02空用户/全局配置和独立缓存；没有安装或升级依赖。

| 检查 | 本轮实际结果 | 命令记录/主要证据 |
| --- | --- | --- |
| 全前端 | 462通过，0失败/跳过/取消 | [frontend-command.json](frontend-command.json)、frontend.log |
| 构建 | 成功，产物摘要对应修复送审 | [build-command.json](build-command.json)、build.log |
| 交付DOM焦点矩阵 | 两模式各14项，28项通过 | [focus-command.json](focus-command.json)、focus-runtime/results.json |
| 首轮原反例独立重跑 | 两模式不再夺焦点，实际后续输入正常 | [original-command.json](original-command.json)、original-runtime/results.json |
| 本评审附加DOM边界 | 两模式各6项，12项通过 | [extra-dom-command.json](extra-dom-command.json)、extra-runtime/results.json |
| 原2.6主流程 | 两模式及各自同库重启通过，含原8悬挂响应、未知结果按原ID核对、成员发现及原ID本人更新/结束/新建 | [main-runtime-command.json](main-runtime-command.json)、main-runtime/results.json |
| 原2.4取消/键盘/结束 | 两模式及各自同库重启通过 | [end-runtime-command.json](end-runtime-command.json)、end-runtime/results.json |
| 原评审恢复探针 | 原3项探针未改，3通过 | [recovery-command.json](recovery-command.json)、recovery.log |
| 差异空白检查 | 退出0 | [whitespace-command.json](whitespace-command.json)、whitespace.log |

实际Windows稳定Edge158.0.4370.45（原生headless/CDP）、Node24.16.0；运行结果同时记录Python3.14.5、SQLite3.50.4和原锁摘要。新虚构隔离库/MockSMTP、真实API注册/申请/审核和CLI引导head；第三连接核对原登记整行、head及其他对象保持。2.6主流程包含1280×720/100%及1440/900/640宽度。各运行上下文结束关闭自己的服务/浏览器，不接触个人库或本人验收运行副本。

**未重新执行后端788项。**100份后端源码/测试同字节核验通过，复用首轮本评审`round-01/backend.log`及其命令对应的788通过，含原NFR-2三类30轮；不把它写成此轮重跑。前端有变，已全量重跑；业务联动采用新的两模式真实执行和第三连接核对。其他无影响前序自动/人工结果不机械重跑，也不声称整套系统重新验收通过。

## 保留项、未执行及交接

1. **O26-01不关闭。**历史`runtime-04/development`身份核实异常仍原因未明；本修复没有解释当时context失败原因。原失败/原首评观察保持，本轮原恢复探针3通过只证明可控失败的关闭敏感内容/显式恢复/不重放，不能证明历史根因解决。间歇核实失败和清草稿的可用性风险按原报告继续观察；若再现，留context错误/request_id及窗口/身份代次诊断。
2. **Git六项继续未执行，D22-01仍medium/defer/open。**固定0006_probe重号未修；原模块包含git add/checkout-index，按授权边界继续排除。本轮索引和原字节一致不能替代真实检出、旧库启动/未来迁移验证，不自动放行相关发布/迁移检查。
3. **未来联动未执行。**真实2.7停用/统一管理关闭/server_disabled链、2.8原ID重新启用/旧终态/状态版本竞争、3.x任免/降级/交接/E1-R4及全系统最终NFR/完整恢复，仍按原故事接续。合法fixture不计未来业务通过。
4. **A人工M01—M15及明确接受仍空。**没有启动、prepare或操作本人验收副本，未改人工记录/指南/位置文件。本轮不重复修复开发已经留有同版本指纹的本人环境机器预检。无个人库/配置/凭据操作、真实邮件或AutoDL操作；虚构副本内随机测试口令仅供隔离验证，未输出。
5. **状态和历史保持。**本轮只在round-02记录独立关闭，未更新原open历史/规格/冲刺状态，未标done、未计入接受量；原开发聊天可据本报告同步后续记录。R1—R3及实验A按原安排继续，不代评效果、不提前结算、不补缺测工时；不开始2.7，不暂存/提交/推送。

本轮新增命令全部退出0，没有新失败需要覆盖或重写；修前红测、原首评“需修改”和全部失败历史经摘要核验保持。技能默认并行、问题数量下限、修复及自动done步骤继续由A的顺序/只复验记录要求覆盖；不伪称多个独立评审者、不为凑数添加问题。

**最终决定：R26-01 closed/verified，修复范围独立复验通过；O26-01和D22-01保持原状态。**关闭明细见[finding-resolution.json](finding-resolution.json)，本轮证据清单见[manifest.json](manifest.json)。请将本报告带回故事2.6原开发聊天；人工检查与明确接受仍按原流程另行记录。

# R26-01修复开发自检（待原评审独立复验）

旧S保存响应返回后，现在只有仍拥有该操作上下文、且用户没有开始后续键盘/指针/焦点操作的页面收尾才能移动焦点。原T的数据、草稿及新请求busy隔离保持。**本聊天不关闭R26-01**；原首评“需修改”及R26-01 medium/P2/patch/open原记录保持，等待未参与修复的原评审聊天复验。规格in-review/原生review、A人工/接受空，已接受14条102点不变。

## 来源、范围与修前核对

A明确要求按首评复现修复，未改变正式业务范围或要求重做规格审批。已完整读取根AGENTS.md、项目规则主文、原`round-01/report.md`及`findings.json`、正式故事2.6及批准执行规格、相关技术/UX焦点和身份契约。沿本聊天已加载bmad-build的patch修复流程直接顺序实施，不重复渲染入口、不启动子agent。

完整HEAD/基线`4770e726599a96be39b43f61b5913d10b08fc8db`，main；本故事仍为未提交工作区。修前244份源码/依赖及3构建产物与首交付一致，索引和15保护文件一致；本次新变化为独立首评证据，未混入额外产品修改。见[preflight.json](preflight.json)。原首交付/失败历史、人工空白及首评文件逐份记录摘要，最终再次核验，不复制历史树或ZIP。

本轮产品只改：

1. `frontend/src/server-correction.js`新增只读`captureOperation()`，捕获模型已有操作代次、目标和账号，返回当前归属检查函数。复用原`same()`及dispose/失权/换目标保护，不改变写入、反馈、版本或busy语义；切走再返回同一个ID也不是原操作。
2. `frontend/src/views/ServersView.vue`把修正保存和选择完成后的焦点移动统一放在`completeCorrection`中，在await及nextTick后核对操作归属。组件存活期间捕获keydown/pointerdown/input/focusin，用户发起后续操作即放弃原收尾焦点；监听在卸载时移除。当前正常字段错误仍定位字段，明确保存仍聚焦结果，选择仍进入名称；不创建取消弹窗，不阻止新目标操作或简单取消全部焦点反馈。

同目标也不能抢走用户随后转往新增区或其他控件的焦点。身份失效、换账号、卸载、后续新操作由原模型代次使焦点权限失效；busy/数据的success/catch/finally保护完全保持。没有新增持久状态、业务表、迁移、依赖或服务端改动。

## 修前真实复现

| 检查 | 真实结果 |
| --- | --- |
| 原评审`focus-editable.mjs`未改 | [original-before/results.json](original-before/results.json)：demo、development都复现S旧PATCH持续悬挂→选择可编辑T→T名称框输入→释放S；DOM active由`correction-name`变为`correction-feedback`，T ID/草稿/可编辑状态不变。退出0仅代表成功观察缺陷。 |
| 新有效DOM回归作用于修前产品 | [focus-regression-before/demo/edge/failure.json](focus-regression-before/demo/edge/failure.json)：首个旧PATCH成功→T可编辑场景实际失败；focusin记录确实指向反馈区。运行退出1，保留日志/截图；不是只检查模型值的“红测”。 |

两轮修前测试使用新虚构库，尚未改变产品或构建。原脚本和原评审报告/发现保持原字节。[命令及修前指纹](original-before-command.json)、[失败命令](focus-regression-before-command.json)。

## 修后验证

全部顺序执行。根目录`D:\UserData\Documents\ChatGPT\软件工程项目`，已有锁定`.venv`，npm使用空用户/全局配置及独立缓存。所有实际命令/退出码、起止工具观测与对应源码指纹见本目录同名`*-command.json`。使用新虚构隔离文件库、真实迁移/外键/CSRF、真实API/CLI前置及MockSMTP；不读取个人配置凭据或个人数据库，真实邮件/AutoDL均0。

| 检查 | 实际结果及证据 |
| --- | --- |
| 全前端 | [462通过](frontend-after.log)，新增操作归属测试并保留原23条修正模型/旧busy/失权/未知断言及SSR模板；0失败/跳过/取消。 |
| 构建 | [成功](build-after.log)，最终产品/构建指纹匹配，新产物与首交付分开记录。 |
| 新DOM焦点矩阵 | [focus-after-final/results.json](focus-after-final/results.json)：两模式各14个场景，共28；读取实际`document.activeElement`和focusin记录，并在旧响应返回后实际键盘输入。首轮较小修后矩阵也保留，不重复相加。 |
| 原2.6主流程/重启 | [main-runtime-after/results.json](main-runtime-after/results.json)：demo/development及各自同库重启通过，原8悬挂场景数据/草稿/busy不变、原ID修正/共享/本人更新结束新建、旧页/未知/字段/身份保护保持；1280×720/100%、1440/900/640宽度。 |
| 相关前序结束/取消/键盘 | [end-regression-after/results.json](end-regression-after/results.json)：原2.4脚本两模式及重启通过，弹窗焦点进入取消、Tab环回、Escape/取消零提交并回原按钮、确认后焦点到结果区，包含原创建/共享/新旧登记ID保持。P07无改动，不机械重跑全部前序人工矩阵。 |
| 原首评恢复探针 | [3通过](recovery-probes-after.log)，原脚本未改：可控context网络失败（无PATCH/在途PATCH）清内容并显式恢复，不误报角色变化，不自动重放；旧清单悬挂不阻塞新目标或解锁新busy。此结果不解释原历史异常根因。 |
| 本人环境机器预检 | [通过](manual-preflight-after/result.json)：修后新副本、最终源码/构建匹配，4角色登录、两次启动/停止/同库重启，最终process=null；A人工结果仍空。旧副本/旧机器证据保留。 |

本轮稳定Edge158.0.4370.45、Python3.14.5、SQLite3.50.4、Node24.16.0及原锁定框架不变。没有重新安装/升级依赖。DOM焦点探针的14项/模式具体为：PATCH或GET旧成功/失败×T可编辑或新PATCH busy共8项；同目标用户后续移焦2项；切走返回原ID旧成功/失败2项；正常选择/字段错误/重名/保存/错误恢复1组；放弃普通草稿选择另一目标1项。每个场景有独立可观察状态；忙碌场景同时检查旧finally不解除T busy，用户后来移动焦点时T自己的完成也不抢回。

两份产品改动没有触及后端、原服务器/登记数据层和约束。首评独立788项及开发788作为明确同字节后端证据接续，不把本次说成重跑788；原NFR-2三类30轮不重复计数。全部前端重新执行；受影响P11及共用ServersView经新28项、原2.6两模式和前序结束回归验证。其余P07/账号/资料/角色服务同字节部分复用原正式证据；未来正式停用启用/角色不借本轮补开发。

## 原异常、失败历史与状态

- O26-01及原开发`runtime-04/development`身份核实异常继续**open/root-cause-unknown**。本次没有针对底层原因的产品修复或足够新证据解释该历史失败；可控恢复通过和本次普通focus通过都不能证明原原因已解决，原失败/首评观察原样保持。
- 本轮首个新焦点回归的修前失败保留，原评审复现退出0的含义另标；修后未通过的检查不能删除或改成通过。完整历史见[failure-history.json](failure-history.json)。原故事既有失败历史不覆盖。
- R26-01为开发修复自检完成，**仍待原评审复验**，本聊天不勾选关闭原发现、不修改首轮“需修改”。没有独立复验结论或人工接受推定。

## 交付与交接

[delivery/manifest.json](delivery/manifest.json)提供真实基线至当前的`source.patch`/`documents.patch`及相对首交付的`source-increment.patch`/`documents-increment.patch`。含所有新增源码全文、修复增量文件、当前源码/构建/保护指纹，文本LF与原字节SHA-256分别验证。四份补丁在内存无索引重建并对比当前文本通过；系统临时完整差异及修复增量已读取自查。首交付delivery、405份原证据及首评目录全部保持；不生成递归ZIP或重复历史封存。

[最终核对](final-audit.json)确认524份原开发/首评证据、15保护文件及100份后端源码/测试原字节保持；八项修后检查均与当前147份产品/测试文件指纹对应，修后人工副本源码/构建匹配且已停止。交付核对中一次Node日志前缀匹配错误也列入失败历史，修正后重新核对通过，不改写原462通过日志。

使用[给原评审聊天的复验请求](recheck-request.md)回到**原首评聊天**，目录仍为本项目绝对路径。原评审未参与本轮修复，可独立决定R26-01是否关闭；复验结论带回本开发聊天后再按三项一批安排必要人工检查。修后本人副本仅做机器预检，已停止；本次不执行或代填人工M01—M15，旧指南保留，必要时先核对修后指纹再继续。

Git原六项继续未执行，D22-01 medium/defer/open、固定0006_probe重号未修；索引摘要相等不代表检出测试通过。未来停用启用/管理关闭、角色/E1-R4及全系统义务保持。实验A观察至北京时间2026-12-07 19:56:03，未提前结算；本次属于2.6 done前修复，不冒称done后返工。R1—R3保持in-progress，补查原因/受影响范围/复用证据在上文说明；缺测工时/等待/准确消息时刻不补造。不暂存、提交或推送，不开始2.7，不改项目规则。

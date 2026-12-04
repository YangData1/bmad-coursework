# R31-01开发修复报告：待原评审独立复验

2026-12-04，北京时间。用户按D-214授权顺序修复，未启动子agent。**原独立首评“需修改”及R31-01 P2 / medium / open保持。本报告仅说明开发复现、修复和自检，不能关闭问题。** 故事review/规格in-review，人工0/15、接受空；累计17条128点，余3条34点。

## 基线和保留范围

- 项目根：`D:\UserData\Documents\ChatGPT\软件工程项目`。完整HEAD/唯一Git基线`158e915b3b7ca58f1384b9f9aef3e52a13867cf2`，分支main；实现及本次修复均在该基线上的未提交工作区。
- 完整读取AGENTS.md、项目规则主文、原首评report/handoff和原复现脚本；核对正式AC-3.1-13/14/15、技术契约当前身份/晚响应及UE生命周期/焦点规则。
- 修前快照见[before-state.json](before-state.json)。原开发222份证据、原首评全部材料、规则及锁文件均留原字节；原两份产品文件有最小源码快照，文档只保存追加前长度/摘要，不复制旧大型证据包。
- 用户既有四类本地日志/缓存继续保留并排除交付；Git索引/暂存区保持，不暂存、提交或推送。不操作个人库/个人凭据、真实邮件或AutoDL。

## 复现与修复

原评审探针在新虚构库上独立运行，demo同源/development代理各复现旧目标GET和真实任命POST晚响应抢焦点，共4项失败。探针本身退出0表示完成观测，外层用“焦点不得被抢走”断言返回1，失败不是通过项。请求仅延迟响应，正常前置通过真实注册/申请/CLI/审核及P12任命建立，不直接改库赋角色。

根因是页面interaction只覆盖显式choose/refresh/confirm，自动focus及pagehide/pageshow引起的新身份/目标核对没有使旧页面包装失效；包装在模型返回false后仍调用focusResult。只判断Boolean结果会丢失当前确定拒绝的错误反馈焦点，不能采用。

修复涉及三个产品路径：

1. `frontend/src/administration.js`复用已有operation/epoch，成功完成当前请求自己的身份核对时记录checkedEpoch；captureOperation返回只对原操作、原账号/目标、当前权限及已核实epoch有效的闭包。不改请求体/目标快照、读写次序、忙碌/未明集合或后端授权，不新增服务端版本字段。
2. 新增`frontend/src/action-focus.js`，焦点收尾在DOM更新后同时检查操作闭包、页面focus/pagehide/pageshow/visibility代次、后续keydown/pointerdown以及当前activeElement。后续显式focus到其他控件也保留；卸载后不定位。当前结果false仍可定位错误。焦点意图改变只抑制收尾，不取消已经许可的读取，更不会自动重放写请求。
3. `ManagementAdministratorsView.vue`统一选择/核对/任命/取消的焦点收尾；身份错误恢复的预核对阶段暂缓同页自动加载，使本次恢复及其焦点属于一个明确操作，预核对结束立即恢复原监听。不阻塞后续操作，Tab和原确认取消继续。

没有改共用auth/API、后端、数据库/迁移、依赖锁或项目规则。正常数据及权限保护沿原模型，新增闭包只决定是否移动焦点。

## 实际执行与失败历史

所有命令、完整cwd、退出码、起止工具时刻和执行开始源码指纹在相应`*-command.json`；工具时长不是A个人工时。所有轮次保留原日志/截图/失败页面。

| 证据 | 实际结果 | 说明 |
| --- | --- | --- |
| before-focus-01/及同名log | 4项反例失败，退出1 | 修前原评审探针，两模式各旧GET/POST；4组focus_stolen=true。 |
| frontend-01/02/03.log | 每轮555项通过 | 最终frontend-03：原540+新增15项焦点/操作闭包测试，0失败/跳过/取消。单元使用可控事件/焦点对象及真实createAuth；实际DOM另由Edge覆盖。 |
| build-01/02/03.log | 均通过 | build-03是最终产品构建。 |
| original-probe-after-01/ | 4项通过 | 中间修复版直接重跑未修改的原评审探针；焦点均保持、POST各1次。最终代码同分支也由focus-matrix-05覆盖。 |
| focus-matrix-01/ | 扩展脚本失败 | 前4个产品场景通过后，整页导航清掉window.fetch基准，脚本后续引用未重建；修正脚本，不改产品，不算完整通过。 |
| focus-matrix-02/ | 扩展脚本失败 | 前11个场景通过后，CDP重复求值全局const el报重声明；改用局部IIFE，不改产品，不算完整通过。 |
| focus-matrix-03/ | 中间产品回归失败 | 晚响应及普通错误路径通过，身份错误恢复的正常反馈焦点未获得；复现了显式恢复与自动加载竞争，补prepareRefresh防竞争。 |
| focus-matrix-04/ | 两模式32项通过 | 修正恢复竞争后通过；后补“恢复期间后续活动不取消许可读取”检查。 |
| focus-matrix-05/ | 最终两模式34项通过 | 每模式17组，真实Vue/DOM焦点、原Cookie、真实context与业务路径，最终源码/构建。 |
| runtime-regression-01/ | 最终两模式及各自重启通过 | 原完整任命/原member会话管理/本人登记/未知/悬挂/旧状态/身份失效/长目标与四种宽度矩阵及同库重启持久化。 |

焦点矩阵在Windows稳定Edge `158.0.4370.45`、1280×720 CSS像素/100%执行；使用原App的window focus及pagehide/pageshow生命周期处理，实际向`/api/auth/context`发起新一轮请求，并读取document.activeElement。不是仅检查模型数据。浏览器以headless CDP执行，不能写成A亲手切换可见窗口或正式人工无障碍认证。正常矩阵另含1440/900/640宽度、长目标及Tab；截图只支撑相应可见界面。

## 有效回归覆盖

| 要求 | 最终实际证据 |
| --- | --- |
| 旧选择和任命晚成功/失败，不抢切回后的当前焦点 | focus-matrix-05两模式各4项old-GET/POST-success/error；focus或pagehide/pageshow后新context和目标读取完成，再将真实DOM焦点放当前按钮，释放旧响应，前后仍refresh-administration。真实POST仅1次，当前角色admin保持。 |
| 新读取仍忙碌时旧响应不抢焦点/清忙碌/回填 | old-GET-new-read-still-busy：旧GET和自动新GET各悬挂，释放旧GET后仍显示读取中、无旧目标，按钮焦点保持；再释放当前GET正常完成。原模型并发忙碌单元同时全套回归。 |
| 用户后续活动不能被异步收尾吞掉 | current-GET/POST-later-keyboard-same-focus：真实CDP Shift键，焦点仍body；旧包装结束后保持body，POST1次。identity-recovery-later-keyboard-keeps-data-and-focus：恢复期间有键盘活动，数据仍完成读取，焦点不变。Node另测pointerdown、显式focus、渲染间隙活动与卸载。 |
| 正常选择/任命/取消/错误恢复焦点保持 | normal-selection、dialog-initial、escape-tab、normal-cancel、current-selection-error、read-error-recovery、current-confirmation-error、normal-appointment-after-conflict、identity-error-recovery：实际activeElement检查，当前确定拒绝false仍到反馈；取消/Escape回可用触发控件。 |
| 当前权限、目标及不重复写入保持 | 原前端540项全部重跑，原完整两模式矩阵/重启重跑；原会话真实任命后实际审核、清单管理与本人登记能力，P12/资格管理边界、旧身份清除和晚响应/未知原ID事实核对仍通过。模型API/后端原字节一致，写请求不自动重放。 |

## 实际排除与保留义务

- **本轮没有执行后端pytest全套，也没有重新收集935。** 后端/迁移/既有测试原字节未变，按影响复用此前开发90、独立90和分批932+3的历史证据；935曾为最终收集/去重口径，不能写成本轮或最终代码一次全量通过。新运行的两模式真实API仍有后端联动，但不冒充935个pytest。
- Git原六项继续未执行，D22-01 medium/defer/open、O26-01 root-cause-unknown保持；指纹不替代真实checkout或解释历史异常。正式降级/交接、E1-R4余段、最终全系统义务仍后续，不开始3.2。
- 本轮未干净重装依赖，未运行真实SMTP或AutoDL。所有新运行使用明确虚构隔离库、MockSMTP、真实迁移/外键/CSRF、独立浏览器配置；未操作旧人工副本。由于构建更新，旧人工副本不能当作修后版本；先原评审复验，通过后再准备/预检并按最多三项一批指导。
- R1—R3继续in-progress。原首评需修改及全部失败不回写；本轮不能代替原评审关闭R31-01，也不代填人工或标done。实验A仍观察至北京时间2026-12-07 19:56:03，不提前结算、不补缺测工时。

## 交付和交接

[完整故事源码差异含新增全文](delivery/source.patch)、[完整文档差异](delivery/documents.patch)、[相对修前工作区的修复源码增量](delivery/fix-only.patch)、[修复文档增量](delivery/fix-documents.patch)、[原字节指纹/基线/排除/保留清单](delivery/manifest.json)、[本轮证据指纹](delivery/evidence-manifest.json)。原交付与首评不被新manifest覆盖，无ZIP或递归封存。

请把[recheck-request.md](recheck-request.md)请求发回**原首评聊天**。完成后把原评审实际结论和报告路径转贴回本开发聊天；仅原评审独立复验可决定R31-01是否关闭，本开发报告不作该决定。

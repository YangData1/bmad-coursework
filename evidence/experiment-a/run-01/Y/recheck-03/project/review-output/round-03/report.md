# Y／故事2.1 round-03 独立复验

结论：**通过本轮F03独立复验及必要回归，关闭Y21-F03／Y21-E03（原P2）**。已关闭F01/F02相关行为未见回退，未发现需修改的新问题。此为修后复验通过；原首评及round-02的“需修改”保持。

实际开始：2026-11-29T22:45:03+08:00；本报告冻结：2026-11-29T23:02:59.803042+08:00。本轮全部实际执行在2026-11-30 00:00 +08:00前完成；不据此推定完整实验两条件已严格同日完成。
实际cwd：`D:\CourseLabs\ExperimentA\run-01\review-Y\project\recheck-03\project`。每条命令均显式此workdir，PowerShell login=false。

界面设置据操作者本轮正式授权核实：6.1sol／High／Full access，同电脑同Codex宿主。未推测后端型号；准确聊天ID、个人有效投入/等待留空。沿原Y评审聊天，聊天数增量0。

## 输入及范围

共同基线声明为`7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5`。未进行Git对象或远程检索；提交来源声明与原件SHA-256校验分别记录。开工及收口均独立重算1950输入、202标准、1125修后封存、158首交付、98首评、110第二轮、111共同原源码，根138文件映射均匹配，差异0。202标准与本副本round02收口摘要逐path对照一致。

本轮全文重读AGENTS和project-context；回查technical-contract、verification-plan、runbook、完整故事2.1、AD-1—7、DESIGN/EXPERIENCE及metrics口径。此前PRD及生效修订等完整来源阅读依本副本历史read-scope追溯并核对同版摘要，不声称本轮又逐字重读全部202份。历史冻结/旧数字不修改，按RECHECK-STATUS及本轮授权接续。

fix01→fix02完整增量为5修改/6新增，产品修改仅服务层序列化及前端显示；测试期望区分API字符串与库存整数。全部增量及累计源码/测试/工具均核对，4份diff独立逐块重建共658项检查0不符（11本轮块、19首交付累计块、41共同基线块及1原运行器块）；132/138前后快照逐文件核验。原交付打包器仅阅读，未执行会回读旧运行资料或覆盖历史证据的入口。

## F03关闭依据

1. 修前：只读fix01完整source-before在独立进程加载；模块实际路径与SHA记入pre-source-provenance日志。本轮runtime新虚构前置的POST201及成员/管理GET200均返回整数，原反例复现。两次采样分别保存，未使用开发或旧评审业务库。
2. 修后：真实POST201及有效成员/管理GET200均返回`YYYY-MM-DDTHH:mm:ss.sssZ`；独立解析用UTC epoch加整数timedelta，与第三连接库存逐毫秒相等。服务层调用既有iso；数据层仍是UTC毫秒整数、字段白名单。
3. 六组固定虚构毫秒为0、1、1795967999999、1795968000001、1795996799999、1795996800001，覆盖.000/.001/.999、北京时间换日及UTC换日。仅在本轮辅助器注入时钟，送审产品不改；这不是实际跨日执行。实际Edge对这六项API及DOM共13项核验，显示只转换一次且保留三位毫秒。例：1795968000001 → `2026-11-29T16:00:00.001Z` → `2026/11/30 00:00:00.001（北京时间）`。
4. 所有HTTP采样分别核对409重名、重复只读、其他已有对象及schema_migrations不变。真正停止demo PID、确认8041释放，再启动新PID；完整servers原行、迁移历史、账号/profile/head摘要均一致。之后HTTP及Edge再次读取原对象。
5. 0001—0007与fix01原字节/摘要一致，无无关迁移或库存批量写入。新v6前置由本轮虚构账号及原首交付迁移/应用产生，另进程升级后21项独立检查通过；自动/手动备份、外键、幂等、原清单/创建信息/账号/profile/head保持。旧项updated_at仍取原created_at，不使用迁移时间伪造历史事件；当前读取旧项ISO也与该原毫秒对应。

## 本轮独立执行

- 后端约定范围：501 passed，1 deselected；ignore `backend/tests/test_git_checkout.py`（会Git暂存），deselect指定registration_migration原Git历史用例（净化副本无该历史）。不称全量通过。
- 前端：258 passed，0 failed；构建成功51模块，产物仅runtime/build。
- 额外独立后端73项、真实createAuth/createServers前端模块39项均符合。同名/不同名独立连接竞争、第三连接、插入后回滚、默认5秒忙碌、锁后失权/密码版本、真实撤销/重置后的旧Cookie及CSRF均覆盖。
- 真实HTTP 11份：2修前反例、6固定虚构边界、正常demo/development代理/重启各1。
- 实际Windows Edge158.0.4370.45，headless=new/CDP：demo24、development24、时间边界13、重启4，共65项符合。新profile/cache在runtime，独立browser contexts；真实键盘Tab/Enter、DOM/网络与截图分别保留。网络故障/晚响应为CDP注入，pagehide为合成事件；不是A亲手验收或OS原生切窗。

F01回归覆盖初始enabled=true/version=1、相同ID/名称/说明/时间与页面“仅本系统清单状态”及持久化。F02回归覆盖真实load=`context→GET`、save=`context→POST→context→GET`；核实中同步隐藏且不先发业务、核实失败不误报撤销、同身份草稿、身份变化/挂起及晚响应、未知结果先读核对且仅一次POST、自身核实无循环。前端预检不替代后端逐请求/写锁后授权及CSRF。

## 逐AC影响覆盖

| AC | 本轮结果和边界 | 证据 |
| --- | --- | --- |
| AC-2.1-01 | 已测：F03创建201/初始字段与其他对象保持；F01不回退 | `backend-probes.json`, `http-summary.json`, `edge-summary.json` |
| AC-2.1-02 | 必要回归已测：名称空白/大小写/内部空格/长文本；无新增限制 | `backend-regression.xml`, `backend-probes.json`, `frontend-regression-20261129T1452065698649-92b96bdc.log` |
| AC-2.1-03 | 已测：真实409/重复读取/第三连接完整原行与时间保持 | `http-summary.json`, `backend-probes.json` |
| AC-2.1-04 | 已测：成员/管理读取同ID、名称、说明、enabled/version及ISO；页面清单状态边界 | `http-summary.json`, `edge-summary.json` |
| AC-2.1-05 | 必要回归已测：当前身份矩阵/伪造角色/CSRF与共享正向对照；非整项NFR-1 | `backend-probes.json`, `backend-regression.xml` |
| AC-2.1-06 | 必要回归已测：同文件库、独立请求连接重叠同名/不同名竞争与第三连接；非NFR-2登记30轮 | `backend-probes.json` |
| AC-2.1-07 | 必要回归已测：锁后失权/密码版本、真实撤销与重置旧Cookie、真实模块/Edge操作前核实、隐藏/失败/草稿/晚响应/未知不重放；本轮未重做原生浏览器后退和Edge密码重置全流程 | `backend-probes.json`, `frontend-probes.json`, `edge-summary.json`, `backend-regression.xml` |
| AC-2.1-08 | 必要回归已测：插入后故障回滚及真实默认5秒忙碌，第三连接无写入 | `backend-probes.json`, `backend-regression.xml` |
| AC-2.1-09 | 必要回归已测：提交期间防重复、Response丢失后未知提示→读取核对，只有一次POST | `frontend-probes.json`, `edge-summary.json`, `frontend-regression-20261129T1452065698649-92b96bdc.log` |
| AC-2.1-10 | 已测：只读/重复拒绝不改库存；必要回归覆盖加载/空/读取失败、深链接/错误路由；页面刷新和重启持久化 | `http-summary.json`, `backend-probes.json`, `frontend-regression-20261129T1452065698649-92b96bdc.log`, `restart-persistence.json` |
| AC-2.1-11 | 受影响范围已测：Edge158.0.4370.45真实键盘/Tab/Enter及1280×720/100%、1440/900/640；毫秒/换日DOM与截图；本轮未重做完整对比度/无障碍认证 | `edge-summary.json`, `frontend-regression-20261129T1452065698649-92b96bdc.log` |
| AC-2.1-12 | 已测：新空库/本轮新v6虚构前置→7备份/幂等/外键/回填；七迁移原字节、真实进程重启、两模式HTTP/Edge保持；未来联动接续 | `migration-protection.json`, `v6-before.json`, `v6-upgrade.json`, `restart-persistence.json`, `http-summary.json`, `edge-summary.json` |

## 规则与历史指标

PC-01/02/08/12/13/15/16及当前ID/状态/视觉相关规则在上述差异、请求/锁后/回滚/模块/Edge/迁移/哈希范围检查，未见新增违反；AD-1—AD-7对本次服务边界、同源接口、SQLite、当前授权和原head/MockSMTP的适用范围未见新增冲突。PC-03/04/05及预计/登记/启停/任免的未来完整断言不提前计通过。

沿E03追加关闭，不重复计PC-12。历史PC事件对仍为2：E02+PC-08、E03+PC-12；本轮新增0。已检查范围ADR冲突累计0；未检查未来计数留空。首轮两P2及PC1、round02需修改/F01F02关闭/F03事件及工具追加补记永久保持，旧日志覆盖限制不补造。

DOD-01/02仅本轮修复及必要回归达到；DOD-03本轮证据独立保存；DOD-04人工接受未执行，DOD-05不标done/不更新主线，DOD-06本报告供操作者回协调聊天封存。累计仍58点，接受后7天观察未开始，个人投入/等待/聊天ID缺测为空。

## 工具事实与收口

日志唯一命名，命令原输出/失败及重测分别保存。一次pre-copy无stdout，Tee未创建空日志，后续取摘要失败；原命令已完成，工具故障单存，辅助器改为先建唯一空文件，未补造原输出。首个pre停服后的Wait-Process及零监听查询可能给外层非零退出，独立HTTP报告及后续来源明确的采样保持。详见tool-events.json，非产品失败。

受保护输入已最终全部复算，摘要及映射0不符；根源码/原测试/迁移/锁/标准、submission-fix-02、first-delivery、first-review、previous-review、baseline未修改。服务8041/5041/5141及专用Edge9241均0监听。生成依赖/缓存/构建/私有运行资料另见generated-files.json，仅列元数据；秘密、数据库和浏览器Cookie不打包。

主要证据入口：`finding-resolution.json`、`input-verification-final.json`、`diff-verification.json`、`http-summary.json`、`edge-summary.json`、`restart-persistence.json`、`v6-upgrade.json`、`migration-protection.json`、`commands.jsonl`、`io-summary.json`。输出逐文件摘要另封存outputs-manifest.json及旁侧SHA256。

未执行/未来接续：
- A本人实际验收/接受及done状态更新
- OS原生切窗、手动鼠标体验、完整无障碍认证
- 本轮未重复round02原生浏览器后退、Edge密码重置全流程；相关真实后端/模块回归已执行，历史证据保持
- 真实SMTP/AutoDL/外部使用反馈
- 共同约定ignore Git暂存模块及deselect无原Git历史用例
- 未来登记/P07/改名/启停/真实任免/整项NFR及接受后7天观察

本轮结束停止，由操作者回协调聊天封存；不向其他条件传递发现，不开始修复/主线整合。

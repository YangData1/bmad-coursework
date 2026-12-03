# 故事2.5 R25-01独立复验：通过

2026-12-03，北京时间。**本轮关闭R25-01，新增待修产品问题0项；D22-01继续medium/defer、未关闭。** 故事保持原生review / 规格in-review，A人工验收和接受留空，首轮“需修改”及失败原件不回写。

本聊天接续上一轮评审，未参与repair-01产品修复。本轮按已安装bmad-code-review的评审/分流原则及用户明确边界顺序执行，无子agent，不执行默认自动修复、改done或下一故事。只在本round-02目录记录复验，没有改产品、规格、冲刺、规则、迁移、依赖、Git索引或首轮证据。

## R25-01关闭依据

已重新完整读取根AGENTS、project-context、repair-01复验请求，核对正式2.5全部14项AC、批准规格、技术契约的时间/权限/事务/旧响应、UX的P07/状态/身份/未知结果规则及首评report/findings。读取修复报告、preflight、失败历史、完整1693行source.patch、410行source-increment.patch、新增文件全文、文档完整/增量和实际调用路径。

产品修复仅发生在`frontend/src/usage-registrations.js`的更新模型；相对首交付另有两个测试及两个Edge脚本新增/调整，共5个源码增量文件。后台、页面组件、创建/结束模型和api客户端均与首交付同字节。

| 复验要求 | 实际依据与结论 |
| --- | --- |
| 旧PATCH/原IDGET持续悬挂，新目标可用 | 原磁盘独立模型4项本轮全部通过，观察在release之前；两模式新矩阵各12场景中，旧S未返回即核对T，T为空时页面真实创建，有登记时更新可用，取消及确认self结束后再次创建不同ID均完成。修复不依赖旧Promise结算。 |
| 旧响应/finally不解锁新请求 | 操作代次owns(run)约束成功、catch、reload返回及finally。新增14项模型全部包含于437全套通过；新T PATCH仍悬挂时释放旧成功/异常，新busy、context、提示保持。返回S后新原IDGET仍悬挂时释放旧响应，也不能解锁。 |
| 返回原目标仍按R核对 | pending仅在当前组件内存保存id/account_id/server_id/nonce；切目标不宣称服务器取消。返回S显示原R未确认入口，先只读GET R，真实已结束R和后来N分别保持，不推断历史、不自动重放，核对后基于当前条手动修改。已查看本轮原ID结果截图。 |
| 失权/换人/卸载与晚响应 | lost清pending并使旧操作失效，dispose同时递增代次和清理；暂时身份checking不冒称撤销。437全套保留换账号/失权/退出/卸载及生命周期保护；两模式各20晚响应覆盖参数路由、后退、卸载、停留及当前目标，全部通过。 |
| 当前资格/本人/版本/终态/CSRF | 相关后端131项本轮通过；取锁后复核资格/登录版本/归属、先expected_version后说明/未来、故障回滚/503、真实更新→结束和结束→更新、旧R/新N及真实身份维护均保持。未把结束加上旧计划版本限制。 |
| 正常闭环/共享/更新时间/重启 | 两模式主流程四种说明、旧页冲突、共享读回、真实结束、新旧ID、未知核对、短期到时仅派生、撤销/重申及同库重启均通过，第三连接逐字段一致。 |

核心位置：更新模型`operation/owns/current`为行283/292—293；切目标失效及释放busy为309—323；refresh/checkResult/save各自的操作归属与finally为345—417；dispose为419。它实现了“当前操作拥有当前忙碌状态”，并保留未知提交的原ID语义；没有新增请求取消承诺、持久存储或历史功能。

原4个target-return测试的预期已从context为空增强为原R未确认→原ID核对→按当前N恢复；旧结果不回填、只读核对、无重放、版本和失权断言仍在。新14项修前0通过/14失败及修后通过日志已核对，测试改动不是删除原保护。Edge关于控件隐藏/禁用的判断容许既有身份核实隐藏状态，同时仍在旧S释放前实际操作T；本轮独立重跑验证了该断言的实际含义。

因此R25-01由本轮独立复验关闭，不是开发自检自行关闭。处置见[finding-resolution.json](finding-resolution.json)。原round-01 findings的open及规格中的首评未勾选项保留其历史时点，最新处置以本文件和本轮resolution为准，由原开发聊天接续记录；本轮不修改其原字节。

## 本轮实际执行

工作目录为`D:/UserData/Documents/ChatGPT/软件工程项目`，使用已有锁定`.venv/Scripts/python.exe`。npm经空用户/全局配置运行；全部业务为新虚构隔离文件库、真实迁移/外键/CSRF和MockSMTP。Python3.14.5 / SQLite3.50.4，Edge158.0.4370.45无头CDP；新悬挂矩阵1280×720@1，主流程包含1440/900/640。不是A有界面人工验收。

本目录[run.py](run.py)仅负责新日志、命令/起止时刻/退出码和清理环境，实际子命令见同名`*-command.json`。所有命令顺序执行，没有并行测试进程或子agent。

| 命令/范围 | 本轮结果与证据 |
| --- | --- |
| `node --test evidence/reviews/2.5/round-01/pending-operation-probe.mjs` | **4通过**；[original-model.log](original-model.log)，脚本未修改。 |
| `npm.cmd --prefix frontend test` | **437通过、0失败/跳过/取消**，含新增14项；[frontend.log](frontend.log)。 |
| `npm.cmd --prefix frontend run build` | **成功**，[build.log](build.log)；产物与repair交付3文件指纹一致。 |
| `python evidence/acceptance/2.5/repair-01/run_browser.py --script scripts/verify_update_registration_pending_edge.mjs --output 本目录/pending-edge` | **demo/development各12场景通过**；[pending-edge/results.json](pending-edge/results.json)。 |
| 九个更新/结束/共享测试模块，带`--ignore=backend/tests/test_git_checkout.py -q -s` | **131通过**；[backend-related.log](backend-related.log)。TEST_ISOLATION blocked列表为空。 |
| `python scripts/verify_update_registration_runtime.py --late-only --output 本目录/late-runtime` | **两模式各20晚响应场景通过**；[late-runtime/results.json](late-runtime/results.json)。 |
| 同运行器不带`--late-only`，输出本目录/main-runtime | **两模式主流程及各自同库重启通过**；[main-runtime/results.json](main-runtime/results.json)。 |

新悬挂矩阵每模式32条登记的最终第三连接快照，已按脚本的真实self清理顺序逐字段补核：[pending-third-connection-audit.json](pending-third-connection-audit.json)。8个新目标场景中的原R、新T及已结束旧T，4个返回原R场景中的终态R/新N均符合；未把清理造成的version+1/结束时刻误报为旧响应写入。主流程和晚响应另补核原终态/新条全部字段，见[runtime-audit.json](runtime-audit.json)。这是对本轮已执行请求/快照的离线补核，不冒称额外跑业务。

原始程序JSON的`review_issue_closed=false`或`independent_review=false`保持其程序输出含义；运行器只报告技术执行，不负责评审处置。独立关闭由本轮报告及resolution明确给出。

## 基线、增量及证据指纹

- HEAD/完整真实基线仍为`a0b9dfd65b29c27b0bc6f30f90e53d8ab1331c0a`，main，未提交工作区；没有用HEAD代替当前源码。当前模型SHA-256为`4a66b5e0ecb017990fa39a57e836a8aa6e68ca9ee4ed57efcc170ee186d5bd8e`。
- 本轮核对233个源码/依赖路径、3构建、15保护、19个故事源码变更、5个修复源码增量及7个文档路径，全部与repair manifest一致。source.patch SHA-256为`e88dbdff5b6392d834603843c4d233e3436c01b632dad2c556a7c24754ce6db7`；source-increment.patch为`0d59ec7fe2a0076e8ff89a9c6c73e1d0796c2c7ae4760628ddeeede81fbfb73e`。
- 依据真实Git基线重建完整源码/文档差异，依据修前原字节重建两个增量，均与交付逐字节一致；修前产品/测试/脚本备份符合initial_source_files摘要。批准冻结块保持。
- 原开发首交付305份证据、repair preflight保护的335路径、repair交付414份证据均摘要一致；本轮前后磁盘round-01文件保持一致。旧spec摘要相对首评manifest变化仅对应repair已记录的非冻结区追加，当前repair manifest已覆盖，不是未知源码漂移。
- 索引SHA-256仍为`9191ffba65035cccd3b0ebbaf0ea78f62cdc401d1ba8ff6a5c33bd805b2b8b21`，cached diff为空，无未解释路径。既有2.4 npm缓存保留排除；本轮未暂存、提交、推送、切分支。详见[preflight.json](preflight.json)、[final-audit.json](final-audit.json)。

## 历史来源差异和本轮工具记录

本轮开始时，磁盘首评report.md/pending-operation-probe.mjs及其manifest的内容，与本聊天上一轮可见记录存在版本差异：磁盘首评报告写730后端、4项node:test探针；上一轮聊天明确执行72项新功能＋115项相关回归，原可见探针为两阶段JSON诊断。部分对应日志同时留在磁盘round-01中。当前repair preflight已固定其所接收的磁盘首评文件，335路径核对均匹配。

本轮不推定这些差异由谁或何时产生，不追改首轮原件，也不将730项统计冒称本聊天上一轮执行。关闭R25-01依据本轮新目录的原4项、437前端、131后端、24悬挂Edge、40晚响应Edge及正常两模式重启实际重跑，和独立源码/指纹核对，不依赖首轮统计归属。首轮“需修改”事实及R25-01根因一致。此差异作为历史来源限制保留，不据它编造第二项产品缺陷。

本轮首次audit.py假设round-01/review-manifest为对象，而磁盘实际为数组，发生TypeError；仅更正本目录审计脚本兼容数组后执行成功，未改原证据或产品。原探针/前端随后执行各自独立返回0，不能用外层PowerShell退出码掩盖前述审计失败。另一次探索读取不存在的before-files.json返回不存在，实际修前入口为preflight及before目录，未生成该文件。开发433/4、435/2、新Edge首轮控件TypeError及修前4/14失败、8场景复现原件全部保持，不把它们统一包装为工具问题或覆盖为通过。

## 未执行与接续义务

- 本轮未执行全后端730或创建NFR-2三类30轮；修复未改后端/迁移/约束，按影响重跑131项，未把它称全套。原创建/共享/结束三个专项浏览器入口本轮未再次执行，repair的related-runtime-after已核对脚本/日志/结果；本轮主流程和新矩阵真实执行创建、共享和结束，前端全套保留相关回归。
- Git检出六项继续**未执行**，内部含临时git add/checkout-index。D22-01固定0006_probe与已有迁移重号仍存在，medium/defer/open；当前修复未引入或改变它，不因关闭R25-01而关闭它。后续仍须适配探针并在相应授权下补真实索引检出，摘要检查不替代此项。
- 真实服务器修正、停用/启用与更新两序、管理关闭原子链、角色任免/交接/E1-R4、全系统最终NFR和完整业务恢复仍由后续故事补验；fixture只验证当前边界，不计未来链条通过。
- 未读写个人数据库、个人配置/凭据、真实邮箱或AutoDL；没有打开人工副本口令或安排A实际验收。未重复人工机器预检，原修后预检证据保持；原开发聊天安排人工前仍须核对当前源码/构建和目标副本一致。运行器已退出、隔离服务已停止，定向进程核对无本轮Python/Node运行器残留。
- 13条94点已接受、剩7条68点保持；review/in-review及R1—R3 in-progress保持。本轮不是人工接受、教师验收或全系统完成，不开始2.6。实验A继续观察至北京时间**2026-12-07 19:56:03**，未提前结算或改X/Y历史。

将本轮报告和resolution交回原开发聊天，由其接续当前评审状态及每批最多三项的必要人工检查。首轮历史保持，当前R25-01已独立关闭；人工明确接受前不标done。

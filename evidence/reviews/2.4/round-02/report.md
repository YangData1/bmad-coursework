# 故事2.4 R24-01独立复验（round-02）

**结论：R24-01修复复验通过，按原编号关闭；本轮未发现修复引入的新待修问题。D22-01继续medium/defer、未关闭，Git六项仍未执行。** 这是问题修复的技术关闭，不是故事人工接受。故事仍review/in-review，A本人验收和明确接受均空，累计接受仍12条86点，不开始2.5。

日期：2026-12-02，Asia/Shanghai。由原首轮评审聊天接续，评审者未参与2.4开发或R24-01产品修复；本轮没有修改产品代码。继续已安装bmad-code-review的上下文→审查→核实→记录流程，按A明确要求顺序执行，无子agent，不凑数。首轮[“需修改”报告](../round-01/report.md)、原发现原文/失败证据、开发修复全部失败历史保持原字节，独立证据写入新round-02。未自动改done、代填人工验收或开启下一故事。

## 实际范围与指纹

项目根为`D:\UserData\Documents\ChatGPT\软件工程项目`。本轮工具均显式使用该工作目录；新的桌面可视化目录不是本项目工作目录。

先完整重读根AGENTS.md、项目规则主文及`repair-01/recheck-request.md`；读取原首评/Edge结果、修复报告/失败历史/preflight、完整source.patch（1,472行，含15个源码/测试/脚本文件与新增全文）、source-increment.patch（271行）、documents.patch与documents-increment.patch。回查正式2.4 AC-05/11/13及相邻身份/原ID契约、technical-contract身份/未知结果/事务边界、EXPERIENCE状态/确认/焦点；与首轮已读取完整14项及其他正式契约接续。

真实HEAD仍`4c299d5c5f1a3f4710e2971e3ed19a4945df6ece`，main，标题`feat: view shared server plans and current contacts`；产品是其上未提交工作区，未产生新提交。修前基准是首轮已评审的未提交原字节，来自repair-01/before和preflight，**不是将HEAD误作修前2.4源码**。

独立重新生成完整及修复增量的四个patch，均与交付逐字匹配；逐项核对219项现行源码/依赖、3项构建、20项交付变更、15项保护文件、381项原开发/首评证据、292项修复证据及4个patch指纹，全部匹配。分组含重叠，不相加冒充独立文件数。修前源码/构建列表也与原交付一致，两份before源码及文档快照摘要正确。索引SHA256保持`2442bc5ef7c3a982409d37590c73a82e92ddbfe24d63b6133ea3fd0ecdfc092c`，暂存差异为空。[scope-verification.json](scope-verification.json)、[独立核对脚本](audit_scope.py)、[关闭前再次核对](preclosure-verification.json)。

修复增量仅3个源码范围文件：

- `frontend/src/usage-registrations.js`：唯一产品改动。新增current(context, stamp)，要求请求代次一致、当前有权且账号/目标匹配，并要求内存仍有同一原登记ID/账号/服务器上下文；POST/GET成功和异常均使用此检查。
- `frontend/tests/end-registrations.test.js`：26项新增模型回归，原18项保持；含POST/GET、目标/账号返回、停留/卸载，以及新N/空表/原R和当前未知正向对照。
- `scripts/verify_end_registration_late_error_edge.mjs`：新增两模式浏览器矩阵；已完整读取实际拦截点、路由方式、请求计数、页面及数据库断言。另读repair-01/run_browser.py隔离包装器，未把exit0单独当作通过证据。

后端、迁移、共享/创建模型、路由、页面/tokens、依赖/锁及规则未因本次修复改变；构建为该修复对应产物。本轮重建后仍与修复manifest同字节。

## 原问题与独立复验结果

原R24-01为medium/P2：目标S→T→S已清除旧上下文，POST/GET晚到异常只检查路径/账号，复活uncertain但context为空，锁住新登记操作且没有原ID核对入口。该原文和首轮“需修改”结论均不改写。

| 核对点 | 本轮实际观察与结论 |
| --- | --- |
| 原模型POST/GET失败触发 | 使用原首评探针的同一触发顺序，在新round-02文件改为修后预期断言：两分支均context=null、uncertain=false、busy=false、feedback为空，canEnd=true，可再打开确认，原POST仍1。原文件未修改。[结果](original-probe-recheck.json) |
| 原Edge真实失败触发 | 真实R结束POST已提交→另一本人独立会话创建N→Vue路由S→T→S→放行网络异常。修后has_unknown=false、end_disabled=false、原POST=1；普通“核对已保存结果”后保持正常。R为self、N原ID/version1/未结束。与原故障的原ID按钮0相同，但现在没有未知提示或禁用，因此不是“隐藏问题”。[结果](original-edge-01/edge/result.json)、[第三连接](original-edge-01/third-connection.json)、[截图](original-edge-01/edge/owner/late-error-no-longer-blocks-new-registration.png) |
| POST/原IDGET晚失败，目标切换再返回 | 两模式各POST9+GET9=18场景；参数路由S→T→S、history后退、组件卸载返回、停留T后返回，分别有N/无N。废弃响应不回填孤立未知，不污染当前目标；N未结束值逐字段保持，无N时能通过真实页面新建 |
| 当前未知的原ID入口 | 每模式POST/GET各一个保持当前上下文的正向对照：晚失败后未知提示和原ID按钮均存在；点击只读GET核对R，不能将新N当R。核对后N仍在，R POST保持1，不自动重放。原模型既有“未提交、GET失败/被核实打断、错误ID/缺终态”等分支也包含于本轮380项 |
| N正常结束操作 | 浏览器矩阵每项都重新打开对应N的确认、核对N编号、取消后N仍未结束，再明确确认后N才真实self结束；旧R终态不变，原R POST仍1。没有绕开页面禁用直接发N结束API冒充操作恢复 |
| 无回归检查 | 既有2.4两模式流程/各自重启通过：确认取消/Tab/回焦、三窗口长目标、普通未知原ID核对、晚成功、新旧ID、当前归属/CSRF/head拒绝、真实撤销重申重审；后端35项结束/并发/身份维护通过。未发现修复引入的新问题 |

独立模型和原Edge复验只在新副本中调整预期断言，触发过程不变；改动全文见[original-probe-adaptations.json](original-probe-adaptations.json)。不能原封不动运行“预期缺陷存在”的旧断言后把其失败说成产品失败，因此本轮显式改为断言修复结果，旧失败历史完整保留。

浏览器矩阵在新虚构环境中执行原API/CLI/CSRF和独立Cookie会话；未用fixture伪造R结束或N创建。另用[audit_results.py](audit_results.py)逐项读取全部36个场景结果，按每模式第三连接核对36条终态行，比较R全部字段以及N正常结束后的全部字段，检查原R POST均1、场景组合无遗漏。通过结果：[matrix-audit.json](matrix-audit.json)、[矩阵总结果](late-error-edge-01/results.json)、[demo](late-error-edge-01/demo/edge/result.json)、[development](late-error-edge-01/development/edge/result.json)。

## 本轮实际命令与结果

以下均由新的[run_check.py](run_check.py)按顺序运行，使用锁定Python环境，UTF-8日志；npm用本轮新空user/global配置及独立cache，未安装或升级依赖。每项真实原命令/开始结束时刻/退出码见对应`*-command.json`。

| 本轮实际执行 | 结果与证据 |
| --- | --- |
| `npm.cmd --prefix frontend test` | **380通过，0失败/跳过**，包含44项结束模型检查（原18+新增26），不重复相加。[frontend.log](frontend.log) |
| `npm.cmd --prefix frontend run build` | exit0，产物指纹与修复交付一致。[build.log](build.log) |
| 原首评模型/Edge触发过程在新文件重跑 | POST/GET模型及真实同源Edge均通过修后预期；不是只复用开发结果。[original-model.log](original-model.log)、[original-edge.log](original-edge.log) |
| `uv run --frozen python evidence/acceptance/2.4/repair-01/run_browser.py --output evidence/reviews/2.4/round-02/late-error-edge-01` | **demo/development各18场景通过，共36**，原R不重放、N保持及正常结束、当前原ID入口、第三连接核对。[late-error-matrix.log](late-error-matrix.log) |
| `uv run --frozen python scripts/verify_end_registration_runtime.py --output evidence/reviews/2.4/round-02/end-runtime-01` | **两模式及各自重启通过**，普通主链、焦点/窗口/未知/晚成功/身份变化及持久化。[end-runtime.log](end-runtime.log)、[results.json](end-runtime-01/results.json) |
| `uv run --frozen python -m pytest backend/tests/test_end_registrations.py backend/tests/test_end_registrations_concurrency.py backend/tests/test_end_registrations_continuity.py --ignore=backend/tests/test_git_checkout.py -q -s` | **35通过**，含真实双结束/结束与创建、失权先后、原ID/归属/CSRF、BUSY与故障回滚、self终态身份维护；公共隔离blocked为空。[backend-end.log](backend-end.log) |

原失败触发、正向对照和必要回归均实际执行，以上本轮验证没有失败/修复循环。Python3.14.5、SQLite3.50.4；真实稳定Edge158.0.4370.45/CDP（headless自动验证，不是A亲手验收），矩阵1280×720/100%；原2.4回归还执行1440px及900px窄窗。

临时环境仅限新`.analysis/review-isolated-*`：复制现行源码/迁移/构建、随机虚构测试口令、MockSMTP并禁止真实SMTP。本人预检环境未操作；本轮验证服务均随包装器结束停止，临时业务库清理。个人库/个人凭据访问0、真实邮件0、AutoDL操作0。正常收尾提示和系统不控制/检测/证明资源释放的边界未改。

## 关闭决定与剩余义务

**R24-01按原编号关闭。** 依据是本轮独立重跑原失败反例、正向对照与相关回归符合预期，而非开发自检或摘要声明。修复涵盖异常/成功的代次和现存上下文校验，没有误清当前未知结果能力、没有自动重放、没有误结束或继续阻塞新N。本轮没有新增patch/decision-needed；D22-01沿旧编号defer。

故事只追加本轮关闭接续，保留首轮问题原文及其当时未关闭勾选状态作为历史；首轮报告/开发交付/修复报告和失败历史不覆盖。最终记录见[final-state.json](final-state.json)，唯一有意修改的既有文件为故事未冻结评审记录；产品、构建、保护文件、索引和冲刺状态均保持本轮起始字节。

未执行/复用明确区分：

- **Git六项仍未执行，D22-01 medium/defer未关闭。** 固定0006_probe与现有迁移链重号、本模块的git add/checkout-index义务保持；本轮未运行这些命令，不暂存/提交/推送，不将指纹一致当检出通过。未来获明确隔离暂存授权后适配并实测。
- 本轮没有重跑658项全套后端、原NFR-2三类30轮、开发修复114项组合、原2.3/2.2完整浏览器脚本或本人环境八命令预检。后端/迁移及原脚本同字节；首轮独立658/30轮与原修复两模式前序回归按影响保留为既有证据，不称本轮新执行。本轮实际后端为35项，实际前端为380项。
- 2.5真实更新/结束两种先后、2.6修正、2.7停用/真实管理关闭及self保持、2.8启用不恢复/完整恢复、史诗3真实角色联动、最终全系统FR/NFR及外部价值继续对应故事，未默认通过。
- A人工验收/明确接受仍未执行，累计12条86点不变；R1—R3仍in-progress，2.4正式接受后才接续完整使用闭环及A效果评价。AI自动浏览器操作不代填M01—M15。
- 实验A仍观察至`2026-12-07T19:56:03+08:00`，不结算最终返工次数。R24-01为2.4接受前修复，本轮未证实影响已接受1.7/2.1原缺陷，不计入其done后返工；后续如有证据按原口径继续追踪，不预填最终0。

请将本报告交回原2.4开发聊天接续本人检查准备；不因技术关闭直接标done或开始2.5。评审者到本轮为止仍未参与产品修复。

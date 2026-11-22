# 跨课题组服务器资源使用登记与协调系统

T-01应用基础已于2026-11-22经复审通过并由A明确接受，接受记录时间21:04:04 +08:00。首轮1项P2需修改的历史保留，修复后第二轮通过并关闭；人工M-01—M-08逐项完成。仅交付运行准备页、连接/迁移/配置、JSON/CSRF及同源基础；注册、登录、申请和管理员引导均未实施。没有合法head，所以当前使用**显式bootstrap**；正常development/demo拒绝启动是正确结果。T-01不计用户故事点，本轮不开始1.1。

## 第一次启动（Windows PowerShell）

先安装本机工具种子：Python 3.14.5、uv 0.13.9、Node 24.16.0（npm 11.13.0）。不需要安装BMAD才能运行应用。以下所有命令从项目根执行：

```powershell
Set-Location 'D:\UserData\Documents\ChatGPT\软件工程项目'
uv sync --frozen --group dev
npm.cmd --prefix frontend ci
uv run python backend/manage.py configure-local
uv run python backend/manage.py init-db
npm.cmd --prefix frontend run build
uv run python backend/manage.py serve --mode bootstrap
```

打开 **http://127.0.0.1:8000/**，应看到“运行准备”“应用基础已连接”“当前为初始化准备模式”和“邮件依赖未配置”。点击“重新检查”应恢复相同连接结果。**没有注册、服务器或管理按钮是本阶段的正确范围。** 深链接 http://127.0.0.1:8000/setup 刷新也可打开；`/api/missing`和`/assets/missing.js`返回JSON404。终端按Ctrl+C停止。

`configure-local`只在首次运行：在已忽略的`instance/config.toml`生成两个独立随机秘密，不输出秘密；重复执行退出1并拒绝覆盖，已有配置时跳过此步。`init-db`只创建`schema_migrations`，重复执行显示本次迁移0；它不会创建账号或head。构建产物`frontend/dist`被忽略，不加入Git，源码修改后需要重新构建。源码演示包应带锁并按上面的构建命令生成产物。

## 开发两终端

终端一从项目根执行：

```powershell
uv run python backend/manage.py dev --mode bootstrap
```

终端二从项目根执行：

```powershell
npm.cmd --prefix frontend run dev
```

只打开 **http://127.0.0.1:5173/**。Vite将相对`/api`代理到本机5000端口，Flask调试器关闭，所有进程只监听127.0.0.1。不要把Vite启动当成Waitress演示。若5000占用，终端一加`--port 5001`，终端二先设置`$env:BACKEND_PORT='5001'`；Vite默认5173严格占用检查，亦可`run dev -- --port 5174`，浏览器使用实际端口。演示可用`serve --mode bootstrap --port 8001`改端口。

## 配置与正常模式边界

后端先读固定的`instance/config.toml`，再读同名进程环境变量，代码内测试覆盖仅用于测试。`.env.example`是脱敏键名示例，**应用不自动读取.env**；TOML示例见[config.example.toml](config.example.toml)。`DATABASE_PATH`相对项目根解析，默认`instance/app.sqlite3`，不放前端目录或网络共享盘。必需秘密缺失、过短、相同或仍是占位符会拒绝。两个秘密需长期保留；改动会分别影响会话/未完成验证流程。

SMTP_HOST/PORT/TLS_MODE/USERNAME/FROM/APP_PASSWORD均未配置。后续按QQ账号实际TLS/端口设置，在本机`instance/config.toml`填写；授权码不要发到聊天、截图、日志或Git。T-01只有配置入口，尚无真实邮件发送实现，即使填写配置也只提示“发送能力尚未交付”。测试只使用MockSMTP，没有真实发信。

`test`必须显式设置，工厂先分配临时文件库和模拟SMTP，忽略传入的真实数据库目标/发送通道且强制CSRF启用。`bootstrap`目前只交付运行准备和CSRF基础；原公共/本人步骤随对应故事加入。无head时`development`和`demo`均退出1，不能为启动成功改掉保护。T-02须在1.1—1.3之后按原契约建立合法head，才可进入正常模式；本任务没有该命令。未来demo还必须存在前端构建。

## 迁移和故障处理

停掉所有应用进程后，**单个终端串行**执行`uv run python backend/manage.py init-db`。迁移按连续编号校验SHA-256，校验已有脚本与SQLite user_version；后续旧库升级先用SQLite backup写同目录带UTC时刻的`.bak`，整批DDL/版本元数据在显式事务中共同提交或回滚。不要改已应用脚本、手工改版本或删库来“修好启动”。此阶段迁移链仅0001，测试中的探针升级不属于业务表。

结构不一致、脚本失败或库损坏时，保存原库/备份和错误，停止正常服务并核对迁移。恢复须在停服后先备份当前状态，将已有备份恢复到另一本机路径，用该路径运行校验并核对当期业务关系后再切换DATABASE_PATH。T-01只验证元数据备份/恢复；账号、head和登记的真实恢复验收按后续故事接续，尚无全业务恢复命令。

编号迁移由根`.gitattributes`的`/backend/migrations/*.sql text eol=lf`固定Git提交规范化与后续检出为LF，覆盖后续同目录SQL，不改全局`core.autocrlf`。迁移仍严格计算原始字节SHA-256，SQL内容、空白或注释被改动也会拒绝。请编辑器保存SQL为UTF-8/LF；属性不会立即改写已存在的CRLF工作区文件，`.gitattributes`必须与源码一起交付。当前0001本来就是LF，现有本机库保存相同摘要，无需改SQL或库。将来如遇已有CRLF工作区，先保存本地改动并核对原始LF文件/库摘要，再重新检出对应的已核验版本；不要直接批量转换历史脚本、运行`git add --renormalize .`或改库摘要掩盖异常。仅凭本属性不能保证兼容历史上用CRLF摘要初始化的数据库；本次未发现该类库，也未自动转换任何库。

真实Git隔离仓库回归入口：`uv run --frozen python -m pytest backend/tests/test_git_checkout.py backend/tests/test_migrations.py -v -s`。它实际执行Git入库过滤和`checkout-index`，验证旧库跨检出、后续CRLF迁移转LF、原始摘要不变及真实修改拒绝；不对主项目暂存或提交。首轮“需修改”、[fix-001修复](evidence/reviews/T-01/fix-001/report.md)、[第二轮复审通过](evidence/reviews/T-01/round-02/report.md)及[A人工接受](evidence/acceptance/T-01/manual-acceptance.md)分别保留，不将后续通过倒改为首轮通过。

## 实际验证与人工验收

```powershell
uv run --frozen python -m pytest -v
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
uv run python scripts/verify_runtime.py --edge --output .analysis/t01-local-check
# 干净目录复现（会复制必要源码到.analysis并安装各自隔离依赖）
uv run python scripts/verify_runtime.py --clean --edge --output .analysis/t01-clean-check
```

运行脚本会启动并停止它创建的本机进程，使用专用临时库，不触碰个人库或发信；`--edge`使用已安装Edge的独立临时配置和无界面模式。证据输出路径每次使用新目录，以保留失败/修复重测。工具安装和依赖下载需要网络。

本机应用程序控制曾阻止干净环境新生成的`pytest.exe`启动（os error 4551），所以采用相同已锁定pytest的`python -m pytest`入口；不关闭或修改系统策略。

当前收口结论见[最终验收交付](evidence/acceptance/T-01/closeout.md)、[人工操作与明确接受](evidence/acceptance/T-01/manual-acceptance.md)和[交接记录](evidence/reviews/T-01/handoff.md)。原[首次交付报告](evidence/acceptance/T-01/report.md)保留送评审时点的事实；实际安装/构建/38项后端、4项前端和两轮评审分别留证，不把旧报告的“待验收”解释成当前状态。当前CONCERNS、SMTP真实条件、T-02及1.7/2.1实验冻结继续保留；业务故事全为backlog，本轮不进入下一任务。准确待提交路径见[commit-paths.txt](evidence/acceptance/T-01/commit-paths.txt)，提交命令见[Git交付说明](evidence/acceptance/T-01/git-delivery.md)；尚未暂存、提交或推送。

## 原规划阶段资料（历史背景）

本仓库用于 BMAD 课程作业。题目为“跨课题组服务器资源使用登记与协调系统”。产品简报与PRD均已由本人批准，UX及架构文档已定稿；业务实现和验收留待后续阶段。

## 规划阶段进度记录

- Git、Node.js、npm、Python 和 uv 已验证可用。
- BMad Core 和 BMad Method 均已安装，版本固定为 **6.12.1**。
- 已集成 Codex，安装了 29 个技能。
- BMAD 的聊天语言和文档语言均为中文。
- 本地 Git 仓库已初始化，主分支为 `main`。
- 当前采用逐步确认的操作方式，不启动并行子 agent。
- 产品简报已于 2026-11-20 由本人最终确认，状态为 `approved`。
- PRD已于2026-11-21由本人最终批准，状态为 `final`；收口规则已纳入，已顺序核对输入及检查文稿，没有独立或并行评审。
- UX两份主文已于2026-11-21整理为`final`，包含12种页面、权限与异常、共用组件，以及本人选定的深蓝/蓝紫配色和左侧文字导航；按D-066补充两页静态参考并顺序完成完整性、权限异常及视觉检查。UX中确认的两项业务补充已按D-045、D-052回写PRD。文档定稿和检查不代表已做用户测试或业务验收。
- 已辨认三个业务方向、十二类候选完整目标，正式史诗和故事尚未拆分，课程数量未记为最终达标；他人使用价值、管理员参与及持续更新意愿仍未验证。
- 架构采用Vue3、Flask分层单体、sqlite3/SQLite、签名Cookie加当前权限核验、本机统一提供及QQ SMTP。七条实质ADR、数据/接口/测试/运行契约已形成；按D-080授权补齐验证码重发失败规则并同步PRD/UX，D-082为用户密码实质修改，工时最新按D-086三周多且不确定记录。全部顺序执行，无独立或并行评审。

环境历史记录见 [evidence/environment.txt](evidence/environment.txt)，本轮版本观察在架构目录。PRD及架构的应用验证条件是计划，不是通过结果；尚未实现业务代码或开展应用验收。架构阶段只在临时数据库核对SQLite机制，未替代NFR；历史环境与当前PATH可能不同。

## 架构设计

| 材料 | 路径 |
| --- | --- |
| 架构交付入口 | [架构README](_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/README.md) |
| 主文与七条ADR | [ARCHITECTURE-SPINE.md](_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/ARCHITECTURE-SPINE.md) |
| 数据、权限、事务、邮件和接口 | [technical-contract.md](_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/technical-contract.md) |
| 测试与两项NFR | [verification-plan.md](_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/verification-plan.md) |
| 后续本地启动合同 | [local-runbook.md](_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/local-runbook.md) |
| 顺序检查报告 | [validation-report.md](_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/validation-report.md) |

## UX与静态参考

| 材料 | 路径 |
| --- | --- |
| UX交付与检查入口 | [UX README](_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/README.md) |
| 统一视觉规则 | [DESIGN.md](_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/DESIGN.md) |
| 页面、流程、权限与状态 | [EXPERIENCE.md](_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/EXPERIENCE.md) |
| 选定服务器详情静态参考 | [server-detail.html](_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/mockups/server-detail.html) |
| 确认与降级提醒静态参考 | [dialog-states.html](_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/mockups/dialog-states.html) |
| 管理主页面静态参考 | [management-home.html](_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/mockups/management-home.html) |
| 成员资格页静态参考 | [membership.html](_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/mockups/membership.html) |
| 三项顺序检查报告 | [validation-report.md](_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/validation-report.md) |

静态参考数据为虚构，用户选图、文稿或渲染检查不等于原型操作、用户测试或功能验收。真实参与、邮件、工时及技术细化等事项见EXPERIENCE末节。

## PRD与过程材料

| 材料 | 路径 |
| --- | --- |
| 已批准的PRD | [prd.md](_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/prd.md) |
| 选项影响、证据及十二目标承载分析 | [addendum.md](_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/addendum.md) |
| 逐轮过程记录 | [.memlog.md](_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/.memlog.md) |
| 记忆审计及四份输入核对入口 | [memlog-audit.md](_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/memlog-audit.md) |
| 七维质量检查 | [review-rubric.md](_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/review-rubric.md) |
| 顺序结构与文字检查 | [editorial-review.md](_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20/editorial-review.md) |

## 产品简报与过程材料

| 材料 | 路径 |
| --- | --- |
| 已确认产品简报 | [brief.md](_bmad-output/planning-artifacts/briefs/brief-软件工程项目-2026-11-20/brief.md) |
| 事实细节、范围比较与课程评估 | [addendum.md](_bmad-output/planning-artifacts/briefs/brief-软件工程项目-2026-11-20/addendum.md) |
| 逐轮事实、假设与决定 | [.memlog.md](_bmad-output/planning-artifacts/briefs/brief-软件工程项目-2026-11-20/.memlog.md) |
| 人工判断与关键取舍 | [decision-log.md](decision-log.md) |
| 顺序文档检查与记录审计 | [editorial-review.md](_bmad-output/planning-artifacts/briefs/brief-软件工程项目-2026-11-20/editorial-review.md) |

## 目录说明

| 路径 | 用途 |
| --- | --- |
| `_bmad/` | BMAD 安装文件、配置、脚本和工作流目录 |
| `.agents/skills/` | Codex 使用的 BMAD 技能入口 |
| `_bmad-output/` | 产品简报及后续 BMAD 产物的输出目录 |
| `evidence/` | 实际环境检查和后续验证证据 |
| `BMAD作业_单人逐步操作手册.md` | 本地提供的课程操作指南，不代表其中的任务已完成 |

## 复现 BMAD 开发环境

1. 准备 Git、Node.js（包含 npm/npx）、Python 和 uv，已验证版本见环境记录。
2. 在项目根目录运行指定版本的安装命令：

   ```powershell
   npx.cmd bmad-method@6.12.1 install
   ```

3. 核对安装目录；选择官方 BMad Method 模块和 Codex 集成。聊天与文档语言选中文，不安装额外社区模块和旧版兼容技能。
4. 安装完成后，让 Codex 读取 `.agents/skills/bmad-help/SKILL.md`，核对安装记录和实际工作流入口。

`_bmad/config.user.toml` 和 `_bmad/custom/config.user.toml` 属于本机个人配置，已被 Git 忽略。重建环境时应重新填写称呼和语言等个人选项。

教师讲义 `BMAD讲义+作业.pptx` 和临时分析目录 `.analysis/` 仅保留在本机。项目范围确定并完成实现后，再补充应用启动、测试和验收方法。

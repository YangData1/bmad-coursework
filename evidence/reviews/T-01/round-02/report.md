# T-01 首轮 P2 修复复验报告

日期：2026-11-22，Asia/Shanghai（+08:00）。对象：`T01-REVIEW-001` 及其修复引入的回归风险。结论：**本次复验通过，该问题关闭；未发现新的需修改问题。首轮仍为“需修改、首轮不通过”。** 本报告不代表 A 人工接受或 T-01 整体验收完成。

## 输入与保护

先完整读取根 AGENTS.md、现行 project-context、最新 handoff、[fix-001 修复交接](../fix-001/report.md)，并复核原 T-01 完成条件、原运行合同、首轮发现和对应证据。规则刷新提案仍未生效。本轮继续顺序执行，无子 agent。

Git 基线及 HEAD 均为 `45a61b4e83479b87593f5ac55a09a184e71625b2`，代码仍为未提交工作区。先另存最新交付 manifest、原完整 patch 及修复增量，再逐项核对：交付 manifest 的 **213 个文件无修改、无缺失、无新增漂移**（manifest 自身按其约定排除）。随后另行生成包含全部未跟踪文件的完整输入，**214 个文件、15743 行**，没有调用会覆盖旧快照的捕获脚本主入口。

- [preflight.json](preflight.json)：原始交付指纹、比较结果、首轮和受保护文件的输入指纹、主项目索引及 Git 配置。
- [review-input.zip](review-input.zip)：本轮完整 patch、manifest、修复增量及已封存的开发方快照。
- 完整 patch SHA-256：`050c787b42d44507d00264d2530a96b9591ae4354794612206db17b08d0305a9`，与开发方最新完整 patch 字节相同。
- 原应用、前端、迁移及依赖相关的 27 个文件与首轮相同；新增运行行为只由 `.gitattributes` 中 `/backend/migrations/*.sql text eol=lf` 提供。另新增真实 Git 测试、运行复制/差异捕获工具的一行适配及说明/追踪。

本轮不修改业务代码、测试套件、Git 属性、现有规格/跟踪、原交付或首轮记录，只新增本目录与忽略的 `.analysis/t01-review-round-02/`。问题关闭记录另存 [finding-resolution.json](finding-resolution.json)，不将首轮历史中的 open/changes_requested 改写成通过。

## 独立针对性复验

本轮使用 [verify_fix.py](verify_fix.py) 独立构造隔离 Git 仓库，实际执行 `git add` 的 clean 过滤和 `checkout-index`；未依赖开发方测试 helper，也未用手工替换换行冒充检出。所有后端应用文件、manage.py 和 SQL 都来自该真实检出；静态产物取自本轮新干净构建。没有在主项目暂存或创建提交，未修改全局 Git 配置。

直接使用**原有本机 `instance/app.sqlite3`**，没有改成新建库/临时 fixture。该库只有结构元数据，无业务表；验证前后均按只读查询核对元数据，并比较整个数据库文件 SHA-256。

| 验证 | 预期与本轮实际结果 |
| --- | --- |
| `autocrlf=true/input/false`，均设置 `core.eol=crlf`，交付属性启用 | 三种情况下源 SQL、Git blob 和实际检出文件逐字节相同，CRLF 数均为 0。三者摘要均为原 LF 摘要；真实索引属性明确为 text=set、eol=lf |
| 三份检出源码访问同一路径原库 | `validate` 均为版本 1；CLI `init-db` 均退出 0、本次迁移 0；应用工厂均启动并返回 schema_version=1 |
| 真实 Waitress 启动原库 | 使用 `autocrlf=true` 的真实检出后端启动 bootstrap。`/`、`/setup`、`/api/system/status` 均 HTTP200；状态为 bootstrap/版本1。验证进程已停止 |
| 无属性负向对照 | 同样真实 Git 操作检出 6 个 CRLF，摘要变为首轮复现的 CRLF 值；原库校验、`init-db` 和 bootstrap 启动均拒绝。证明测试确实覆盖了原问题 |
| 对已应用 SQL 追加注释 | 仅改隔离检出文件。`validate`、`upgrade` 都抛出“结构版本或迁移脚本校验值不一致”；CLI `init-db` 和启动均退出 1 |
| 对已应用 SQL 修改真实 DDL | 将隔离文件中的 `version > 0` 改为 `version > 1`；同样四条路径全部拒绝，不更新旧库摘要 |
| 恢复隔离文件原字节 | 原库再次通过应用启动，schema_version=1 |
| 原无 head 边界 | 检出后的 development/demo 两模式仍退出 1，明确拒绝正常运行；未创建默认账号或管理员 |

完整结果：[targeted-results.json](targeted-results.json)，相邻日志分别保留三种检出的零迁移/工厂结果、Waitress 启动、无属性拒绝和两种篡改拒绝。独立实验于 `2026-11-22T20:15:40+08:00` 开始，脚本退出 0；其中预期拒绝没有被算作意外失败。

原 SQL 摘要始终为：

```text
fc28bbd44dded621be394b718b1003d31692d46f5bcfc387059cc77140b2c115
```

原库复验前后文件摘要均为：

```text
f1e90bf07b077c5388594cc9e421ed076e1c10bfcf8a9cec5d6d909065f275d4
```

原 `schema_migrations` 行、script_hash、applied_at、user_version=1 及表清单都保持；主项目 SQL 的字节也保持。未删除库、替换库或写入新的已应用摘要。

## 回归核查

本轮实际运行：

```powershell
uv run --frozen python scripts/verify_runtime.py --clean --output .analysis/t01-review-round-02/runtime
uv run --frozen python .analysis/t01-review-round-02/verify_fix.py
```

第一条于 `2026-11-22T20:13:45+08:00` 完成，退出 0。新干净目录中锁定 uv/npm 安装、Vue 构建、**38 项后端测试及 4 项前端测试全部通过**。其中新增 6 项真实 Git 用例实际执行，包含三个 autocrlf 参数、无属性负向对照、CRLF 输入规范化、实质改动拒绝，以及未来 0002 探针迁移/备份；原迁移失败回滚、外键/关闭、CSRF、test 隔离及正常模式保护等用例继续通过。

Vite 相对 API 代理、真实 Cookie/CSRF、JSON404；Waitress 页面/JS、深链接、API/静态错误及两次重启的持久化核对均通过。证据：[runtime/runtime-results.json](runtime/runtime-results.json)、[后端测试](runtime/clean-pytest.log)、[前端测试](runtime/clean-frontend-tests.log)、[构建](runtime/clean-build.log)，其余命令日志在同目录。

静态检查确认：迁移器继续使用原始字节 SHA-256 严格校验，没有引入忽略注释/空白、双摘要兼容、自动重写数据库或删库分支；运行工具带上属性，捕获工具纳入属性，均符合原 T-01 和 PC-16。本轮没有确认修复引入的回归问题。

## 结论边界与历史保留

关闭依据仅适用于本项目当前已验证的 LF 脚本和原 LF 摘要数据库，以及此后携带该属性进行的正常 Git 入库/检出。属性不会即时重写既有 CRLF 工作区、历史 CRLF blob，也不会自动兼容历史 CRLF 摘要库；开发方 README 已明确这些边界，本轮未把它们写成已迁移通过。

本轮未重新执行 Edge 视觉操作（前端无改动），未配置或发送真实邮件，未替代 A 人工验收。T-02、后续业务、NFR 业务矩阵及被冻结的候选仍未进入实施。T-01 不标 done/已验收，不提交或推送 Git。

首轮全部 **41 个文件**、开发方 fix-001 和原验收证据、现有交付文件、根规则、epics、原生状态、获批计划基线、主项目 Git 索引、无关日志及 Git 配置的最终保护结果见 [final-checks.json](final-checks.json)。本轮文件指纹另存 `artifact-manifest.json`。

后续如需重跑独立脚本，先为新一轮创建单独输出目录并运行 `verify_runtime.py --clean` 生成该目录的 `runtime/`，再复制脚本到该新目录运行；不重写本轮结果。脚本固定核对本轮原库指纹，未来原库合法变化后须重新核对前置，不能为让测试通过而直接更改旧证据。

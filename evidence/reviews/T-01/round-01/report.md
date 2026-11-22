# T-01 首次新评审记录

评审日期：2026-11-22，Asia/Shanghai（+08:00）。结论：**需修改，1 项 P2 / medium 问题；首轮不通过**。问题尚未修复。本记录保留首次结果；修复后的验证应另存后续记录，不将本轮改为首轮通过。

本轮使用已安装的 `bmad-code-review`，由新的评审聊天顺序执行，无子 agent。只评审 T-01，不修改应用源码、迁移、配置、依赖锁或测试套件，不实施修复。本轮新增的 `probe_review.py` 是独立评审证据，只操作临时数据，不是应用测试或业务交付。A 人工验收未执行、未代填、未标完成。

## 发现 T01-REVIEW-001：Git 换行符转换会使已应用迁移的校验失败

- **优先级与处理：** P2 / medium，`patch`，待修复。没有需要重新决定业务范围的事项。
- **位置：** [backend/app/data/migrations.py:25](../../../../backend/app/data/migrations.py#L25) 读取原始字节，第 26 行直接计算 SHA-256；第 41—42 行将其与已应用摘要严格比较。`0001_schema_metadata.sql` 当前使用 LF，仓库没有对该文件设置 `text/eol` 属性，当前 `core.autocrlf=true`。
- **依据：** 原 T-01 完成条件 1/3、AD-3、R§1/3/5、PC-16 要求锁定源码可复现、原库可以沿编号链升级、正常检出及维护不能要求删库。严格拒绝真正改动过的已应用脚本是正确保护；这里触发拒绝的只是 Git 对换行符的转换。
- **触发与实际结果：** 用当前 LF 脚本初始化临时库；在另一个隔离 Git 仓库中，仅写入该脚本的 blob，再以真实 `core.autocrlf=true` checkout filter 输出同一脚本，全程不暂存、不提交。LF 数值内容不变，CRLF 数从 0 变为 6，摘要从 `fc28bbd44dded621be394b718b1003d31692d46f5bcfc387059cc77140b2c115` 变为 `65e6e90909134a66c37c05e04c9f45d8ca781d78c5f0570a08680e7b5a44867e`。使用检出后的迁移链验证同一库，实际抛出“结构版本或迁移脚本校验值不一致。”
- **影响：** 现有开发库或备份若记录 LF 摘要，之后按当前 Git 设置检出源码，应用工厂的 `validate()` 与 `init-db` 都会拒绝，无法沿 README 启动或升级。新目录从零建库可以通过，所以现有“干净复制后测试通过”不能排除这个问题。评审没有改动实际仓库中的 SQL 或个人数据库。
- **证据与复现：** [targeted-results.json](targeted-results.json) 的 `line_endings` 字段；[验证脚本](probe_review.py) 最后一个隔离 Git / SQLite 实验。项目根可执行 `uv run --frozen python evidence/reviews/T-01/round-01/probe_review.py`，但该脚本会重写同目录结果；本轮原证据应保留，复验时先复制脚本到新目录再运行。
- **建议修正和复验：** 固定编号 SQL 的 Git 换行符（例如使用 `.gitattributes` 保证 LF），保持现有 LF 摘要的兼容性及对实质修改的拒绝。补充“已初始化库＋经过真实 Git checkout 过滤的脚本”的启动/升级回归，并继续验证故意修改已应用脚本仍被拒绝。本轮仅记录建议，没有执行修改。

没有确认第二个需要修改的问题，不补造问题数量。

## 范围、来源与代码状态

基线与当前 HEAD 均为 `45a61b4e83479b87593f5ac55a09a184e71625b2`，实现全部在未提交工作区。评审范围包含新增、未跟踪源码、配置、测试和锁文件，没有仅用普通 `git diff`。本轮输入共 **127 个文件，文本 +4475 / -10，完整 patch 5282 行**；截图以二进制路径与 manifest 指纹核对。

完整读取根 `AGENTS.md`、现行 `_bmad-output/project-context.md`、handoff、原交付报告、epics 原 T-01/T-02 边界、架构主文、technical-contract、local-runbook、verification-plan、T-01 执行规格，并对照正式 DESIGN、跟踪变更与度量口径。规则刷新提案只作核对，未用来替换现行规则或降低完成条件。

- 评审输入：[review-input.zip](review-input.zip)，内含完整 patch、评审 manifest、从首次工具输出恢复的原 manifest 指纹、比较结果与 preflight。
- 完整 patch 的 SHA-256：`74ac902b0ed516151a8a59aef3bc0aa7cdb76d929405c889550d9a0e24ea795c`。本机展开件仍在 `.analysis/t01-review-round-01/reviewed-complete.patch`。
- [reviewed-manifest.json](reviewed-manifest.json) 的 SHA-256：`fc50c0e6ef06b16ac64eb13fee2fcaf93daa9a34d38242f512085adbddc94700`。它是评审开始时的交付状态；后来增加的本轮记录及执行规格中的评审事项不冒充原交付内容。
- [verification-summary.json](verification-summary.json) 保存真实聊天 ID、版本、差异统计与首轮结论。

## manifest 保存顺序偏差及补救

**评审方操作偏差，不能归为开发方代码缺陷：** 首次归档命令使用 `ZoneInfo('Asia/Shanghai')`，因该 Windows Python 未安装 tzdata，在写入归档前失败；评审方错误地继续执行了 `capture_review.py`，覆盖原 manifest 和旧 patch。旧 patch 未能在首次覆盖前另存，不声称已做到原始字节事先归档，也不据此证明旧 patch 本身是否新鲜。

覆盖前已经成功完整读取旧 manifest。本轮从这次工具输出逐条转录恢复全部 **126 条原文件指纹**，见 [observed-delivery-manifest.json](observed-delivery-manifest.json)。与重生成 manifest 及实际文件逐项比较：**修改 0、缺失 0、新增 0**，126 条全部一致，见 [manifest-comparison.json](manifest-comparison.json)。这恢复了原交付 manifest 与当前文件的变化判断依据，但不将转录文件称作覆盖前成功归档的原始文件。

随后成功保存当时 manifest、patch、比较结果及保护文件指纹，才再次执行 handoff 的捕获命令；前后 patch 字节完全相同，均为上述 SHA-256。详见 [preflight.json](preflight.json)、[capture-final.log](capture-final.log)。无关误生成日志保持原样；根规则、原 epics、原生状态和获批冲刺基线与 Git 基线内容一致。没有暂存、提交或推送。

## 本轮实际验证

项目根运行以下命令，均退出 0；结果是本轮重新执行的结果，并非照抄开发方报告：

```powershell
uv run --frozen python scripts/verify_runtime.py --clean --edge --output .analysis/t01-review-round-01/runtime
uv run --frozen python .analysis/t01-review-round-01/probe_review.py
```

第一条于 `2026-11-22T19:43:08+08:00` 完成。第二条于 `2026-11-22T19:48:09+08:00` 执行；其中换行符问题是被记录的实际失败情形，脚本退出 0 只代表实验完成，不代表所有预期行为通过。

| 核查 | 本轮实际结果及证据 |
| --- | --- |
| 干净依赖安装与构建 | `uv sync --frozen --group dev`、`npm ci`、Vue 构建成功；见 [runtime](runtime/runtime-results.json) 同目录的安装与 build 日志 |
| 原有测试 | 后端 **32 passed**，前端 **4 passed**；[pytest](runtime/clean-pytest.log)、[前端测试](runtime/clean-frontend-tests.log) |
| 开发与构建同源 | Vite 代理、实际 Cookie/CSRF、JSON404；Waitress 提供真实 JS 和 `/setup` 深链接，两次重启后元数据不变；[运行结果](runtime/runtime-results.json) |
| 无 head 正常模式 | demo 实际退出 1，提示合法唯一主管理员前置；[拒绝日志](runtime/normal-mode-no-head.log)。development 的同类拒绝由实际重跑的后端用例覆盖 |
| Edge | 新的无界面 Edge 158.0.4370.33，Vite 和 Waitress 两路径；1280×720、1440×900、640×720，Enter、失败/恢复、CSRF/无持久存储检查通过；[同源结果](runtime/edge-results.json)、[开发结果](runtime/dev-edge/edge-results.json)。另查看本轮 1280 与 640 截图，没有据此代填人工验收 |
| 额外 CSRF | POST/PUT/PATCH/DELETE 各自缺失、错误、有效 token 为 422/422/200；其他会话重用 token 为 422；[针对性结果](targeted-results.json) |
| 异常与连接 | 真实请求中写入后注入异常，响应为脱敏 JSON500；独立读取确认回滚，5 个成功/异常请求连接均已显式关闭；同上 |
| 迁移与恢复 | 另路径恢复备份后可校验原 v1 元数据；空库整条迁移中途失败，包含元数据表在内的 DDL 均回滚，user_version=0；同上 |
| 锁与秘密 | 16 项 Python、69 项 npm 依赖条目的来源及完整性字段核对通过。原始本机两项随机秘密逐字节扫描交付 126 文件，无命中，不输出秘密；[摘要](verification-summary.json) |
| 差异卫生 | `git diff --check` 通过；此命令只用于跟踪文件的空白检查，未用来代替包含未跟踪文件的完整评审 |

## 原 T-01 完成条件的判断

1. **干净安装、开发代理及 Waitress：当前副本验证通过，但尚有本轮发现的 Git 检出后运行/迁移可复现问题。** `verify_runtime.py` 的 clean 分支使用 `shutil.copy2/copytree`，复制时保留当前 SQL 换行符；其成功结果无法覆盖 Git checkout 的差异。这是本项问题原有测试仍通过的原因。
2. **bootstrap/test/正常与配置：本轮适用检查符合预期。** test 在读取个人 TOML 前分配临时文件库并装配 MockSMTP；CSRF 开启。bootstrap 当前只有运行准备及 CSRF/status；未配置邮件如实提示，没有真实发信。
3. **编号迁移/连接：事务、外键、回滚、备份及关闭的已检查路径符合预期；跨 Git 检出的摘要稳定性未满足。** 不建议删除库或放松真实脚本变更保护。
4. **范围与 head 边界：符合当前阶段。** 实际迁移只有 `schema_migrations`；没有账号、清单、登记、任免或引导业务。无 head 的正常两模式拒绝，bootstrap 未提供共享/管理业务；隔离测试的最小 head/FK 探针不被当作业务交付。

没有把尚未实施的登录版本、资格变化、验证码、真实 SMTP、NFR-1 共享内容矩阵、NFR-2 三类三十轮或 T-02 当作通过项；它们仍由原故事接续。开发方保留的三次失败与重测仍在原证据位置，本轮未改写。

## 技能适配与交接

已执行技能的配置解析、上下文/完整差异收集、实际验证、问题核实分级及结果保存。按用户明确指令覆盖默认并行子 agent、最低问题数量、再次确认、自动修复、自动 done 及进入后续故事。没有声称运行过独立并行评审层。配置的 on_complete 为空。

执行规格中仅增加未勾选的评审事项并追加本次记录；原始送评审文本保存在输入 patch 内。T-01 保持待修复/待后续复验，未标验收完成；A 接受仍待本人实际操作。后续应先处理 T01-REVIEW-001，再另存复验记录，不修改本轮首次结果。本轮不进入 1.1、T-02、1.7、2.1 或其他任务。

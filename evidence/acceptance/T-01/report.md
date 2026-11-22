# T-01交付、验证与验收记录

状态：实现已送评审，尚未通过新评审或A人工验收。准备任务，不计用户故事点。实际开工为**2026-11-22 18:34:24 +08:00，D1=2026-11-22**。本轮仅推进T-01，全程同一助手顺序执行，没有子agent。

## 输入、技能和代码状态

工作目录`D:/UserData/Documents/ChatGPT/软件工程项目`；分支main；开工及交付HEAD均为`45a61b4e83479b87593f5ac55a09a184e71625b2`。当前代码是该基线上的未提交工作区，不能用HEAD代替当前源码。完整文件及SHA-256见[manifest](../../reviews/T-01/manifest.json)，完整差异生成/交接见[handoff](../../reviews/T-01/handoff.md)。没有暂存、提交或推送。原无关未跟踪误生成日志保留，未修改或纳入T-01差异。

实际技能入口：[bmad-build/SKILL.md](../../../.agents/skills/bmad-build/SKILL.md)。按入口原样运行一次uv渲染命令，成功读取`_bmad/render/bmad-build/project-ad7df2caedf3/dbd125340f1603a1697d/workflow.md`及顺序步骤。用户的本次授权覆盖技能默认再审批、子agent/评审分派、自动done和本地提交；本轮采用开发自检，等待新的评审聊天。

完整读取根AGENTS、project-context、原T-01、当前冲刺计划/准备跟踪/原生状态、就绪报告和readiness-followup、架构主文/technical-contract/local-runbook/verification-plan及metrics-protocol。CONCERNS继续保留：容量尚无实证速度，实验设计和共同基线尚未冻结；没有阻止T-01的未满足故事前置。真实邮件条件在1.1验收前落实，指定head在T-02前落实，均未假报具备。

## 实际文件与版本

| 文件组 | 实际变更 |
| --- | --- |
| 根依赖/配置 | pyproject.toml、uv.lock、.python-version、.gitignore、.env.example、config.example.toml |
| backend | app工厂、config、api、responses、services/runtime、data连接/迁移、infrastructure/mail，manage.py；仅0001_schema_metadata.sql；隔离请求与迁移测试 |
| frontend | package.json/package-lock.json、Vite/HTML、Vue入口/Router/运行准备页、fetch/内存CSRF、StatusNotice及正式tokens、4项JS测试 |
| scripts | 真实进程/Edge验证和包含未跟踪文件的差异/指纹捕获 |
| 跟踪/交付 | README、T-01执行规格、当前计划D1、准备任务、决定D-127/D-128、会话/投入/问题记录、自检及全部真实证据 |

Python **3.14.5**，SQLite **3.50.4**；Flask **3.1.3**、Werkzeug **3.1.8**、Flask-WTF **1.3.0**、Waitress **3.0.2**、pytest **9.2.0**。后端传递依赖精确版本由uv.lock记录，实际安装16项。Node **24.16.0**、npm **11.13.0**、uv **0.13.9**；Vue **3.5.46**、Vue Router **4.6.4**、Vite **8.3.8**、plugin-vue **6.0.7**。没有额外运行时前端生态或TypeScript，没有使用create-vue，因此未增加创建工具依赖。浏览器为已安装Edge **158.0.4370.33**。

uv.lock SHA-256：`abefdb2af5833a29e57953900bffb50dd5e53ddf2b4c129753130a971420ba5c`；package-lock.json：`8c407b7fbd108d7cf584ad5ceef69b3cfef85a218146cff4aa682537e4c17b88`。全体文件指纹以交付manifest为准。

## 实际执行结果

| 事项/真实命令 | 实际结果与证据 |
| --- | --- |
| 项目根`uv sync --group dev` | 成功，生成.venv/uv.lock，安装16项；跨盘hardlink不可用后自动复制，未影响安装 |
| 项目根`npm.cmd --prefix frontend install` | 成功，新增37项，生成锁；npm报告0已知漏洞；未更新全局工具 |
| 首轮`uv run pytest -v`、前端test和build | 31项后端/4项前端通过，Vue构建成功；随后真实运行发现API兜底问题并增加1项回归 |
| 最终干净目录`uv sync --frozen --group dev`、`npm ci`、build | 全部退出0；日志在[clean-final](clean-final/runtime-results.json)同目录 |
| 干净目录`uv run --frozen python -m pytest -v` | **32 passed**，见[clean-pytest.log](clean-final/clean-pytest.log)；真实临时文件库/迁移/外键/CSRF，未关闭保护 |
| 干净目录`npm.cmd --prefix frontend test` | **4 passed**，见[前端日志](clean-final/clean-frontend-tests.log) |
| 开发Flask+Vite进程、实际页面JS及/api代理 | HTTP与Cookie/CSRF检查通过；额外以真实Edge操作Vite页，见[dev-edge](clean-final/dev-edge/edge-results.json) |
| Python3.14.5+Waitress3.0.2同源 | 两次启动均通过：真实Vue JS资源、/setup刷新、API/缺静态JSON404；停服再启后版本/摘要/应用时间不变，见[运行结果](clean-final/runtime-results.json) |
| 真实Edge自动操作 | 1280×720、1440×900及640×720 CSS像素/设备比例1；无整页横向溢出，Enter操作、网络失败/恢复、真实CSRF和无持久存储通过，见[Edge结果](clean-final/edge-results.json)与相邻PNG |
| 无head正常demo | 真实退出1，明确拒绝；这是满足边界的预期结果，见[拒绝日志](clean-final/normal-mode-no-head.log)；development同类拒绝由请求测试覆盖 |
| 项目本机README入口 | configure-local、init-db及127.0.0.1:8000上的Waitress实际成功；结果见[local-readme-check](local-readme-check/results.json)。验证后进程已停止，本机配置/库已准备，后续可直接执行serve --mode bootstrap |
| 配置秘密与SMTP | 本机生成独立随机密钥且不输出，重复配置拒绝覆盖；缺必要密钥拒绝、test夹带真实路径/通道仍强制隔离。真实SMTP未配置/未发信，MockSMTP仅在测试中使用 |

最终干净复现命令：`uv run python scripts/verify_runtime.py --clean --edge --output evidence/acceptance/T-01/clean-final`，真实退出0，结果记录于2026-11-22 18:51:52 +08:00。干净目录位于项目已忽略的`.analysis/t01-clean-20261122T105138582119Z`，没有复制.venv/node_modules/dist、个人配置、规划或真实数据。脚本在其独立环境重装锁、构建、测试，并显式使用bootstrap专用元数据库；不存在合法业务head，也没有绕过正常模式。

交付核对见[delivery-checks.json](delivery-checks.json)：33个应用/测试/运行验证源文件及依赖清单与最终干净副本字节一致；所有16项Python依赖及npm锁中的69项跨平台依赖条目已解析核对来源和完整性字段（本机npm实际安装37项）。根规则、原生状态和获批基线保持原样，Git暂存区未改，本机随机密钥未出现在交付文件中。

## 失败与修复重测（原证据保留）

1. [runtime-initial/failure.md](runtime-initial/failure.md)：首次脚本因`http()`遮蔽包名导致CookieJar属性错误，退出1；改为直接导入CookieJar。
2. [runtime-retest/failure.md](runtime-retest/failure.md)：未知API POST实际405，未按预期先验CSRF；补API兜底端点及请求回归，有效CSRF后JSON404，缺失/错误时422。`runtime-retest-2`重测成功。
3. [clean-reproduction/failure.md](clean-reproduction/failure.md)：干净目录安装/构建成功，pytest.exe被系统4551阻止，测试命令退出2；改用同一pytest的模块入口，不修改系统策略。`clean-reproduction-retest`成功，之后`clean-final`补齐开发路径的Edge验证并成功。

迁移故障/摘要不一致/无head/CSRF拒绝等是测试**预期拒绝分支**，与上述非预期失败分别记录。未把失败删掉或倒改成首轮全通过。

## 对照原T-01四项完成条件

| 原条件 | 已有证据/结论 | 剩余义务 |
| --- | --- | --- |
| 1. 干净锁安装、开发代理/构建同源、JSON/静态错误、Python/Waitress | clean-final安装/构建/进程/浏览器日志通过；当前已交付运行准备页可操作，无虚构业务页面 | 新评审、A按README真实操作；正常业务模式须等T-02合法head，本轮不伪造 |
| 2. bootstrap/test/正常边界、秘密/邮件 | 两模式无head拒绝测试，test临时库/MockSMTP/强制CSRF，密钥检查和脱敏日志；未配置邮件明确提示 | 真实SMTP及收信留给1.1；T-01仅配置入口 |
| 3. 编号迁移/校验/外键/关闭，仅元数据 | 空库、重复、探针旧版本备份/数据保持、DDL失败整体回滚、脚本变更和版本不一致拒绝、外键及连接关闭测试通过 | 将来业务表及完整账号/head/登记恢复按原故事接续，本轮不算全系统恢复验收 |
| 4. 无head显式bootstrap、普通服务拒绝、不提前业务 | 真实库只有schema_migrations，无账号/管理员/清单/登记；业务请求404，正常启动拒绝 | T-02和1.1—1.3保持未实施；bootstrap未来公共/本人步骤随原故事加入 |

上述为开发可验证条件的结果，**T-01整体验收仍未完成**。NFR-1真实共享读取矩阵、NFR-2三类30轮、注册邮件、实际head引导和全部业务AC本轮未执行，也不适用于当前仅基础的运行声明，后续必须履行。

## A人工操作记录（待填写）

从项目根按[README](../../../README.md)第一次启动；本机打开http://127.0.0.1:8000/，检查运行准备/连接成功/bootstrap/未配置邮件文字，点击重新检查；另开/api/missing及/assets/missing.js应看到JSON404，再启动开发两终端核对5173同样结果。无head用demo启动应被拒绝，不创建默认管理员。

人工操作日期：未执行。A实际结果：未填写。A是否接受：**待明确确认**。新评审结论：未执行。DOD-02/DOD-04尚未满足，未标done。完成这些步骤不自动授权下一个任务。

## 度量与维护边界

会话ID由实际CODEX_THREAD_ID取得，准备任务单列于work-sessions.csv；messages未可靠计数则留空。worklog记录实际观测区间；A个人有效劳动/外部等待未分别计时，不把AI会话墙钟耗时冒充个人工时或填猜值。metrics.csv没有业务故事行、没有首轮评审通过率和故事完成点数。问题记录不把同一修复重测重复计数。

AGENTS.md及project-context.md原文未改。主文§7要求首个应用环境后刷新，遵守先展示完整拟文并确认的维护约定，[完整候选正文](../../../_bmad-output/implementation-artifacts/project-context-t01-refresh-proposal.md)已另存；未经确认不替换生效规则。本轮停止在送评审/人工验收点，不以规则刷新待确认阻断已经授权的T-01实现。

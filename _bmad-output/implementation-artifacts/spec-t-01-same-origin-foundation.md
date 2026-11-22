---
title: 'T-01 建立首批业务可运行的同源应用基础'
type: chore
created: '2026-11-22'
started_at: '2026-11-22T18:34:24+08:00'
status: done
accepted_at: '2026-11-22T21:04:04+08:00'
route: dispatch
review_loop_iteration: 0
baseline_commit: 45a61b4e83479b87593f5ac55a09a184e71625b2
context: ['AGENTS.md', '_bmad-output/project-context.md']
---

<frozen-after-approval reason="本次用户明确授权原T-01范围内顺序实施">

## Intent

将已批准T-01从运行合同落实为可安装、启动、测试和复现的同源基础。唯一范围和完成条件是[原T-01](../planning-artifacts/epics.md#配套准备任务t-01建立首批业务可运行的同源应用基础)及架构配套契约，本文件只安排实现。

## Boundaries & Constraints

保持Flask/Vue3/JavaScript/Router4/Vite/sqlite3和锁定种子。只创建schema_migrations，不预建业务表。无head时显式bootstrap可运行当期交付；正常development/demo必须拒绝，无假账号或绕过。test强制临时文件库和模拟邮件。没有真实SMTP配置时明确报告；不发真实邮件。保留1.7/2.1冻结，不实施1.1/T-02，不修改规则文件，不提交或推送。用户要求全程顺序执行、仅新业务/架构取舍才提问，覆盖技能默认的再次审批、子agent与本轮独立评审。

## I/O & Edge-Case Matrix

| 场景 | 输入/状态 | 预期 |
| --- | --- | --- |
| 同源 | 显式bootstrap、已迁移/构建 | 页面和相对/api可达，开发代理及Waitress实跑 |
| 错误 | 未知API、缺静态、CSRF缺失/错误、异常 | 对应非200 JSON，含稳定code/message/request_id，无堆栈 |
| 初始化 | 空库/旧版本/失败SQL/脚本变化 | 顺序原子升级，备份旧库，校验失败拒绝服务 |
| 运行保护 | 无/无效head、缺密钥或构建 | 正常模式拒绝，bootstrap不提供共享管理能力 |
| 测试隔离 | test夹带真实数据库/SMTP配置 | 强制独立临时库与模拟SMTP，真实路径不被触及 |

</frozen-after-approval>

## Code Map

现有仓库只有规划和证据空表，没有可复用业务代码。`local-runbook.md`§1—6、`technical-contract.md`§1/3/4/6和`verification-plan.md`规定实际运行与测试边界；DESIGN tokens用于首批必要外壳和提示。根规则和正式故事不改。未跟踪误生成日志保留。

## Tasks & Acceptance

- [x] `pyproject.toml`、`uv.lock`、`.python-version`、`frontend/package*.json`：固定环境和依赖。
- [x] `backend/app/`、`backend/manage.py`、`backend/migrations/`：应用工厂、配置、JSON/CSRF、连接/编号迁移、启动保护和本机命令。
- [x] `frontend/src/`、`frontend/vite.config.js`：单一当期基础页、Router、内存CSRF/fetch、提示组件与正式tokens；无业务空页面。
- [x] `backend/tests/`、`scripts/verify_runtime.py`：真实迁移和隔离、失败回滚、配置边界、开发代理/Waitress及干净复现。
- [x] `README.md`、配置示例、`evidence/acceptance/T-01/`：真实命令、失败与重测、验收入口、完整文件/锁指纹和差异。
- [x] 准备跟踪、当前冲刺计划、会话/投入、decision-log：实际开工和重要取舍，不计故事点，不标已验收。

验收：Given锁定源码，When在干净目录安装并初始化bootstrap，Then能开发代理/构建同源运行；Given上述异常状态，When运行实际测试，Then拒绝结果符合矩阵且无业务结构或秘密泄露。新评审和A人工操作单独待办。

### Review Findings（2026-11-22 首次新评审）

- [x] [Review][Patch][P2] T01-REVIEW-001：固定编号 SQL 的 Git 换行符，避免 `core.autocrlf=true` 检出后原始字节摘要变化、现有数据库启动/升级被误拒绝。[backend/app/data/migrations.py:25]。证据、影响与复验要求见 [首次评审记录](../../evidence/reviews/T-01/round-01/report.md)。本轮只记录，未修复；首轮不通过，后续复验不能倒改为首轮通过。

该项勾选表示当前已关闭；首轮时点“未修复/不通过”的原报告与输入完整保留。**当前关闭接续：** T01-REVIEW-001已经fix-001修复，并由[第二轮新评审](../../evidence/reviews/T-01/round-02/report.md)通过和关闭；首轮仍不通过。A随后完成M-01—M-08并明确接受T-01，当前无未关闭评审问题。

## Implementation Notes

- 2026-11-22 21:04:04 +08:00：A明确回复“1.批准 / 2.接受”。批准的完整规则正文已原样保存，人工操作和接受原话见[manual-acceptance.md](../../evidence/acceptance/T-01/manual-acceptance.md)及acceptance-decision.json。准备规格状态同步done；T-01不写入用户故事状态或故事点，原生20条故事仍backlog。此前开发/评审记录按发生时点保留，不倒改首轮结果。最终README/准备跟踪/交接及提交清单已同步，未提交推送，不开始1.1。

- 2026-11-22 19:57:32 +08:00开始修复T01-REVIEW-001。完整读取首轮报告/脚本/结果并核对现有本机数据库仍保存LF摘要；修复前新增真实Git索引/checkout-index回归，结果2失败/3通过，原证据另存fix-001。实施仅固定`/backend/migrations/*.sql text eol=lf`、新增回归与说明/追踪；不改迁移算法、SQL字节或数据库摘要，不改全局Git。完成后回in-review，等新评审及人工接受。
- 修复开发复验：迁移/Git相关15项、后端完整38项通过；新的干净目录安装/构建、38项后端和4项前端及Vite/Waitress路径通过。原有本机数据库直接启动、使用真实Git检出SQL启动均成功；数据库文件及原摘要不变，故意修改SQL时启动/升级仍拒绝。见[fix-001修复记录](../../evidence/reviews/T-01/fix-001/report.md)。首轮需修改结论保留，原评审待办仍待新评审关闭；本轮不代替人工验收。

- 实际技能入口`.agents/skills/bmad-build/SKILL.md`；按入口成功渲染workflow。T-01不是史诗故事，story_key为空，不改原生故事状态。
- C-01容量及C-02实验门禁继续CONCERNS；均无阻止本任务的故事前置。

- 最终clean-final干净安装/构建/32项后端/4项前端及开发Vite、Waitress两路径Edge通过；三次非预期失败与修复重测均保留。
- 当前项目本机configure-local/init-db和8000端口Waitress已实际核验，验证进程已停止；本机秘密和库均被忽略。
- 状态停在in-review，不执行技能默认done/commit；新评审、A接受及规则刷新批准仍待后续。

## Spec Change Log

## Review Triage Log

当前结论：第二轮复验通过，唯一P2已关闭，A已接受。下文保留开发和首轮时点记录；当前结论以round-02、人工接受和最终closeout.md为准。

尚未进行新评审，本轮仅开发自检。

以上为送评审时的开发记录。2026-11-22 新评审聊天已完成首轮：1项 P2，需修改，未实施修复。首次结果及完整输入保存在 `evidence/reviews/T-01/round-01/`；A人工验收仍未执行，状态不标done，不进入后续任务。

## Verification

项目根运行`uv sync --frozen --group dev`、`npm.cmd --prefix frontend ci`、`npm.cmd --prefix frontend run build`、`uv run pytest`及运行验证脚本；完整命令/实际输出和未执行项记入证据。

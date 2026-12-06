---
title: 可携带课程演示与评审机器复现
type: chore
created: '2026-12-05'
status: in-review
baseline_commit: 5f9d499403d66078275ed6ca05dff640e671a13b
route: dispatch
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/project-context.md'
---

<frozen-after-approval reason="用户确认后锁定意图">

## Intent

现有冷复现成功，但准备工具绑定本机路径。交付可从新检出目录运行的虚构演示入口，不重做全系统验收。

## Boundaries & Constraints

始终：Windows/锁定依赖；路径由参数或脚本位置解析；新演示目录位于仓库之外，数据明确虚构；账号随机口令仅保存在该目录；准备走原API/CSRF/CLI；启动仅127.0.0.1。

禁止：读取个人配置/数据库、继承SMTP/应用秘密、真实邮件/AutoDL、覆盖旧目录或杀其他进程；不改业务/迁移/锁/规则/故事状态，不暂存提交推送。O26和实验A原边界保留。

## I/O & Edge-Case Matrix

| Given前置 | When动作 | Then结果 |
| --- | --- | --- |
| 新检出、锁安装及构建完成 | prepare --directory ../course-demo-01 | 复制必要应用、初始化、模拟验证/申请、CLI唯一head、审批/任命、两台虚构服务器及共享登记 |
| 目录已存在或解析进仓库/链接/网络路径 | prepare | 写入前拒绝，不覆盖、不删除 |
| 环境含个人数据库/SMTP变量 | 任意运行子命令 | 清除相关继承值，仅用新副本本机配置；真实SMTP硬拒绝 |
| 已准备目录且构建/来源匹配 | serve --directory ../course-demo-01 --port 8000 | 普通demo模式，页面及登录可用，邮件未配置；重启持久化 |
| 端口占用、目录不完整或版本不匹配 | serve | 明确失败；保留现场，换端口或另建目录，不绕过保护 |
| 前台服务运行 | Ctrl+C | 本服务退出、端口释放，不终止其他进程 |

</frozen-after-approval>

## Code Map

- `backend/manage.py`、`backend/app/cli.py`：复用配置/迁移/初始head契约，不改。
- `backend/app/config.py`：工厂会读所导入副本的instance；必须先隔离源、环境及导入，不改配置入口。
- `evidence/system-verification/2026-12-05-02/system_worker.py`：复用原API注册/MockSMTP、审批/任命/登记做法，不依赖该脚本路径。
- `backend/app/infrastructure/mail.py`：准备时显式MockSMTP；正常运行MailDependency，不改。
- `README.md`：当前入口与历史命令分开。

## Tasks & Acceptance

**Execution:**
- [x] `scripts/course_demo.py`：新增prepare/credentials/serve；仅标准库和已锁应用依赖；必要文件白名单复制，新配置/迁移/角色数据和来源指纹。
- [x] `backend/tests/test_course_demo.py`：专项验证目录拒绝、污染环境、无真实邮件、角色/共享数据、秘密不入公开报告。
- [x] `docs/course-demo.md`及`README.md`：写全新目录检出/长路径、锁安装、构建、准备、账号、网址、前台停止、端口冲突；顶部唯一当前入口。
- [x] `evidence/course-reproduction/run-01/`：保留实际命令/返回码、来源指纹、失败修正、专项/新目录冷安装及浏览器结果，另准备独立评审请求。

**Acceptance Criteria:**
- Given全新隔离检出，When按指南实际执行，Then依赖从锁安装、虚构成员/管理员/主管账号及共享计划可用，重启保持。
- Given准备/正常运行，When检查实际通道，Then真实发信0，模拟验证与历史真实收信分列；不把fixture当业务验收。
- Given开发自检完成，When送新未参与聊天，Then独立评审与本人必要操作分别留待确认，不标done或推进录屏。

## Implementation Notes

2026-12-05第二轮独立复验接续：原评审确认RCD-01/RCD-02均closed/verified，新增待修0、原问题无必须技术补验；[原报告](../../evidence/reviews/course-demo/round-02/report.md)与findings为依据。本次录屏准备前104交付/44构建输入/4输出全匹配，运行源码/构建不改；README与指南仅接续独立状态及准备入口，原送审文本另存。规格仍in-review，待必要本人操作/交付，不自动done，不改故事或冲刺。首轮需修改/open和全部失败历史保留。

2026-12-05：A明确批准规格并继续实施；无外部修改，冻结块原字节保持。直接顺序实施，无子agent/暂存/提交/推送。新增course_demo.py及12项专项，保留两轮专项失败和一轮浏览器脚本失败；最终主项目12、全新检出冷候选12分别通过。实际新环境锁安装/构建/prepare、Edge四账号、同库新PID重启、占用拒绝/8001启动、真实Ctrl+C停止均已留证。当前in-review，不声称独立通过或本人接受；见[开发报告](../../evidence/course-reproduction/run-01/report.md)和[新空白聊天请求](../../evidence/course-reproduction/run-01/independent-review-request.md)。

按用户明确要求在review暂停，不执行技能默认的子agent实施/评审及Git暂存，也不自动推进done/录屏。已读取step-04并准备完整差异/指纹，独立评审待新未参与聊天。

## Spec Change Log

## Review Triage Log

| 来源 | 开发判断/证据 | 本轮处置 |
| --- | --- | --- |
| 首轮RCD-01，P2/medium | 已在新隔离源码修改LoginView可见标题，旧validated仍ready；来源范围确有遗漏 | 按评审patch修复：分开复制清单与前端输入；build前后输入/输出关联、prepare/serve前校验。待原评审复验，保持open |
| 首轮RCD-02，P2/medium | 短密钥/损坏库/数组元数据真实子进程均未捕获堆栈；不等于权限绕过 | 针对应用配置/迁移/SQLite异常及元数据类型给出恢复提示，不覆盖库。待原评审复验，保持open |

2026-12-05用户已明确授权修两项并交回原“课程复现-代码评审”聊天，不再请求同范围批准；不执行默认子agent、Git暂存或自动done。首轮及原失败不改写。新增回归和新目录结果、修复增量/完整差异见[fix-01](../../evidence/course-reproduction/fix-01/report.md)。前端构建脚本和package build入口属于RCD-01的交付一致性修复，不改前端业务或依赖锁。

实验A按A最新澄清继续观察，待剩余工作及录屏准备就绪再展示清单，请A确认X/Y共同实际截止与结算；不立即结算、不固定等待原日期。原7天方案/截止与原首交付/首评/修复历史原件保留，提前截断须披露局限，详见[澄清记录](../../evidence/experiment-a/run-01/observation-cutoff-clarification-2026-12-05.md)。本段为执行安排接续，不修改冻结业务意图或造新否决。

## Design Notes

本项为交付工具，不增故事点。已知未提交收尾文档按用户继续工作的明确委托保留，main基线`5f9d499403d66078275ed6ca05dff640e671a13b`。单一目标；无待用户补充的意图缺口；仅新虚构文件，可逆，无外部写入。目录防护及新CLI使其不按小改动走oneshot。按用户要求顺序执行，无子agent；独立评审另开未参与聊天。

## Verification

- 新隔离检出实际执行`uv --no-config sync --frozen --group dev`、`npm.cmd --prefix frontend ci`及`npm.cmd --prefix frontend run build`。
- `.venv/Scripts/python.exe -m pytest backend/tests/test_course_demo.py -q`。
- 新目录实际prepare、credentials（不录秘密）、serve；实际Edge核对页面/三角色/共享数据、重启/Ctrl+C/端口占用拒绝及换端口。仅验证本工具，不重跑1099/619或20故事验收。
- 核对业务/迁移/规则/锁/旧证据及Git索引指纹；保留原失败，未执行项不写通过。

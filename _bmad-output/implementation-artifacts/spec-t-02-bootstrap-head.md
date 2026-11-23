---
title: 'T-02 按指定人选建立唯一初始主管理员'
type: 'feature'
created: '2026-11-23'
status: 'done'
route: 'dispatch'
baseline_commit: 'c448a20bbc70f538f0e40d687d1456eaa6aa5fde'
review_loop_iteration: 0
accepted_at: '2026-11-23T17:56:34.4408937+08:00'
acceptance_evidence: '../../evidence/acceptance/T-02/acceptance-decision.json'
context: [AGENTS.md, _bmad-output/project-context.md]
---

<frozen-after-approval reason="本轮明确实施委托；保持已批准T-02范围">

## Intent

按epics T-02四项条件实现一次本机引导，指定登录名解析原ID，核对并原子建立唯一初始head。T-01及1.1—1.3已接受，累计23点；本项不计故事点。

## Boundaries & Constraints

先用虚构账号、临时库、MockSMTP，经原注册/登录/申请流程准备。仅显式bootstrap允许引导；真实个人库操作、人选、发信另等明确确认。保持原账号及密码，不设默认账号或网页提权，不实施1.4、史诗3或冻结候选。不改历史迁移/摘要/LF保护，不提交推送。开发完成后待新评审与A验收。

## I/O & Edge-Case Matrix

| 场景 | 输入/状态 | 预期 |
| --- | --- | --- |
| 正常 | 已验证原账号、pending申请、核对资料及版本匹配 | 同事务profile、active/admin、approved、slot=1；ID/密码不变 |
| 拒绝 | 非bootstrap、未注册/未验证/未申请、缺资料、关联占用、旧申请、已有head | 明确拒绝，无业务写入 |
| 并发/故障 | 独立连接首次竞争/事务中段异常 | 至多一次成功/所有相关对象共同回滚 |
| 正常运行 | 缺失或无效head/降级撤销删除head | 拒启动或拒写；合法head原密码正常登录 |

</frozen-after-approval>

## Code Map

- `backend/app/data/database.py`：复用opened及显式transaction；迁移框架保持。
- `backend/app/services/registration.py`、`data/auth.py`、`data/membership.py`：复用已消费注册凭据、稳定ID、申请及平台唯一键。
- `backend/app/services/runtime.py`、`services/auth.py`：已有启动检查、当前权限及bootstrap关闭共享/管理。
- `backend/manage.py`、`app/__init__.py`：接本机命令；Vue账号摘要已有角色显示，不新建管理页面。

## Tasks & Acceptance

- [x] `backend/migrations/0004_administration_head.sql`：唯一归属、有效目标及防删/防降级约束。
- [x] `backend/app/data/administration.py`、`services/administration.py`、`cli.py`、`manage.py`：只读预览、人工核对、锁内重验及原子提交。
- [x] `backend/tests/test_bootstrap_head.py`及既有迁移测试：矩阵、独立连接/故障、原流程回归。
- [x] `scripts/verify_bootstrap_runtime.py`：隔离真实注册/申请→本机命令→关闭bootstrap→正常启动/原密码/浏览器角色。
- [x] `README.md`、准备跟踪及`evidence/acceptance/T-02/`：实际结果、指南、未执行项；`evidence/reviews/T-02/new-review-request.md`及完整源码差异/全部路径/指纹。

Given 上述前置，When 完成本机引导，Then 原T-02四项逐项留证；未执行的真实人选/个人库/独立评审/人工接受明确保持待执行。

## Implementation Notes

- 已完整读取根入口与规则主文；按最新跟踪核验历史状态。按本轮明确授权顺序内联执行技能，不启动子agent、不增加常规实施批准门禁；新业务取舍才问A。
- 邮箱验证复用注册成功时账号、闭合flow和已消费challenge的绑定，不增加可配置验证标志。

## Spec Change Log

## Review Triage Log

## Verification

`uv run --frozen python -m pytest -v -s`、`npm.cmd --prefix frontend test`、`npm.cmd --prefix frontend run build`；隔离运行工具与针对性证据，失败保留另轮重测。

开发自检完成：266后端/70前端、构建、隔离CLI/正常模式/Edge及原注册登录申请回归通过；工具首轮失败与另轮重测保留。最后顺序源码自检校正资料不一致提示，避免误导pending可直接补正，15类拒绝另轮复验通过。独立评审及A人工验收未执行，个人库/真实人选与核对未执行，23点不变；不自动done/提交推送。

2026-11-23接受接续（D-147）：首轮新聊天独立评审通过、0待修改产品问题；A完成M-01—M-10并阅读最终汇总/完整规则拟文后，明确答复“1.接受 / 2.批准”。接受首次工具观测2026-11-23T17:56:34.4408937+08:00，原话/证据指纹见acceptance-decision.json。本准备任务规格done，不新增原生故事键或点数，业务累计23点。规则按链接完整提案原字节保存，PC正文保持；个人库/现实人选未执行，不开始1.4，不自动Git写入。上方in-review/未接受文字保留其开发时点事实。

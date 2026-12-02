---
title: '故事2.4：确认结束本人登记并保留原记录'
type: feature
created: '2026-12-02'
status: in-review
route: dispatch
review_loop_iteration: 0
story_key: '2-4-确认结束本人登记并保留原记录'
baseline_commit: 4c299d5c5f1a3f4710e2971e3ed19a4945df6ece
context: ['AGENTS.md', '_bmad-output/project-context.md', 'evidence/acceptance/2.4/start-and-plan.md']
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

在P07确认结束本人原登记，保留终态；需要时新建不同ID。完整14项AC沿正式epics故事2.4，逐项计划见context。

## Boundaries & Constraints

写锁内核对当前登录、active和本人归属；只作用指定ID，重复只现状。未知结果按原ID读取，不自动重放。正常先在AutoDL关闭本次相关本人实例/容器、释放占用，再结束人工登记；系统不控制、检测或证明释放。仅虚构隔离库/MockSMTP；不读个人凭据、不真实发信、不改规则、不操作Git索引/提交/推送、不启子agent；自检后停review。未来更新、停用及角色联动待对应故事。

## I/O & Edge-Case Matrix

| 场景 | 行为与异常 |
| --- | --- |
| 确认/取消 | 核对完整目标、本人账号与计划；取消零写请求，切目标/失权关闭 |
| 首次/重复 | 原行self终态，原计划保留；ALREADY_ENDED保留全部原终态字段 |
| 旧ID/新条 | 结束R后新建N；旧R请求/晚响应不能改N |
| 权限/故障 | 401/403/CSRF拒绝零写入；忙碌503，中段失败全回滚 |
| 未知 | 内存保留原ID；GET只读核对，仍未结束后本人重新确认 |

</frozen-after-approval>

## Code Map

- `backend/app/{api,services,data}/usage_registrations.py`：扩展现有分层；复用require_scope、transaction和serialize，保持create/read规则。
- `frontend/src/usage-registrations.js`、`views/ServerDetailView.vue`：沿身份/目标代次、P07和现有dialog样式；隔离结束上下文，保持创建恢复能力。
- `backend/tests/conftest.py`及已有usage/shared continuity：公共隔离及真实身份业务前置；不改Git检出模块。

## Tasks & Acceptance

- [x] `backend/app/{api,services,data}/usage_registrations.py`：POST `/api/registrations/:id/end`及GET `/api/registrations/:id`；固定本人结束原因，首次更新终态/version/更新时间，重复与GET不写。
- [x] `frontend/src/usage-registrations.js`、`views/ServerDetailView.vue`：确认/取消、焦点、原ID核对、未知/失败/晚响应保护；复用CSS tokens。
- [x] `backend/tests/test_end_registrations{,_concurrency,_continuity}.py`：AC矩阵、独立请求/连接竞争、第三连接核对及真实身份联动。
- [x] `frontend/tests/end-registrations.test.js`：取消、原ID、新条、失权、网络及身份核实交错。
- [x] `scripts/verify_end_registration_{runtime.py,edge.mjs}`、`end_registration_manual.py`：两模式Edge/重启，虚构环境及限定启停预检。
- [x] `scripts/capture_end_registration_delivery.py`、`evidence/acceptance/2.4/`、`README.md`、本规格和`sprint-status.yaml`：逐AC证据、失败/重测、真实基线完整差异/新增全文/指纹、三项一批指南、新聊天评审请求。

Given真实两成员登记，When取消、确认、重复、再创建及旧请求到达，Then AC01—05/14终态与共享显示正确。

Given有效数据和合法对照，When越权、身份竞争、旧版本、创建竞争或故障，Then AC06—10当前授权及原ID不变量成立。

Given真实self终态，When响应丢失、身份维护及两模式Edge操作，Then AC11—14原ID可核对、终态持久、键盘可用；人工验收留空。

## Implementation Notes

- A回复“批准并继续：按规格实施”；实施前重读磁盘规格，无外部修改，冻结块原样保持。HEAD仍为原完整基线；顺序直接实施，不启动子agent，不操作Git索引。

- 顺序实现原ID结束/只读核对及P07统一确认、取消回焦、未知与晚响应保护；无新表/迁移/依赖。适用后端658通过（Git六项排除），最终前端354通过/构建，两模式Edge及各自重启、受影响原2.3/2.2入口两模式回归和本人环境机器启停预检通过。
- 原失败、修复及重测保留于[failure-history](../../evidence/acceptance/2.4/failure-history.json)，逐AC和真实身份链/排除见[报告](../../evidence/acceptance/2.4/report.md)。
- 原冻结块保持。按A要求停in-review/原生review；不运行默认子agent评审、不凑缺陷、不自行独立关闭、不标done，A验收空。累计仍12条86点；Git六项/D22-01、未来更新/停用/角色及实验观察均保留；未开始2.5。
- 交付包含[完整源码差异/新增全文/原字节指纹](../../evidence/acceptance/2.4/delivery/manifest.json)、[每批三项人工指南](../../evidence/acceptance/2.4/manual-check-guide.md)和[新聊天独立评审请求](../../evidence/acceptance/2.4/independent-review-request.md)，不复制历史封存或生成ZIP。

## Spec Change Log

## Review Triage Log

### Review Findings（2026-12-02，新聊天独立首评）

- [ ] [Review][Patch] **R24-01 / medium（P2）**：结束POST或原ID核对GET的晚到异常在目标切走再返回后，只比较账号/服务器而不比较请求代次和现存上下文，会重新置`uncertain=true`但`context=null`，导致本人结束/新建被禁用且没有原ID核对入口。定位`frontend/src/usage-registrations.js:237,259`；模型两分支及真实Edge（已结束R→新建N）均已独立复现。仅记录，未修复、未关闭；详情及必要复验见[独立首评报告](../../evidence/reviews/2.4/round-01/report.md)。
- [Review][Defer] **D22-01 / medium/defer**沿原编号保留：固定`0006_probe.sql`与现有迁移链重号；Git原六项未执行，未修复、未默认通过或关闭。后续义务见独立首评报告。

本轮按A要求只评审/记录；本人验收与接受仍空，原生`review`/规格`in-review`保持。独立评审者未参与2.4开发或产品修复；本次只新增评审证据及本节记录，原开发报告、失败历史和交付封存不覆盖。实验A继续观察，未结算返工数；不开始2.5。

## Verification

根目录运行适用pytest（排除`backend/tests/test_git_checkout.py`六项）、前端test/build及新增两模式runtime；按影响复验现有创建/共享/身份路径，保留所有失败。D22-01和未来联动继续追踪；自检不冒称独立评审或人工接受。

实际验证见上述报告；共35项后端新增、18项前端新增均已实际运行，数字已包含在658/354内不重复相加。I/O五行分别由原ID/并发/权限故障/未知模型测试及Edge覆盖。独立评审、A人工验收和正式接受继续待执行。

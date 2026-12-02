---
title: '故事2.4：确认结束本人登记并保留原记录'
type: feature
created: '2026-12-02'
status: done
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

### R24-01独立复验接续（2026-12-02，round-02）

- [x] [Review][Closed] **R24-01 / 原medium（P2），按原编号关闭**：原评审聊天未参与产品修复；独立重跑原POST/GET模型与原Edge触发过程、前端380项/构建、两模式各18个晚失败场景、既有2.4两模式及各自重启、后端结束模块35项，均符合预期。废弃错误不回填孤立未知；当前未知仍可按原ID核对且不重放；新N不被误结束且可正常取消/确认结束。未发现修复引入的新待修问题。[本轮报告](../../evidence/reviews/2.4/round-02/report.md)及独立指纹/日志另存；上方首轮发现原文及其当时未关闭状态保留为历史，不改首轮“需修改”结论。
- **D22-01继续medium/defer、未关闭**；Git六项仍未执行，未来联动继续原义务。故事review/in-review、A人工验收/明确接受空，12条86点、R1—R3及实验A观察保持；不标done、不开始2.5。本次仅复验/记录，没有产品修复或Git写操作。

## Verification

### R24-01原开发聊天修复接续（2026-12-02，待原评审复验）

- A明确要求按首轮报告复现和修复。修前原Edge脚本在新虚构库复现；修正后的26项新增断言作用于隔离修前模型时12失败，修后全部通过。`createEndRegistration`成功/异常统一核对generation及现存同原ID/账号/服务器上下文；不回填已废弃异常，不改原ID写入或自动重放规则。
- 当前前端380通过、相关后端114通过、构建成功；新增晚失败矩阵两模式各18场景、原2.4/2.3/2.2两模式Edge及各自重启、本人环境机器预检均实际通过。完整658项和原NFR-2不宣称本轮重跑，后端/迁移同字节部分按影响复用。
- [修复报告](../../evidence/acceptance/2.4/repair-01/report.md)、[完整及增量差异/指纹](../../evidence/acceptance/2.4/repair-01/delivery/manifest.json)、[失败与重测](../../evidence/acceptance/2.4/repair-01/failure-history.json)、[发给原评审聊天的复验请求](../../evidence/acceptance/2.4/repair-01/recheck-request.md)。首轮“需修改”/原Review Findings未勾选项及旧证据保持，不在此关闭R24-01；原生review/规格in-review、A人工验收/接受空，累计仍12条86点。
- Git六项/D22-01、未来联动、实验观察及R1—R3义务保持；未操作个人库/凭据/真实邮件/AutoDL/规则，无Git暂存提交推送，不开始2.5。原冻结块未修改。

根目录运行适用pytest（排除`backend/tests/test_git_checkout.py`六项）、前端test/build及新增两模式runtime；按影响复验现有创建/共享/身份路径，保留所有失败。D22-01和未来联动继续追踪；自检不冒称独立评审或人工接受。

实际验证见上述报告；共35项后端新增、18项前端新增均已实际运行，数字已包含在658/354内不重复相加。I/O五行分别由原ID/并发/权限故障/未知模型测试及Edge覆盖。独立评审、A人工验收和正式接受继续待执行。

## 正式接受接续（2026-12-03，D-203）

A在最终验收汇总后明确“接受故事2.4”（D-203）。M01—M15本人反馈齐备，R24-01由原评审round-02独立关闭，无新增待修；首轮需修改及全部失败历史保留。原生/规格done，本故事8点，累计13条94点；第二轮接受3条26点，剩7条68点。Git原六项未执行、D22-01 medium/defer未关闭，未来真实更新/停用启用/角色联动继续。实验A观察至2026-12-07T19:56:03+08:00，未结算最终返工数。完整使用闭环检查及R1—R3实际效果反馈接续中，尚未完成，不自动关闭行动。本次仅文档状态收口，源码/构建/规则/迁移/锁及索引保持，隔离服务已停止。不操作个人库/凭据/真实邮件/AutoDL，不暂存提交推送，不开始2.5；史诗/回顾字段保持。

[接受决定](../../evidence/acceptance/2.4/acceptance-decision.json)、[收口](../../evidence/acceptance/2.4/closeout.md)、[最终逐AC汇总](../../evidence/acceptance/2.4/final-acceptance-summary.md)。上方review/待复验/验收空为历史时点，冻结块保持原文，不倒填旧材料。

## 接受后的闭环及改进效果检查接续（2026-12-03）

本次2.4接受后的完整使用闭环检查与R1—R3效果评价已完成：闭环满足A目前使用预期；R1更清楚，R2准备及重复检查负担减少，R3“差不多，能够接受”，未报告切换负担减少。R1—R3原生行动继续in-progress，在第二轮回顾复核。

[本人四项实际反馈与结论](../../evidence/sprints/sprint-2/usage-loop-checkpoint-2.4.md)。故事done及冻结块保持，Git六项/D22-01、未来联动与实验A观察继续，不开始2.5。

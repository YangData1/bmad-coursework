---
title: '故事2.3：查看服务器各成员计划与当前联系信息'
type: feature
created: '2026-12-02'
status: done
route: dispatch
review_loop_iteration: 0
story_key: '2-3-查看服务器各成员计划与当前联系信息'
baseline_commit: dbc6d5b4e0498a600113b1c04c5bdac232155707
context: ['AGENTS.md', '_bmad-output/project-context.md', 'evidence/acceptance/2.3/start-and-plan.md']
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

让另一有效成员在P07取得真实多人计划及当前联系信息。复用2.1清单、2.2登记及1.5资料来源；全部13项AC以[正式2.3](../planning-artifacts/epics.md#故事23查看服务器各成员计划与当前联系信息)为准，验证安排见context。

## Boundaries & Constraints

同一只读快照授权并查询；稳定ID关联当前邮箱与已核对资料，保留撤销者遗留。北京时间显示，Z输出，到时仅提示、不改登记。仅隔离虚构库/MockSMTP；不读个人凭据、不真实发信、不改规则、不Git暂存提交推送、不启子agent或其他故事；自检后停review。

## I/O & Edge-Case Matrix

| 场景 | 结果及异常 |
| --- | --- |
| 多人/目标 | 两人真实创建，第三人读取S全表；不混T；本人按account_id标“我” |
| 时间/终态 | at到时保留并提示；unknown不过期；只列未结束，空表不报空闲 |
| 资料/撤销 | 当前已核对资料与P08一致；草稿不公开，撤销遗留有提示和邮箱 |
| 查询者/旧页 | 当前权限不足401/403且零泄露；核实清内容，晚响应不回填 |
| 网络/切换 | 加载不报空；失败可重试；核实失败不冒称撤销；旧S不覆盖T |

</frozen-after-approval>

## Code Map

- `backend/app/services/usage_registrations.py`：`read()`复用只读transaction、require_scope、本人序列化；保持create写规则。
- `backend/app/data/usage_registrations.py`：扩展参数化共享联查；`data/platform_lookup.py`为当前profile/email来源参照。
- `frontend/src/usage-registrations.js`：复用时钟、目标/身份代次、R22-01重试及未知保存核对；`views/ServerDetailView.vue`接表格。
- `backend/tests/conftest.py`：公共隔离；既有登记continuity/helpers提供真实身份业务前置。

## Tasks & Acceptance

**执行：**
- [x] `backend/app/{data,services}/usage_registrations.py`：详情增加白名单plans，授权/目标/本人/共享/时刻同快照；无需默认新迁移。
- [x] `frontend/src/usage-registrations.js`、`views/ServerDetailView.vue`、`styles.css`：本人区后展示共享表，统一时间/说明/联系/遗留状态，错误及旧响应保护。
- [x] `backend/tests/test_shared_server_plans{,_continuity,_snapshots}.py`：覆盖矩阵、真实联动、NFR-1和独立连接快照先后。
- [x] `frontend/tests/shared-server-plans.test.js`：时间、切换、失败和真实createAuth交错；既有登记/身份测试按实际影响适配。
- [x] `scripts/verify_shared_server_plans_{runtime.py,edge.mjs}`、`shared_server_plans_manual.py`：复用公共隔离，两模式Edge/重启、本人环境预检及限定启停。
- [x] `scripts/capture_shared_server_plans_delivery.py`、`evidence/acceptance/2.3/`、`README.md`、本规格及`sprint-status.yaml`：真实基线差异/新增全文/指纹、逐AC证据、三项一批指南和独立评审请求；不封存旧证据树。

**验收：**
- Given真实多人登记，When第三人读取，Then满足AC-01—04/11/12，计划、资料、时间和只读边界正确。
- Given已有登记，When真实撤销/重申/重审、核对关联、Mock换邮箱/找回，Then AC-05/06稳定归属且原行保持。
- Given有效数据及合法对照，When各无权身份访问全部共享入口，Then AC-07逐项共享登记/课题组/邮箱泄露均零。
- Given独立会话/连接及可控先后，When权限/创建/资料写入与读取重叠，Then AC-08/09同快照正确；旧页/失败/晚响应满足AC-08/10。
- Given隔离正常环境，When两模式Edge操作并重启，Then AC-13持久化闭环有证据，人工结果仍留空。

## Implementation Notes

- A真实回复“批准并继续”；磁盘规格无外部改动，批准后首次记录工具观测2026-12-02T12:00:33.359359+08:00。冻结块保持，基线不更改。
- 顺序完成共享只读联查/P07及身份、目标与时钟保护，无新表/迁移/依赖。当前适用24项后端新增检查包含在623项回归内；前端336通过/构建成功，原Git六项排除，D22-01继续medium/defer。
- 两模式Edge和各自重启、真实多人/资料/资格联动、每模式96项NFR-1、10组读快照先后及原NFR-2三类30轮有实际证据；受影响2.2原浏览器入口亦两模式/重启通过，数字重叠不相加。
- [逐AC报告](../../evidence/acceptance/2.3/report.md)、[失败/复测](../../evidence/acceptance/2.3/failure-history.json)、[完整源码差异/新增全文/指纹](../../evidence/acceptance/2.3/delivery/manifest.json)、[每批三项本人指南](../../evidence/acceptance/2.3/manual-check-guide.md)及[新聊天评审请求](../../evidence/acceptance/2.3/independent-review-request.md)齐备。本人环境机器预检通过并停止，A结果空。
- 按用户要求直接实施，无子agent；自检不冒称独立评审，停in-review/原生review，不执行默认评审层/凑缺陷/done/Git提交。未开发未来写操作或2.4，不个人库/凭据/真实邮件。累计接受仍11条81点；实验观察未结算。

## Spec Change Log

## Review Triage Log

## Verification

已在根目录执行适用pytest（623通过，排除需暂存的Git六项）、前端test（336通过）/build、2.3及受影响2.2两模式runtime/重启；实际命令、失败和复测见逐AC报告。原NFR-2三类30轮已在本次适用后端回归中实际执行，不与旧结果叠加；未来终态/停用/角色业务、独立评审和A人工验收继续待验证。

## D-202 接受收口（2026-12-02）

A在最终验收汇总后明确“接受故事2.3，保留Git六项未执行及D22-01”（D-202）。独立首评通过、0待修，M01—M15本人反馈及M05/M09差异补核齐备，原差异/中间状态和失败历史保留。2.3原生/规格done，本故事5点，累计12条86点；第二轮接受2条18点、剩8条76点。Git原六项仍未执行，D22-01继续medium/defer，固定0006探针重号未修。实验A仍观察至2026-12-07T19:56:03+08:00，未结算。本次仅文档状态收口，源码/构建/规则/迁移/锁保持，隔离服务已停止。不个人库/凭据/真实邮件，不Git暂存提交推送，不开始2.4；史诗/回顾与R1—R3保持。

接受后首次显式时钟观测为2026-12-02T19:43:23.063691+08:00，不是消息或操作准确时刻。见[接受决定](../../evidence/acceptance/2.3/acceptance-decision.json)、[收口](../../evidence/acceptance/2.3/closeout.md)。此前review/待接受文字按原时点保留。

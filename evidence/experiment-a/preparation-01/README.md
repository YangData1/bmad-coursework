# 实验A准备包：待确认方案

本目录保存实验设计、核对结果和以后使用的提示词。A确认方案/目录/受控材料方式后已建立外部材料，见[最新准备结果](material-ready.md)。未生成或实现1.7/2.1，未放行G-A；下方原提案保留准备前时点。

**2026-11-29当前接续**：A已明确确认G-A并授权在现有Y聊天开始2.1开发（D-171）；见gate-a-confirmation-20261129.json及[实际授权交接提示](prompts/01-Y-development-authorized-20261129.txt)。本协调聊天尚未实施候选；Y实际开工时刻待记录。X及其他故事未获开工授权。上方及下方旧“未放行”保留其历史时点。

- [实验方案](design-proposal.md)：教师要求、分配建议、顺序、时间、指标和整合。
- [基线与材料清单](baseline-and-materials.md)：准确目录、共同代码、X/Y输入与审计方法。
- [G-A检查表](gate-a-checklist.md)：逐项事实、缺口及确认栏。
- [材料准备批准原话](material-preparation-approval.json)、[实际材料核验](material-readiness-report.json)和[新Y聊天只读预检提示](prompts/00-Y-preflight.txt)。
- [只读基线审计](baseline-static-audit.json)及[源码清单](baseline-source-files.csv)：真实HEAD、字节摘要、接受证据、候选缺席检查；不代表干净目录已运行通过。
- [Y开发提示词](prompts/01-Y-development.txt)、[X开发提示词](prompts/02-X-development.txt)。
- [Y评审提示词](prompts/03-Y-review.txt)、[X评审提示词](prompts/04-X-review.txt)、[修复与复验规则](prompts/05-fix-and-recheck.txt)。

上述提示词均是未来模板。开发提示须在G-A实际满足、A明确确认且另行授权对应开发后才可使用。本轮授权只到设计和共同基线准备。

本轮的A说明：有四五小时可用，也明确项目还有三四周；没有承诺今晚完成两条功能，没有确定正式实验日。模型与推理设置等待界面核实。

本包不是项目实现规则的修订，不替代AGENTS.md、project-context.md、epics.md或人工接受记录。原文件中的历史状态保留其原时点。

2026-11-26：A现在可用，并确认各条正式接受后7天观察；材料复核无变化。当前先按[逐步操作单](start-guide-20261126.md)做Y新聊天只读预检，不直接开发。实际核对见20261126-preflight-preparation.json；G-A仍未放行。

2026-11-29 Y首次交付已机械核验封存（D-172），见[封存说明](../run-01/Y/first-delivery-01/README.md)。实际开发开始16:51:48 +08:00、封存核验17:24:32 +08:00；首评/人工接受未执行，58点不变。当前接续[X只读预检提示](prompts/00-X-preflight-20261129.txt)，不是X开发授权。原文中未开工/冻结均保留其历史时点。

2026-11-29 D-173：A确认X预检及同界面设置，明确授权现有X聊天开始1.7；见[X授权与复核](X-authorization-20261129.json)及[实际X开发交接提示](prompts/02-X-development-authorized-20261129.txt)。实际开发尚未由本协调侧观测，不预填开始时刻或增加点数；上文旧未授权保留原时点。

2026-11-29 D-175：两首交付已封存，见[X封存](../run-01/X/first-delivery-01/README.md)及[评审副本](../run-01/first-review-materials-20261129.json)。下一步[Y新评审聊天只读预检](prompts/03-Y-review-preflight-20261129.txt)，尚未首评/人工接受/整合，58点不变。

2026-11-29 D-176：A确认Y新评审预检及同界面设置，协调重算输入未变，交接[正式Y首评提示](prompts/03-Y-review-start-20261129.txt)。实际首评未由协调侧观测，结论/接受等缺测不预填，58点保持。

2026-11-29 D-177：[Y首评需修改已封存](../run-01/Y/first-review-01/README.md)，两P2未修复。下一步[X独立评审新聊天预检](prompts/04-X-review-preflight-20261129.txt)，不把Y发现倒灌给X。两首评保全后再修复，58点保持。

2026-11-29 D-178：A确认X新评审预检及界面三项一致，交接[正式X首评提示](prompts/04-X-review-start-20261129.txt)。X实际首评结果尚未产生/观测，不带Y发现、不在协调聊天review，58点保持。

2026-11-29 D-179：两首评均封存，X首轮通过/0需改、Y首轮需修改/两P2。见[首轮观测](../run-01/first-round-observations.md)；后续[原Y开发聊天修复提示](prompts/06-Y-repair-start-20261129.txt)及本组反馈包已准备，实际修复待操作者核实原Y界面后发送指令。不带X新增结果、不回写初交付/首评，当前仍review/58点。

2026-11-29 D-180：[Y修后交付已封存](../run-01/Y/repair-01/delivery/README.md)，两个发现仍待独立关闭。原评审内部复验副本已准备，下一步[原Y评审round-02提示](prompts/07-Y-recheck-round02-start-20261129.txt)；原首轮结果/58点不变。

2026-11-29 D-181：[Y round-02已封存](../run-01/Y/recheck-02/README.md)，原F01/F02关闭，新F03接口时间格式未关闭。原Y开发聊天的[F03修复提示](prompts/08-Y-repair-f03-start-20261129.txt)和自身反馈包已准备，实际第二次修复待操作者核实设置后发送，首轮及58点不改。

2026-11-29 D-182：[F03修后fix-02封存](../run-01/Y/repair-02/delivery/README.md)，独立仍open。下一步[原Y评审round-03提示](prompts/09-Y-recheck-round03-start-20261129.txt)及新副本已准备，未人工接受/整合，58点。

2026-11-29 D-183：[Y round-03通过并封存](../run-01/Y/recheck-03/README.md)，全部三问题独立关闭、无新增待改，原首轮结果不改。下一步[外部正式整合方案](../run-01/integration-proposal-01.md)与[只读输入/冲突清单](../run-01/integration-input-inventory-01.json)已准备，等待对应阶段实施授权；未创建整合代码/应用主线，58点。

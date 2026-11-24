# 故事1.8接受收口

A在阅读[最终验收汇总（原件）](final-acceptance-summary.md)后明确回复“接受故事1.8”。接受后首次时钟观测为2026-11-24T22:38:37+08:00，不是消息发送或点击的精确时刻。[接受决定](acceptance-decision.json)及decision-log的D-165记录此次真实决定。

执行规格和原生故事状态均为done，本故事8点，累计已验收业务50点；7条done、13条backlog，史诗1仍为in-progress。T-01/T-02不计故事点。原冲刺68/94点分配不改，第一轮68点尚余18点，全范围162点尚余112点；这些数值不换算个人工时，也不表示冲刺已经结束。

## 完成定义与证据

| 完成定义 | 实际证据与边界 |
| --- | --- |
| DOD-01 适用验收与测试 | [最终汇总逐项12项AC](final-acceptance-summary.md#正式12项ac对应证据)、[开发报告](report.md)、[失败及重测历史](failure-history.json)。既有最终后端390项、前端180项、构建、demo/development两模式稳定Edge 158.0.4370.33及重启、原审核/context/IDNA适用回归通过；本次接受收口没有重新运行测试。 |
| DOD-02 独立评审 | [首轮报告](../../reviews/1.8/round-01/report.md)保留0新增产品缺陷、1项P2既有测试隔离问题的有保留结论；[修复报告](../../reviews/1.8/fix-001/report.md)、[第二轮报告](../../reviews/1.8/round-02/report.md)及[关闭记录](../../reviews/1.8/round-02/finding-resolution.json)确认S18-REVIEW-001已关闭、无新增问题。不回写首轮为无保留通过。 |
| DOD-03 文档与证据 | README、执行规格、冲刺跟踪、准备任务、人工记录、decision-log、metrics/worklog同步。接受前指纹核对见[acceptance-preflight.json](acceptance-preflight.json)，接受后机械检查见[accepted-state-checks.json](accepted-state-checks.json)。 |
| DOD-04 本人操作及明确接受 | [人工记录](manual-acceptance.md)关联Mock M01—M12及真实QQ R01—R09的逐批反馈；[接受决定](acceptance-decision.json)另记最终明确接受。原M09反馈与落库差异、状态观测及补查均保留，不代填或抹平差异。 |
| DOD-05 状态一致 | [规格](../../../_bmad-output/implementation-artifacts/spec-1-8-email-change.md)、[sprint-status](../../../_bmad-output/implementation-artifacts/sprint-status.yaml)、[sprint-plan](../../../_bmad-output/implementation-artifacts/sprint-plan.md)与接受记录一致；仅在明确接受后转done并计8点。 |
| DOD-06 可交接结果及剩余义务 | 本文、原最终汇总及下方源码/指纹入口构成当前交接。未来联动和完整系统NFR继续由相应故事接续，不计当前通过。 |

真实QQ使用独立隔离副本及虚构测试账号/数据库；A按D-164授权的一封邮件已实际收到，并用真实码完成换绑、核对联系查询、新邮箱/原登录名登录、旧邮箱拒绝及同库重启。[收信及用码反馈](real-mail-session-01/receipt-and-change-feedback.json)、[最终闭环反馈](real-mail-session-01/final-batch-feedback.json)与[发送时元数据](real-mail-session-01/send-result.json)分开保存。发送元数据中的收信未确认是原时点快照，不回写。真实邮件累计1次，本次收口新增0次。凭据和验证码不写入聊天、Git或证据。

## 基线、完整源码与指纹

真实基线及当前HEAD均为`823de9ab3ca313d9bbb418d137f168154676326a`，分支main，仍是未提交工作区，Git索引为空。

- [已独立评审的完整源码差异](../../reviews/1.8/fix-001/delivery-01/source.patch)、[原文件清单](../../reviews/1.8/fix-001/delivery-01/files.txt)、[原送审指纹](../../reviews/1.8/fix-001/delivery-01/manifest.json)：完整补丁122932字节，SHA-256 `fe12d350966152af38021100984c72f7f57af2c851c8a7d9a5c2b14a56a344c9`，包含23份源码及新增文件。
- [仅修复差异](../../reviews/1.8/fix-001/fix-only.patch)：10993字节，SHA-256 `36cca0e3169d5e3574824fbd9e9a1337aa68b594025ec178532f285c02227f7d`。
- [接受后新增/修改文件清单](accepted-files.txt)和[当前原字节大小/指纹](accepted-manifest.json)包含本次文档收口；manifest排除自身，旧送审/人工manifest保持原样，不要求旧历史文档摘要与当前已接受状态一致。

接受前358项人工阶段清单匹配已记录在preflight；本次再核对23份源码、12份保护文件及89份独立评审材料，确保仅允许的收口文档变化。原最终汇总SHA-256仍为`937e798a4b6e7fce91d325bc4c374e659eac39916435c51d1e80a7d162d59991`。不重建源码大补丁、不复制旧故事材料、不创建ZIP或递归封存。

## 历史、剩余义务与操作边界

首轮测试隐式读取个人配置事件、受保护重跑、虚构对照红灯、修复及重测、工具失败、M09差异与补查全部保留。旧“未读取个人配置/凭据”表述不能作为历史无保留结论；不为查明过去内容而读取真实配置。

1.7真实关联修正、1.9找回/reset_grant及换绑后旧grant失效、史诗2登记原归属/各终态/当前联系、史诗3角色任免/降级/交接和完整NFR继续待对应故事验证。外部采用、真实管理员参与、老师验收与个人有效分钟/等待/准确会话ID缺证时保持未验证或空值。

本轮只做文件指纹、接受文档和状态同步，没有产品改动、测试重跑、业务或个人数据库读写、凭据读取、新增邮件或服务启停。没有Git暂存、提交或推送，没有开始下一故事；1.7/2.1继续冻结。用户接受本故事不等于授权这些额外动作。

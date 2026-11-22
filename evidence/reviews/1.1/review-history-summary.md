# 故事1.1评审、修复与接受历史

| 阶段 | 真实结果与原始证据 |
| --- | --- |
| 首轮新聊天顺序评审 | [round-01/report.md](round-01/report.md)，需修改1项P2：S11-REVIEW-001，前端错误拒绝合法IDNA域分隔符。原报告/发现/探针保持 |
| 最小修复及开发重测 | [fix-001/report.md](fix-001/report.md)，保留前端修复前失败、源码最小变更、前后端/页面重测、脚本复用登录名前置错误及修正后重测，不伪称独立评审 |
| 同评审聊天第二轮复验 | [round-02/report.md](round-02/report.md)及[finding-resolution.json](round-02/finding-resolution.json)，通过并关闭同一P2；150后端/22前端、构建及7合法/6前端拒绝/3后端拒绝对照，真实SMTP尝试0 |
| A后续人工接续 | [原始分批记录](../../acceptance/1.1/manual-acceptance.md)，真实QQ沿已确认结果不重复；精确视口/键盘/窄窗及异常补齐，保留不完整尝试及之后对应补验 |
| A明确接受 | [acceptance-decision.json](../../acceptance/1.1/acceptance-decision.json)，2026-11-23首次观测02:04:11 +08:00，原话“接受”，D-134；[最终收口](../../acceptance/1.1/closeout.md)及原生done |

真实基线/当前HEAD始终为`8c3177de7754025502783871d8eae2a6eae4944c`，实现仍未提交。开发聊天`01a20383-990f-7d61-bdd7-d18a408198f7`，评审聊天`01a2040b-a2b6-7603-8d88-42d8709c5bc5`；两轮同一评审聊天不多计会话，总数2，首轮需修改保持。个人分钟/消息数未测不猜，未将工具差错当成用户否决/PC违反/ADR冲突或done后返工。

当前完整输入与准确提交清单入口见[handoff.md](handoff.md)。所有旧封存及首轮/修复/复验输出保留原样，新增最终接受/交付文件另存；不自动开始其他故事或执行Git。

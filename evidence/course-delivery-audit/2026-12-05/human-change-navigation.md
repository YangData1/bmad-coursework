# 五项人工修改：教师抽查导航

依据：教师《BMAD讲义+作业》第33页（≥5条修改/否决）及第36页（触发、AI建议与理由、人工判断与依据、产物、验证）。2026-12-05直接复核原页；详证见[逐项审计](human-change-audit.md)。

**结论：5项不同需求的实质修改事实已补证；不等于五条评分要素全部满足。** D-027/082缺本人当时理由，D-056的理由仅“这样子更好”；不能以事后FR/ADR映射代替当时论证。D-029/103有真实业务理由，验证证明软件落实，不证明取舍最优或现实价值已验证。教师最终评分尚未作出。

表中“齐”仅指有可定位材料，不表示所有字段论证质量充分。所有项的工作流及原消息次序均可定位；不杜撰缺失的数字轮次。

| 决定/改前→改后 | 原建议与本人修改 | 判断依据（具体不足） | 产物变化 | 事后验证 |
| --- | --- | --- | --- | --- |
| D-027：重设密码/旧登录失效→拒绝与当前密码相同 | [PRD原文](conversation-evidence/prd.md)：源行500→507，514/550确认记录；[机器摘录](conversation-evidence/prd.json) | **不足**：本人未另述理由；AI也未专门解释同密码规则。FR-13/BR-20/AD-4、7为后续映射 | 齐：PRD、technical-contract、1.9/password_reset；[详证第1项](human-change-audit.md#1-d-027找回后不得设置与当前相同的密码) | 齐：[实际XML提取](audit-results.json)，same-current拒绝/历史可用、全部旧登录；[1.9接受](../../acceptance/1.9/closeout.md) |
| D-029：仅讨论管理员是否兼成员→新增主管理员任免 | 同上PRD源行500→507→514/550；只计新增任免，D-028兼成员选择不计 | 有本人真实理由：管理响应、人员离任；FR-14/BR-22/AD-6为后续映射。AI原提案没有主管理员，故无“省略机制”的专门理由可补 | 齐：PRD新增角色/FR、AD-6、3.1任命/3.2降级及角色页 | 齐：[实际XML提取](audit-results.json)任命/降级/角色周期；[3.1接受](../../acceptance/3.1/closeout.md)、[3.2接受](../../acceptance/3.2/closeout.md) |
| D-056：三种去向→统一登录页/弹窗，降级保留免密码继续 | [UX原文](conversation-evidence/ux.md)：源行614→622，644澄清；[机器摘录](conversation-evidence/ux.json) | **不足**：只述“这样子更好”，未给具体取舍依据；FR-14/AD-4/NFR-1为后续映射。AI原理由“复用页面、不实时推送”有原文 | 齐：EXPERIENCE、LoginView/auth提醒及继续流程 | 齐：1.6/1.9/3.2接受及[3.2独立复验](../../reviews/3.2/round-02/report.md)两模式继续/关闭/改密矩阵 |
| D-082：推荐12/备选8、未禁纯数字→8—128且禁纯数字 | [架构原文](conversation-evidence/architecture.md)：源行741→748，765消歧；[机器摘录](conversation-evidence/architecture.json) | **不足**：本人未另述理由；AI原推荐理由（使用门槛/较长短语）有原文。计数靠新增禁纯数字，不靠单选8；FR-13/PC-09为后续映射 | 齐：架构输入契约、注册/找回前后端校验 | 齐：[实际XML提取](audit-results.json)及[注册测试](../../../backend/tests/test_registration.py)/[找回测试](../../../backend/tests/test_password_reset.py)，覆盖码点、数字类别、空白等 |
| D-103：只强调按钮不控制资源→本人先释放相关实例/容器，再结束登记 | [故事原文](conversation-evidence/stories.md)：源行1459→1466，1528对象澄清；[机器摘录](conversation-evidence/stories.json) | 有本人理由“不能一直占用着”；FR-6/BR-4、1/PC-14为后续映射。原AI输出以软件控制边界为主，没有对省略释放责任另作论证 | 齐：2.4/正式epics/规格、[页面提示](../../../frontend/src/views/ServerDetailView.vue) | 齐：[2.4 AC01及M07—09](../../acceptance/2.4/final-acceptance-summary.md)；仅软件提示及确认取消，不执行/证明AutoDL释放 |

## 原件保存位置与文件性质

可交付材料是上表四份Markdown关键消息摘录及对应JSON，合计19条可见消息，不是完整会话导出，也没有聊天截图。Markdown保留当时措辞与歧义，JSON附原始行指纹。下列为**本机原始JSONL会话日志**，可在本机点击；没有把它们整体复制进交付，也不把日志称为完整可读聊天导出。教师在其他机器可用相对链接查看关键摘录及[来源指纹索引](conversation-evidence/index.json)，不能依赖本机路径。

| 对应决定 | 本机原日志（完整文件原位保留） | 原消息行 |
| --- | --- | --- |
| D-027、D-029 | [PRD会话JSONL](C:/Users/A/.codex/sessions/2026/11/20/rollout-2026-11-20T23-50-38-01a1f9a7-10a6-7ee3-b5b6-26cf78c4de7f.jsonl) | 500 / 507 / 514 / 550 |
| D-056 | [UX会话JSONL](C:/Users/A/.codex/sessions/2026/11/21/rollout-2026-11-21T12-21-25-01a1fc56-6fe4-7a90-8fa0-db28bbcc8f20.jsonl) | 614 / 622 / 644 / 658 |
| D-082 | [架构会话JSONL](C:/Users/A/.codex/sessions/2026/11/21/rollout-2026-11-21T15-15-04-01a1fcf5-6b29-7640-a330-bc072dd61fca.jsonl) | 741 / 748 / 765 / 772 |
| D-103 | [故事会话JSONL](C:/Users/A/.codex/sessions/2026/11/21/rollout-2026-11-21T22-44-00-01a1fe90-6d9c-7310-ad9f-4038fdc9e5f5.jsonl) | 1459 / 1466 / 1521 / 1528 / 1531 |

## 计数与历史边界

D-027/D-029同一用户回复中改变两个独立业务规则，各有独立产物与验证，可列为五项不同修改，不能称为五次独立会话或五次明确否决。D-066静态参考覆盖只作补充。D-028普通选项、D-104事实澄清、D-105/D-223确认及AI评审/修复不计。没有新增决定凑数、没有改写旧决策。

本导航只复用已找到原记录；未要求A重找原件、重做验收或补历史理由。若未来A自愿解释，只能单列“事后补充说明＋实际日期”，不能替换当时原话或当时缺失字段。本次没有此类补充。

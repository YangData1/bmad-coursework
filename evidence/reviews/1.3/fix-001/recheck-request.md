# 故事1.3 · S13-REVIEW-001修复后复验请求

请在原首轮评审聊天继续复验，项目目录 `D:\UserData\Documents\ChatGPT\软件工程项目`。中文、顺序执行、不启动子agent，不自动修复/提交/推送，不进入T-02或下一故事。

先完整读取根 `AGENTS.md` 和 `_bmad-output/project-context.md`；按其来源读取相关正式故事AC-1.3-03/09/10/11及technical-contract、EXPERIENCE的状态/提示要求、verification-plan和metrics-protocol。复验沿原S13-REVIEW-001，不增加同一事件，不把修复后通过改为首轮通过。

实际HEAD和故事基线仍为 **49c0d668d1ad6ad13bc99ae3f665d8616e708598**，main、未提交工作区。请核对当前路径、Git状态及当前源码指纹；旧HEAD不能单独代表1.3实现。当前规格in-review、冲刺review，A人工验收/接受未执行。

输入：

- 原首轮 `evidence/reviews/1.3/round-01/report.md`、findings.json及其Edge反例/API/独立与第三连接证据，原结论“需修改、1项P2”不改。
- `evidence/reviews/1.3/fix-001/report.md`、preflight.json、final-checks.json：本轮范围、来源/保护核对、真实失败和重测、fixture边界。
- `evidence/reviews/1.3/fix-001/fix-only.patch`：相对本次修复前实际源码的精准差异及新工具。
- `evidence/reviews/1.3/fix-001/delivery/source.patch`：相对完整Git基线的当前完整故事源码差异，包含未跟踪新增代码/测试/工具；documents.patch为针对性文档差异，证据正文不嵌入历史源码补丁。
- 同delivery的files.txt/manifest.json/evidence-index.md：全部当前改动含未跟踪文件、原字节大小/SHA-256、证据清单及自哈希边界。历史delivery-01和round-01保持，不递归生成ZIP/源码快照/分片。

本次产品只改 `frontend/src/membership.js`：新一轮本人申请读取开始时清掉上次操作notice，提交成功和未知GET核对仍各自显示本轮反馈。未隐藏所有提示、未改Vue模板或后端资格/权限/审核规则；sequence/owner/身份代次和普通输入/字段错误保持。

请重点复验：

1. 同一P04首次真实提交pending，成功提示可见；合法隔离fixture准备approved/active/member/profile，focus重新核实GET后显示当前有效/通过，旧“尚未授予”不再并存。不要用页面重载/组件卸载替代原触发。
2. pending→rejected/none、approved/active→revoked/历史approved、原账号真实重申pending（模拟丢响应）→GET核对→fixture rejected/revoked、补正pending→approved/active等状态转换；当前原因/资格及下一步一致，无旧成功或旧核对notice残留。成功、未知/核对、读取错误/重试、确定拒绝/字段错误与草稿仍可见或保留，不靠清空所有UI掩盖。
3. 旧响应保护、不自动重放POST/密码、仅当前本人/CSRF、无个人数据库或真实邮件，后端/迁移/锁/正式规则原字节不变。fixture只由本地test工具推进临时库并第三连接核对，不是1.4审核/1.6撤销/T-02或全F1。

真实新增失败：`frontend-before-fix.log`为70项65通过/5失败；`feedback-before/waitress/failure.json`及截图在未修复构建下复现矛盾。修复后 `frontend-after-fix-01.log`70通过、后端221通过；`feedback-after-02`的Waitress/Vite各10个实际Edge观察点通过，普通成员完整运行和原登录精确context回归通过。`feedback-after-01`工具末尾故障注入未匹配GET而超时，原输出和tool-failure-01原源码/说明保留，未当产品通过或新增P2。

可用复验命令（从项目根，输出必须用新round-02目录）：

```powershell
npm.cmd --prefix frontend test
uv run --frozen python scripts/verify_membership_feedback.py --output evidence/reviews/1.3/round-02/feedback-runtime
uv run --frozen python scripts/verify_membership_runtime.py --output evidence/reviews/1.3/round-02/membership-runtime
```

只用test临时库/MockSMTP。随机工具口令及派生helper留本机.analysis，不能输出到聊天/证据/Git。按实际影响补充必要检查；本轮既有后端221及准确登录时序输出已提供，是否需重跑请按复验范围判断。

请在 `evidence/reviews/1.3/round-02/` 保存原始基线/指纹、真实命令/结果和报告，决定是否关闭S13-REVIEW-001。保留首次需修改及所有失败/修复/重测；开发自检不等于本次独立复验。即使复验通过也保持review，A人工接受仍留空，不开始下一故事或Git写入。

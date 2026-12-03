# 发给原评审聊天的R25-01复验请求

回到**原故事2.5首轮评审聊天**，继续使用同一项目目录`D:\UserData\Documents\ChatGPT\软件工程项目`。该聊天未参与产品修复；本次修复由原开发聊天完成。无需新建X/Y目录或用参与修复的开发聊天替代独立复验。复验结束后返回原开发聊天，再安排人工验收。

复制以下请求：

```text
请继续对故事2.5的R25-01做原评审独立复验。先完整读取根AGENTS.md和_bmad-output/project-context.md，再读取正式2.5及技术/UX契约、首评evidence/reviews/2.5/round-01/report.md和findings.json。

本次只复验/记录，不修改产品，不启动子agent；中文、每批最多三个问题，顺序执行。保持review/in-review，不代填人工验收、不标done，不暂存/提交/推送Git，不开始2.6。

修复材料：evidence/acceptance/2.5/repair-01/report.md、failure-history.json、preflight.json、delivery/manifest.json。请读取delivery/source.patch完整故事差异（真实完整基线a0b9dfd65b29c27b0bc6f30f90e53d8ab1331c0a/main）、source-increment.patch修复增量及实际源码，核对新增文件全文/原字节与构建指纹。不是仅凭开发结论关闭；原首交付delivery和首轮“需修改”及全部红测保留未覆盖。

重点复验：
1. 原PATCH/原ID GET持续悬挂时，切到已有本人登记或空目标，当前目标立即能核对、创建、更新、取消/确认结束；不是先释放旧响应后才断言可用。
2. 新目标新PATCH仍悬挂时，旧成功/异常/finally不能清新busy、改新context/feedback/result或重新加载旧目标。切回原目标时保留原ID未确认信息，不以新N/当前值反推原请求成功或失败、不自动重放；新原ID GET悬挂时旧finally同样不得解锁。
3. 失权/换身份/卸载清理、版本先验/当前资格/本人归属/已结束及CSRF保护保持；旧页面前后退、目标返回、unknown与R/N隔离继续核对。新内存未确认记录只存原ID/账号/服务器/代次，不持久化，不新增历史功能或请求取消承诺。

建议独立运行原pending-operation-probe.mjs的4项（修后应通过），新增frontend/tests/update-pending-operations.test.js及全部前端；重新构建并核对指纹。使用新虚构环境运行scripts/verify_update_registration_pending_edge.mjs（经repair-01/run_browser.py --script ... --output 新目录），核对两个模式的实际行为/第三连接；必要时复验原主流程/晚响应/前序受影响路径。原pending-target-edge.mjs是“断言缺陷仍存在”的历史复现程序，退出0只说明复现完成，不能直接当修后验收程序。

旧前端/晚响应脚本关于“返回即context为空”的预期现已按本次明确要求增强为“原ID核对后可操作”；其首失败、模拟Promise修正和重测均保留，注意核对没有删除旧响应保护。新增14项回归在原字节上14失败、修后通过；原独立4项也是修前失败/修后通过。开发自检不自行关闭R25-01，请由本原评审独立决定是否关闭及有无新待修。

仅用虚构隔离库/MockSMTP，不操作个人库、个人配置凭据、真实邮件或AutoDL。Git检出六项仍未执行、D22-01 medium/defer未关闭；本修复未改后端/迁移/锁。未来真实停用/启用/角色与全系统义务继续，实验A观察至北京时间2026-12-07 19:56:03不提前结算。当前仍13条94点接受、剩7条68点。

请在evidence/reviews/2.5/round-02/新建证据，保留首轮需修改/原编号和失败历史；记录参与关系、完整基线/源码状态、实际命令/结果/排除及R25-01复验处置。完成后将结论和路径交回原开发聊天。
```

开发自检已准备人工指南，但本次不提前安排/代填人工接受。若复验导致产品再变更，先回原开发聊天修复并更新指纹/相关复测，再由原评审复验。

# R32-01交回原评审聊天独立复验

目标目录：`D:\UserData\Documents\ChatGPT\软件工程项目`。
使用**已产生`evidence/reviews/3.2/round-01/report.md`的原评审聊天**；该聊天未参与本次修复。不是本开发聊天，也无需切换实验目录。复验后带实际报告路径、问题状态和结论回本原开发聊天，才接续人工版本准备/每批最多三项。

可直接转贴：

```text
请使用已安装bmad-code-review，对原首评R32-01作独立复验。项目目录D:\UserData\Documents\ChatGPT\软件工程项目；中文、顺序、无子agent，不自动修复、不暂存提交推送、不标done/代填人工、不开始3.3。

先完整读取根AGENTS.md和_bmad-output/project-context.md，接续原round-01/report.md、findings.json、handoff.md及原探针。读取正式3.2 AC-06/14/15/16/17、D-112和技术/UX原契约、完整实施规格与本次fix-001/report.md。冻结规格意图不变，原首评需修改及R32-01 open原件保持，本次只有开发自检，未自行关闭。

真实基线HEAD为323820e704002d5b372215d0295cd0c61606a21c/main，仍未提交。最新交付为evidence/reviews/3.2/fix-001/delivery/manifest.json、source.patch、documents.patch（完整累计故事差异/全部新增全文）及fix-only.patch、fix-documents.patch（相对修前工作区增量）。请自行核对真实基线、完整diff、指纹、构建、before-state.json和final-checks.json；原acceptance/3.2/delivery保持原首交付，不当最新版本。

产品仅修改frontend/src/auth.js：ack在途状态绑定既有operation与本次对象，新核实后当前合法ack不等待旧Promise；保留同次防重复、所见快照、旧响应run核对和旧finally只清本对象。ack自己的后续context仍属于本次确认，防双击不误报身份错误。没有后端/协议/数据/角色版本/权限/焦点辅助变更，没有自动重放。

请重点独立验证旧请求仍悬挂时新提醒“继续成员功能”和“关闭提醒”已能执行；再让旧响应晚成功/晚失败，覆盖新先结束/旧先结束，同次防重复及旧finally不能解除新ack，当前/后续用户活动与焦点不被抢走。还包括重核实同一快照、旧请求未真正发送、核实失败恢复，以及本次ack补核实期间防双击。

新模型回归frontend/tests/auth-notice-pending.test.js共11项，修前10项红测及后补10通过/1失败保留；最终前端583/构建通过。新两模式实际DOM矩阵scripts/verify_demotion_notice_ack_edge.mjs与verify_demotion_notice_ack_runtime.py，每模式9组；旧请求释放前已确认新ack发送并可完成。原3.2两模式各16组/各自重启、密码重置两模式/重启及新人工副本预检见fix-001报告和同名日志。请按影响独立执行，使用新的复验目录/标签保留历史；不要运行原“断言缺陷仍存在”的探针后把它预期不再成立误作产品回归。

首评已实际执行后端999全量，本次后端同字节未重跑；原开发995全量、64专项/去重999和仅收集999不倒写。本轮只改前端，必要后端联动由真实运行验证，不机械累加旧计数。Git原六项仍未执行、D22-01 medium/defer/open及O26-01 root-cause-unknown保持；既有四组本地日志缓存保留排除，规则/锁/0001—0008迁移/原开发失败/首评材料原字节保持。

只用新虚构隔离库/MockSMTP，不读写个人库或个人凭据、不真实发信/操作AutoDL。保持review/in-review、本人0/15/接受空、累计18条136点、3.3 backlog及R1—R3/未来交接/全系统义务。实验A观察至2026-12-07T19:56:03+08:00，不提前结算。

请保存本轮独立报告并决定R32-01是否关闭；不要回改round-01或fix-001的原open送审记录，不以开发通过替代独立复验。完成后让我回原开发聊天接续本人准备。
```

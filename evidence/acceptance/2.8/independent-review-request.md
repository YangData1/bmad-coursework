# 故事2.8新聊天独立评审请求

请在同一项目目录`D:\UserData\Documents\ChatGPT\软件工程项目`新开一个空白聊天，粘贴下方请求；这是新的独立评审聊天，不能使用参与本故事开发/修复的聊天。不切实验A的X/Y目录。完成后将报告路径和结论带回本2.8开发聊天；有需修问题由A确认后回开发聊天修复，评审聊天不参与修复。

```text
请使用已安装的bmad-code-review，独立评审故事2.8“核实后重新启用原服务器并保持旧登记结束”。中文逐步辅导，每批最多三个问题，顺序执行，不启动子agent。

项目目录：D:\UserData\Documents\ChatGPT\软件工程项目
先完整读取根AGENTS.md和_bmad-output/project-context.md，再读正式epics.md故事2.8全文及原需求/技术/UX契约、第二轮计划/R1—R3。

实施规格：_bmad-output/implementation-artifacts/spec-2-8-reenable-server.md
实施计划：evidence/acceptance/2.8/start-and-plan.md
开发报告：evidence/acceptance/2.8/report.md
失败历史：evidence/acceptance/2.8/failure-history.json
交付清单：evidence/acceptance/2.8/delivery/manifest.json
完整源码差异：evidence/acceptance/2.8/delivery/source.patch
文档差异：evidence/acceptance/2.8/delivery/documents.patch
证据清单：evidence/acceptance/2.8/delivery/evidence-manifest.json

真实基线完整HEAD：f0019481dfc9ce5ebce3a5e920138982357058c4
分支main，交付为未提交工作区。核验基线/源码和构建指纹，读取完整差异及全部新增文件，不只审HEAD或git diff遗漏新增全文。自行选择适用测试，并保留本评审新日志；不要修改产品代码、原证据或人工环境。

重点核查：启用只修改原服务器；重复目标态仅现状而跨周期旧相反请求检查版本；全部旧self/server_disabled字段保持；新N独立、唯一及多人共享；当前权限/CSRF/锁等待、故障共同回滚；P11同页普通确认/取消、跨操作管理版本合并、目标切换/悬挂/晚响应、未知结果原ID核对及焦点保护；两模式Edge、重启、完整虚构业务库SQLite backup/另路径恢复、全表关系/部分唯一/head和原库保持。角色任免/交接的真实联动仍归史诗3，隔离角色fixture不得冒充。

已有本地文件保留并排除，无需重复询问：
evidence/acceptance/2.7/backend-target-01.log
evidence/reviews/2.4/round-01/empty-npm-config/cache/
evidence/reviews/2.6/round-01/empty-npm-config/cache/
evidence/reviews/2.6/round-02/empty-npm-config/cache/
原日志已有脱敏副本上传。本次只读源码/证据，不读取这些未脱敏日志正文。

Git六项继续未执行，D22-01 medium/defer/open；不得运行临时仓库git add/checkout-index类用例或把其计通过。O26-01仍root-cause-unknown，R1—R3 in-progress，实验A按原安排观察至2026-12-07 19:56:03北京时间，不提前结算。累计接受仍16条120点、剩4条42点。

不读取个人配置/凭据，不操作个人数据库，不发送真实邮件，不操作AutoDL，不暂存/提交/推送Git，不修改项目规则，不生成递归ZIP/复制旧材料，不开始3.1。测试使用公共隔离及本故事新虚构副本，前端使用空npm配置；报告适用范围、排除及失败/修复/重测的充分性，不降低正式AC。

按事实报告有证据的问题/严重度/位置/验证方法，不设最低问题数，不代填A人工验收。请先保存独立评审报告，停在review；不自动done或关闭史诗2。评审后给出报告路径和结论供A带回原开发聊天。
```

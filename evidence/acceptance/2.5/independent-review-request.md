# 新聊天独立评审请求（2.5）

目标目录：`D:\UserData\Documents\ChatGPT\软件工程项目`。

在该目录新建一个未参与2.5开发/修复的空白评审聊天。不要创建X/Y副本、切换其他项目或沿用参与本次产品修复的聊天。完成后回原开发聊天，粘贴评审结论和证据路径；原开发聊天再处理修复/本人验收。本文件只是请求，不表示独立评审已执行。

可完整复制以下内容：

```text
请使用已安装的 bmad-code-review，对故事2.5“更新本人计划并按规则说明延期”做新聊天独立首评。中文逐步辅导，每批最多三个问题，顺序执行，不启动子agent。只评审与记录，不修改产品，不暂存/提交/推送Git，不开始2.6，不标done，不代填人工验收。

项目目录：D:\UserData\Documents\ChatGPT\软件工程项目
先完整读取根AGENTS.md、_bmad-output/project-context.md，再读取正式epics故事2.5及相关PRD、技术/UX契约、已批准规格_bmad-output/implementation-artifacts/spec-2-5-update-own-plan.md。

真实基线为a0b9dfd65b29c27b0bc6f30f90e53d8ab1331c0a/main，当前为未提交2.5工作区。核对evidence/acceptance/2.5/preflight-baseline.json、spec-approval.json和delivery/manifest.json；读取delivery/source.patch完整源码差异及新增文件全文、documents.patch、实际源码和证据。不要把HEAD当成当前源码，也不要仅凭开发报告通过。

唯一既有未跟踪目录evidence/reviews/2.4/round-01/empty-npm-config/cache/是已核实排除的npm缓存，保留并排除本次评审，无需重复询问。若出现其他无法解释的变动，先说明。

重点核对正式14项AC与逐项报告、全部失败/修复/重测历史，以及：
1. expected_version先于按最新原预计判断说明，具体延后/具体改unknown必填非空白；提前/unknown改具体未来及其他合法未延期更新不额外强制。冲突/错误不改内容或更新时间，严格未来按取锁后时刻。
2. 真实更新→结束、结束→更新两种受控独立请求/连接及第三连接结果，补2.4 AC08；旧R更新/结束不能影响后来新N、终态不得重开，结束不强加旧版本限制。
3. 当前资格/本人归属/admin-head无代改、CSRF、锁等待复核、回滚/503、未知按原ID只读核对且不推断历史/自动重放；旧草稿不静默换版，切目标/参数路由/历史/卸载/失权的成功与异常晚响应不得回填或永久阻塞新条。
4. 真实身份维护、共享新计划/本次说明/正确更新时间、过期派生不写库、两模式Edge/重启与相关回归；技术证据和本人验收分别核对。

仅用新虚构隔离环境/MockSMTP，不操作个人数据库、不读取个人配置凭据、不真实发信或操作AutoDL。适用后端测试必须继续排除backend/tests/test_git_checkout.py六项（内部会git add），D22-01继续medium/defer、未关闭；不将其当通过。未来真实停用/启用/管理关闭/角色联动仍由对应故事补验，不提前开发。

当前累计已接受13条94点、剩7条68点；2.5仅review/in-review。实验A观察至北京时间2026-12-07 19:56:03，不提前结算。R1—R3继续in-progress。

请在evidence/reviews/2.5/round-01/新建独立证据，记录所核对基线/工作区/指纹、实际命令/结果/排除、分级发现或0项发现，以及可复现依据。不要凑缺陷，不把顺序自检称独立多人评审。若有问题，只报告并返回原开发聊天修复；没有产品问题也保留D22-01和未完成验收事项。
```

评审前使用manifest核对当前源码/构建。修复后的新差异和回归必须另轮保留；原首评结论和失败日志不能覆盖。人工指南见`manual-check-guide.md`，待独立评审结论后在原开发聊天分批安排。

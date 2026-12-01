# 发给原评审聊天的复验请求

目录：`D:\UserData\Documents\ChatGPT\软件工程项目`。回到产生`evidence/reviews/2.2/round-01/report.md`的**原评审聊天**，粘贴下面整段；用途为R22-01/02修后复验。不要在本开发聊天自行关闭，不要求新开第三个聊天。评审完成后，将新增报告路径及结论带回本开发聊天；A人工检查和接受另行记录。

```text
请复验故事2.2首轮评审的实际问题编号R22-01和R22-02。A已授权原开发聊天修复；现已开发自检，等待你判断是否关闭。保留round-01“需修改”及全部失败/原证据，不覆盖原报告，不代填人工验收、不标done、不Git暂存/提交/推送、不开发2.3，不启动子agent，中文顺序执行，每批最多三问。

项目目录：D:\UserData\Documents\ChatGPT\软件工程项目
请先完整读取根AGENTS.md及_bmad-output/project-context.md；核对正式epics的2.2、技术/UX/验证契约和原报告evidence/reviews/2.2/round-01/report.md。当前1.7/2.1已接受整合，故事2.2仍review；旧冻结按历史处理。实验A仍观察至2026-12-07T19:56:03+08:00，不结算、不阻挡复验。

本次修复目录：evidence/acceptance/2.2/repair-01/
完整读report.md、preflight.json和delivery/manifest.json，核对当前磁盘指纹。真实HEAD/基线仍cd620e756c4252d56ad210e646dbf7bedfcd3fec，main；修前是你首评的未提交工作区，不是HEAD。新delivery/source.patch为相对该HEAD的完整累计源码/新增内容，documents.patch另列文档；repair.patch为相对已保存修前文件的本轮精确增量，不能只看git diff遗漏未跟踪新增测试。旧验收delivery保持原字节，新旧manifest分别代表两次真实工作区。

R22-01：frontend/src/usage-registrations.js的read包装finally，过时/被取代读取结束后，仅在当前操作/目标且仍idle或loading时转明确error，复用现有重试入口；不恢复旧内容或绕过资格，不自动重放登记POST。新增frontend/tests/usage-identity-overlap.test.js七项以真实createAuth和与组件相同的sync watch检查同人同目标两种context次序、网络/撤销/SESSION_RESET/换账号、保存前核实被取代不POST。修前测试r22-01-model-before.log明确失败，真实Edge修前r22-01-browser-before记录无重试、刷新恢复、库不变。修后runtime-after-03两模式都用真实focus/pageshow交错，明确重试后读回原ID、无旧内容/表单/登记POST；请独立核对是否充分修复，也查GET/保存在途及旧响应保护是否回归。

R22-02：scripts/verify_usage_registration_edge.mjs在点击“使用当前密码登录”后等弹窗关闭、identifier存在且fieldset可用，再走原login。补测通过真实auth/logout响应闸门证明确认未完成时不开始登录，释放后才继续；没有加sleep、去掉Tab断言或写Cookie。新导航助手scripts/usage_registration_edge_helpers.mjs还等待旧文档marker失效、新文档complete和SPA标题，以免Page.navigate只返回就让旧页满足下一断言。请核对状态同步而非盲重试掩盖问题。

本轮修前原样入口r22-02-before仍exit1/Tab应到密码，development/重启没执行；修复补测runtime-after-01误假设弹窗在整个清理期间保持打开而失败，已改为实际disabled状态；runtime-after-02的demo/重启通过，development一次rejected/P08导航白屏超时，底层原因未独立确定，原日志截图保留，没有声称整轮通过。补新文档同步后runtime-after-03原入口exit0，demo/development及各自重启完整通过，包括原49项/模式NFR-1、后退/失权/两种预计/未知一次POST/键盘和新交错/响应闸门。不要用原诊断副本或前一轮部分结果充当最终原工具通过。

本轮npm前端321 passed，build成功；选定前序后端172 passed，包含真实登记下撤销/重申/拒绝/找回不恢复/补正重审，以及member/head关联/换邮箱/改密/双入口/旧Cookie和重启。后台/app、迁移/约束、后台测试与依赖相对首评同字节，本轮未无故重跑完整599或NFR-2；原开发/首评各自30轮证据按同字节影响复用，不相加。全部具体命令/结果在repair-01报告。可重跑npm.cmd --prefix frontend test；必要浏览器复验使用uv run --frozen python scripts/verify_usage_registration_runtime.py --output 一个未存在的新证据目录，保留失败不覆盖。所有测试沿公共隔离，新虚构临时库/MockSMTP、真实迁移/外键/CSRF，不读个人配置/凭据/库、不发真邮件。

Git原test_git_checkout.py六项仍未执行。已核对你首评的无索引过滤补验，并在repair-01/git_filter_supplement.py以相同脚本（只改ROOT层级/输出位置）又执行六场景：hash-object clean/cat-file --filters smudge；保护三autocrlf/无保护负对照/输入CRLF及实际内容变更拒绝/动态0009升级备份，临时repo无index。不能把这写成原checkout-index六项通过。D22-01固定0006_probe重号仍为未修的基线债务，留未来明确允许临时仓库暂存时适配及真实索引检出验证，不擅自扩范围。

请在evidence/reviews/2.2/round-02/新目录保存复验报告、实际执行/失败/限制；保持原报告与证据字节。对R22-01/02逐项给出关闭或仍待修改的证据，再给当前适用AC及总判断；不要因为开发报告写通过就推定独立关闭。若你实际参与本轮产品修复，请如实说明参与关系。A人工操作/接受当前仍空，完成后把报告路径和结论交还A返回原开发聊天，不开始2.3。
```

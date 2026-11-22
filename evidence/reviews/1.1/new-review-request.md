# 复制到新聊天的故事1.1评审请求

项目目录：`D:/UserData/Documents/ChatGPT/软件工程项目`。

请使用已安装的bmad-code-review，对故事1.1“通过邮箱验证注册本人系统账号”执行新聊天顺序评审。中文交流，每轮最多三个问题；不启动子agent或并行评审。本次只评审，不自动修复应用、不标done、不提交推送、不开始故事1.2、T-02或其他故事，1.7/2.1继续实验冻结。

先完整读取根AGENTS.md及`_bmad-output/project-context.md`，再按来源读取正式epics中故事1.1全部14项AC及原始PRD/重发修订、架构、technical-contract、verification-plan、local-runbook、DESIGN/EXPERIENCE、当前冲刺状态、T-01接受和当前README。使用`evidence/metrics-protocol.md`记录真实会话和问题，未测数据留空，不编造发现数量、评审通过率或投入。

真实基线和当前HEAD：`8c3177de7754025502783871d8eae2a6eae4944c`。故事代码仍为该基线上的未提交工作区，不能只用git diff检查已跟踪文件。评审规格为`_bmad-output/implementation-artifacts/spec-1-1-email-registration.md`，完整交接为`evidence/reviews/1.1/handoff.md`。

当前封存输入全部位于`evidence/reviews/1.1/after-manual-03/`：

- `manifest.json`：真实基线/HEAD、逐文件SHA-256、排除项及受保护项。
- `complete.patch`：完整故事差异，包含未跟踪源码、测试、配置示例、文档和证据。
- `files.txt`：完整文件清单。
- `review-input.zip`：上述材料及当前输入文件快照。

先校验manifest与当前输入一致；若已有后续变更，请说明漂移并在新目录封存实际输入，不覆盖既有封存。根目录旧封存、after-real-mail/after-manual-01/02等均为历史，不替代当前输入。不修改、不删除、不纳入无关误生成日志；不改AGENTS/规则正文、0001或数据库摘要；保留SQL LF保护，不删真实数据库绕过问题。

开发结果：干净后端130项、前端7项、构建/安装/Vite/Waitress及Edge自动流程已通过；原失败和修复重测分别保留。开发自检不冒充本次新评审。请独立核对实际测试覆盖，按需要在临时文件库/模拟SMTP下复验，不能让test模式使用真实配置发信。

A已实际授权一封QQ注册验证邮件，并亲自收到验证码、用码注册、确认返回成功提示、同邮箱重复拒绝；只读核对账号/消费/关闭一致。另已提供正式Edge158.0.4370.33（64位），确认三字段错误、第1步Tab和焦点、100%约半屏窄窗滚动及长邮箱完整查看。真实证据见`evidence/acceptance/1.1/real-mail-summary.md`、`manual-acceptance.md`及原始JSON。精确CSS视口、第二步完整键盘及其余未做的异常人工项必须如实保留，不能以自动测试冒充A操作，也不能以单项结果推断全部AC/最终接受。

本次禁止自动发送或重发真实邮件；当前本机配置已可真实发送，授权码/密码/验证码/流程能力及真实账号字段不进入聊天、日志、截图或Git。必要运行使用临时库/MockSMTP，不覆盖本人真实账号，不建立head或提权。

重点追踪全部AC及PC适用项，包含注册唯一键/输入、scope/用途/代次/资料版本绑定、时效/连续错误提交、新码替旧及跨浏览器冷却、SMTP锁外一次有界调用/未知结果/回写失败/晚回调、账号创建与消费/关闭原子性、独立请求/连接并发和第三连接核对、CSRF/白名单/no-store、页面错误及结果不明先核对。密码登录尚未实现属于1.1明确范围，不应误报为该故事缺陷。

请把真实评审输出存到新的`evidence/reviews/1.1/round-01/`，记录实际聊天ID、真实基线和输入指纹、问题位置/证据/影响/优先级、实际验证及未执行项，给出通过/需修改结论。不得覆盖旧开发自检或失败；没有成立问题就如实报告，不为凑数编造。最终列明需修复或补验事项，并保持故事review，最终人工接受另在开发/验收聊天办理。

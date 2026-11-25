# 故事1.9 / S19-R1-001 原评审独立复验

**结论：复验通过，关闭S19-R1-001；当前待修改产品问题0项。** 修复后的旧Cookie清理、公共P03切回/重开及后续步骤经本聊天独立实跑通过，未发现新增产品缺陷。此为首轮问题的修复复验，不覆盖首轮“需修改”结论，也不表示故事完成或人工接受。

2026-11-25，北京时间；结论时钟观测为18:17:41（非人工点击或接受时刻）。沿已安装bmad-code-review，由原评审聊天单一评审者顺序核查，无子agent。只做评审与记录，未修改产品代码。故事review、规格in-review、人工0/15、接受空；真实QQ及用码闭环仍待验证，本故事8点未计入，已接受50点、1.7/2.1冻结保持。

## 范围与独立核验

先完整重读根AGENTS.md、project-context.md、[复验请求](../fix-001/recheck-request.md)及[修复报告](../fix-001/report.md)，接续首轮发现；重核正式故事AC-1.9-01/07/12与T§3、UE D-056/F2等公共找回/身份核实契约。原故事其余契约、完整代码审阅和后端结果接续[round-01](../round-01/report.md)，没有将开发自检当独立复验。

- 实际HEAD/基线仍为`6b94dc1c8b49bc0a25c614372a746819417661df`，main，索引无暂存。
- [scope-check.json](scope-check.json)：当前交付484文件、13保护文件、2派生文件共499项原字节指纹全部一致；首轮74份评审材料逐项不变。
- 相对首轮源码仅`frontend/src/auth.js`与`frontend/tests/auth.test.js`变化。完整故事28份源码补丁、仅修复增量均在新临时目录独立重放，退出0、内容全部匹配。后端/迁移/依赖锁/公共测试隔离源码未变。
- 修复入口为[auth.js:113](../../../../frontend/src/auth.js#L113)：仅对未认证状态的session_reset确认复用现有logout；busy时拒绝重复。成功退出可确认已清理；响应未知则经context核对。仍为SESSION_RESET、CSRF拒绝或核实失败时不宣称关闭，保留提醒/错误并允许手动重试。不写账号版本，不授予权限，不清理其他浏览器会话。
- 复核原客户端CSRF、身份代次及旧响应丢弃路径，后端logout仍只执行当前session.clear；资格撤销、管理员降级的已认证ack分支保持，不类推为退出。

## 实际执行与证据

所有命令顺序执行，前项确认退出后才运行下一项，均使用新输出目录；未覆盖任何旧证据。

| 本轮执行 | 结果 | 证据 |
| --- | --- | --- |
| `npm.cmd --prefix frontend test` | 202通过，0失败/skip | [日志](frontend-01.log)、[退出0](frontend-01.exit.txt) |
| `npm.cmd --prefix frontend run build` | Vite8.3.8构建成功 | [日志](build-01.log)、[退出0](build-01.exit.txt) |
| 未修改的原评审`round-01/probe_public_recovery.py`入口 | 点击/focus/直接重开都在P03，reset_form=true、modal=false；关闭后context401/LOGIN_REQUIRED | [结果](original-repro-01/results.json)、[原始调用](original-repro-01-invocation.log)、[实跑派生脚本](original-repro-01/executed-probe.mjs) |
| `fix-001/verify_recovery.py`两模式扩展 | demo、development均通过，Edge158.0.4370.33；每种模式三个独立profile，真实第二次找回遵守原60秒限制 | [汇总](recovery-runtime-01/results.json)、[demo](recovery-runtime-01/demo/edge/results.json)、[development](recovery-runtime-01/development/edge/results.json)、[调用](recovery-runtime-01-invocation.log) |
| `scripts/verify_password_reset_runtime.py`原找回两模式回归 | 双独立旧Cookie/双入口新旧密码/他人会话、旧共享晚响应、真实撤销/换邮箱、结果不明、两模式同库重启通过 | [汇总](regression-password-reset-01/results.json)、[demo](regression-password-reset-01/demo/edge/results.json)、[development](regression-password-reset-01/development/edge/results.json)、[调用](regression-password-reset-01-invocation.log) |

对应输出参数依次为`evidence/reviews/1.9/round-02/original-repro-01`、`recovery-runtime-01`、`regression-password-reset-01`（后两者同属round-02）。复用工具JSON内写死的`independent_recheck:false`或`independent_review:false`保留原样，本轮确实由原评审独立运行，归属见此报告和[execution-context.json](execution-context.json)，不改工具标签制造证据。

## 关闭依据

1. **旧登录拒绝及清理边界正确。** 真实第一次改密后，旧Cookie先401/SESSION_RESET，旧内容清除且提示用新密码登录。清理被模拟CSRF拒绝时只POST一次，仍为SESSION_RESET、提醒/错误保留；恢复后由人工操作脚本再次点击关闭，当前浏览器变401/LOGIN_REQUIRED。仍无本人/共享权限，不是客户端跳过当前授权。
2. **公共找回及流程能力稳定。** 点击、focus、pageshow、直接重开均不再被同一旧事件送回P01。验证码步骤、真实正确码已消费但验证响应在途、新密码grant步骤经切回均保持，验证只POST一次，第二次正常改密成功后本人以原ID2登录；head对照仍ID1且登录有效。demo/development分别实际等待59265/59247毫秒后通过正式发码门禁，首轮流程已经消耗的时间计入原60秒；没有改时钟、数据库或规则数值。
3. **异常与旧分支有证据。** 本轮前端全量含新增六项反例：正常清理、退出响应丢失后已清理/仍失效/核实失败、CSRF拒绝及手动纠正、清理在途防重复和排队核实；同时保留并执行原登录/退出在途、旧context丢弃、降级保留成员态和撤销本人入口用例。未知结果只GET核对、不自动重放退出；未确认清理则不返回成功。上述未知细分为模型测试，真实Edge扩展另外验证CSRF拒绝和实际Cookie，未将模型断言称为全部真实浏览器故障注入。
4. **原功能回归保持。** 原两模式脚本再次验证两份旧Cookie各5入口清理前401/SESSION_RESET、旧密码拒绝、新密码双入口同ID、其他账号会话不变、晚共享响应不回填。真实换邮箱/撤销后找回无共享权、head归属保留与重启后状态一致；前端清理不改账户auth_version。扩展场景两次实际改密才使ID2版本到3；原回归各实际改密账号的版本为2，未把“关闭提醒”算成改密。

据此，首轮AC-01/12的S19-R1-001阻断分支已解除；AC-07原有失效与内容清理要求保持。对本轮修复范围无新增需要处理的产品问题；不为凑数列问题。

## 历史、记录更新及未执行项

- [首轮报告](../round-01/report.md)、首轮findings的open历史及两轮失败原件保持不变；最新关闭记录见[findings.json](findings.json)。原open是该时点事实，不能回写成首轮通过。
- 开发修前196通过/6失败、修后202，扩展工具等待错误、短暂约1.18秒执行重叠及后续顺序重跑均保留在[开发failure-history](../fix-001/failure-history.json)。本轮无产品测试失败；两次只读路径猜测不存在、最终机械检查先查尚未生成的final-checks链接而失败，均另记[本轮执行历史](failure-history.json)，纠正后完成，不计产品问题。
- 本轮只同步`evidence/issues.csv`中001的独立关闭状态/时间/复验证据，并向实施规格Review Triage Log追加本轮结论；不改规格冻结块、规则主文、故事/冲刺状态、人工记录或开发报告。送审manifest继续代表修复送审时点；上述两份记录变化与新round目录在[final-checks.json](final-checks.json)显式列出。
- 后端源码未变，本轮**未重跑464项后端套件**；464通过仍属于首轮独立执行。原审核/换邮箱/context/IDNA专用完整浏览器脚本本轮未另外全套运行；读取开发回归证据，本轮实际执行范围仅上表，不扩大宣称。
- Edge为机器操作：真实HTTP/Cookie/键盘，focus/pageshow由CDP注入，截图经本评审目视核对；不是A亲自切窗或人工验收。刷新丢内存能力的契约仍保持，不因本修复提供恢复旧grant能力。
- 本轮运行使用新`.analysis/review-isolated-*`源码副本、虚构配置/库、新生成工具口令和MockSMTP；未读个人配置/既有凭据、不操作个人库、不启个人服务、不发真实邮件。真实QQ闭环仍待验证，AC-13未完整通过；A仍0/15且未接受。
- 登记/终态保留、真实任免/降级/交接及完整NFR按后续故事承接；1.7/2.1继续冻结。未修产品、未暂存/提交/推送、未开始其他故事或实验。

**当前交接状态：代码评审问题已全部关闭；故事仍review，等待真实QQ验证、本人检查及明确接受。**

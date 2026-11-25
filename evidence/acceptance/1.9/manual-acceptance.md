# 故事1.9人工记录

A已在原评审第二轮复验通过/001关闭后，明确开始本故事隔离本人检查（D-167）。已完成机器环境核对与启动smoke，M-01—M-15（第四批重做、M-13进度澄清后）均已收到A符合预期的实际反馈，当前本人确认15/15；M-11具体观察时间未提供，保持空值；A已在最终汇总后明确接受故事1.9（D-169）；首次显式时钟观测2026-11-25T21:32:10+08:00，非消息精确时刻。开发自动测试、Edge脚本、截图和启动smoke均不填作人工通过。个人有效分钟/等待等缺测保持空值。

| 检查 | 当前实际结果 | 反馈及证据 |
| --- | --- | --- |
| M-01 独立会话/有效对照 | A确认符合预期 | [第一批实际反馈](manual-session-03/batch-01-feedback.json) |
| M-02 公开找回/错误定位 | A确认符合预期 | [第一批实际反馈](manual-session-03/batch-01-feedback.json) |
| M-03 相同密码拒绝 | A确认符合预期 | [第一批实际反馈](manual-session-03/batch-01-feedback.json) |
| M-04 正常完成/不自动登录 | A确认符合预期 | [第二批实际反馈](manual-session-03/batch-02-feedback.json) |
| M-05 两份旧登录失效 | A确认符合预期 | [第二批实际反馈](manual-session-03/batch-02-feedback.json) |
| M-06 双入口/其他账号保持 | A确认符合预期 | [第二批实际反馈](manual-session-03/batch-02-feedback.json) |
| M-07 换邮箱旧grant失效 | A确认符合预期 | [第三批实际反馈](manual-session-03/batch-03-feedback.json) |
| M-08 正式撤销/联系资料保留 | A确认符合预期 | [第三批实际反馈](manual-session-03/batch-03-feedback.json) |
| M-09 撤销后找回无共享权 | A确认符合预期 | [第三批实际反馈](manual-session-03/batch-03-feedback.json) |
| M-10 Mock失败/未知 | A重做确认符合预期 | [重做反馈](manual-session-03/batch-04-retry-01-feedback.json)；[前次差异](manual-session-03/batch-04-feedback.json)保留 |
| M-11 刷新/实际到期 | A重做确认符合；具体观察时间未提供 | [重做反馈](manual-session-03/batch-04-retry-01-feedback.json)；机器原10分钟截止另列，不代填本人时间 |
| M-12 窗口/键盘/长邮箱 | A重做确认符合预期 | [重做反馈](manual-session-03/batch-04-retry-01-feedback.json)；[前次差异](manual-session-03/batch-04-feedback.json)保留 |
| M-13 未知结果/核实故障 | A明确确认a/b/c实际操作、提示和计数符合 | [第五批实际反馈](manual-session-03/batch-05-feedback.json)；安装卡点历史保留 |
| M-14 head原ID/归属 | A确认符合预期 | [最后两项实际反馈](manual-session-03/batch-06-feedback.json) |
| M-15 同库重启 | A确认符合预期 | [最后两项实际反馈](manual-session-03/batch-06-feedback.json) |

本人确认完成15项（M-01—M-15，第四批重做后；M-11具体观察时间缺测）。最终接受：A明确“接受故事1.9”（D-169）；accepted_at=2026-11-25T21:32:10+08:00（首次显式工具时钟观测）。后续按[指南](manual-check-guide.md)每批最多三项，保留原反馈、差异、修复及补查过程。

真实QQ收信：D-168授权范围内已实际SMTP尝试1次/accepted，A已确认真实收信、用码并成功改密回登录；[本人收件与改密反馈](real-mail-session-01/receipt-and-reset-feedback.json)。两份旧登录失效、双入口新旧密码、其他账号对照及同库重启已获[最后一批本人确认](real-mail-session-01/final-batch-feedback.json)；最终停服先有差异，澄清后监听已清空。密码、授权码、验证码不入聊天或证据。登记、日常任免/交接和完整NFR继续待对应范围验证。


2026-11-25T18:25:11.368647+08:00 本人检查准备：已完整核对round-02报告/findings，当前待修改产品问题0；已评审源码与副本/构建一致，业务仍为虚构初始状态。复用修后副本02，本次记录见[manual-session-03环境核对](manual-session-03/environment-check.json)和[启动smoke](manual-session-03/smoke-01/results.json)。机器过程不算A结果，第一批M-01—M-03已准备指导，等待反馈，0/15/接受空，真实QQ未授权/0封。


2026-11-25T18:35:45.460017+08:00 A回复“全都符合”，仅对应上一批M-01—M-03，记录本人3/15。另用mode=ro只读核对同一虚构库：原ID2/email_version1/auth_version1/active/member，找回挑战错误数1且已消费，一次grant未消费/未作废，观测时尚余488秒；符合相同密码拒绝后未改密的状态。密码、码、能力明文未读取或记录。下一批M-04—M-06待A实际操作反馈，review/接受空/50点/真实邮件0保持。


2026-11-25T18:43:49.296144+08:00 A对第二批M-04—M-06回复“都符合预期”，记录6/15。只读虚构库核对甲原ID2/auth_version2/active/member、一次grant已消费，乙仍原ID3/旧邮箱/version1/auth_version1/active/member，head/profile/申请与初始保持。本人多窗口操作结果来自实际反馈，机器只核对数据库不替本人验收。第三批M-07—M-09待反馈，review/接受空/50点/真实邮件0保持。


2026-11-25T18:53:47.252757+08:00 A对第三批M-07—M-09回复“都符合预期”，记录9/15。指定虚构库mode=ro核对乙仍原ID3、当前邮箱revoked-current19@example.org、email_version2/auth_version2、revoked/member及revocation_seq1；旧邮箱grant在原截止前已作废且未消费，新邮箱grant已消费。甲仍active/version2，原head/profile/申请保持。本人操作与只读核对分列见[第三批反馈](manual-session-03/batch-03-feedback.json)。第四批M-10—M-12待本人执行，实际10分钟到期需记录观察起止；接受空/review/50点/真实邮件0及冻结1.7/2.1保持。


2026-11-25T19:47:43.576372+08:00 第四批M-10—M-12先收到A“都符合预期”；补问M-11起止时A回复“未记录时间”。随后mode=ro核对指定虚构库：ID4/ID5各仅一代failed挑战、未消费/未新增grant，ID4邮箱未变，Mock控制仍failed，与本批全部预期不符。未将原反馈扩大为完整通过，也不据此认定产品缺陷；A要求“上述任务你重新发给我我重新执行一遍”。原反馈/只读快照见[第四批差异](manual-session-03/batch-04-feedback.json)，新指导见[重做批次](manual-session-03/batch-04-retry-01-issued.json)。当前完整通过仍9/15，后续三项尚未开始；不补造起止时间、不改库或时钟。review/in-review、接受空、50点、真实邮件0及冻结1.7/2.1保持。


2026-11-25T20:09:24.995075+08:00 A对M-10—M-12重做回复“全部符合预期”，累计本人确认12/15。只读核对ID4的unknown码已消费、长邮箱由P05换绑至email_version2后新找回码已消费，ID4/ID5登录版本仍1且资格none，Mock已恢复accepted。ID5挑战创建2026-11-25T19:51:29.227+08:00、验证消费2026-11-25T19:53:02.489+08:00、原截止2026-11-25T20:01:29.227+08:00，grant沿同截止且未消费，核对时已过期；这些均为机器字段，不是本人观察时刻。A未提供本次具体起止值，留空，不声称发出到期POST。前次概括反馈、差异与要求重做原件保持。下一批先仅M-13，分验证响应丢失、最终响应丢失及身份核实故障三步，辅助脚本只供A手工在隔离页安装，尚未执行本人故障；M-14/M-15随后。接受空、review/50点/真实邮件0及冻结1.7/2.1保持。


2026-11-25T20:12:55.163449+08:00 M-13a安装辅助脚本时，A报告Edge DevTools粘贴保护，输入“允许粘贴”（含中文弯引号）后出现VM27:1 SyntaxError。仅记录人工操作卡点，不判产品失败、不记M-13通过；辅助脚本指纹与已发指导一致，助手未操作本人浏览器。纠正为控制台手动输入无引号的四字解锁提示，再核对脚本准备反馈；见[安装卡点](manual-session-03/batch-05-installation-issue-01.json)。当前12/15，review/接受空/真实邮件0保持。


2026-11-25T20:17:52.476375+08:00 A在只要求确认辅助脚本“已准备”提示的消息后回复“都符合”，仅记录安装成功，不扩展为M-13a/b/c故障结果。原粘贴警告/中文引号语法错误历史保持；本次记录见[安装反馈](manual-session-03/batch-05-installation-feedback-01.json)，下一小批仅[M-13a](manual-session-03/batch-05a-issued.json)等待实际界面与计数反馈。本人完整检查仍12/15，接受空/review/真实邮件0保持。


2026-11-25T20:20:00.172953+08:00 初将A“都符合”仅按上一条要求的安装提示理解，随即只读发现ID4已实际改密，补问实际进度后A明确回复“M-13a、b、c都已完成，提示和计数均符合预期”，据此记录M-13通过、累计13/15，不要求重做。真实请求后的页面响应丢弃、POST计数、核实故障及恢复来自A反馈，助手未遥控窗口；只读核对原ID4/auth_version2/email_version2/none/member，先次grant未消费且随新代作废，后次grant已消费，原head/profile/申请保持。安装警告/语法错误及进度澄清过程均保留于[第五批反馈](manual-session-03/batch-05-feedback.json)及其前置记录。M-14/M-15继续待本人操作；review/in-review、接受空、50点、真实邮件0及冻结1.7/2.1保持。


2026-11-25T20:29:42.065817+08:00 A对M-14/M-15回复“都符合预期”，Mock本人检查累计15/15，非最终接受。两份旧主管登录失效、新密码双入口及本人同库重启结果来自A反馈；只读核对原ID1/auth_version2/active/admin、唯一head slot1/account1/version1保持，主管grant已消费。甲仍active，乙仍原ID3/新邮箱/revoked，原profile/申请不变；未代填重启精确时间。真实QQ仍0封/未获本故事发信授权；A指定地址后准备全新专用隔离库，拟发收同址安排须另列完整方案并等待明确确认。前次差异、重做及安装卡点历史保留。review/in-review、接受空、50点及冻结1.7/2.1保持。


2026-11-25T20:36:52.353658+08:00 真实QQ准备：A本轮提供单一邮箱地址，按拟发收同址准备全新专用虚构库（非授权）。新地址仅由内存Mock预置至ID2，普通成员及主管对照均通过原API/CLI建立；另检查副库验证单封守卫/无批准拦截/用途和目标隔离/重启预算/真实Waitress Mock启动，正式待验证库无找回flow/grant、无预算文件。工具只在取得匹配本计划摘要的明确用户批准后允许启动，并在本机getpass收取授权码、仅存进程内存。完整待发信说明见[真实QQ准备方案](real-mail-session-01/pre-send-plan.md)。此刻send-approval不存在，真实邮件0/实际收信和闭环未执行，review/接受空/50点保持。


2026-11-25T20:41:11.162009+08:00 A在完整真实QQ范围展示后回复“确认”，按D-168记录本故事新隔离库/指定发收同址/找回主题/最多一次SMTP尝试授权，不沿用1.8授权。已生成匹配计划摘要的[send-approval](real-mail-session-01/send-approval.json)，仅由本人本机隐藏输入授权码并启动服务；本批先准备新口令、两个独立甲旧登录及主管有效对照，尚未发码。只读新库无找回flow/grant、目标ID2版本与资格保持；实际邮件仍0，真实本人结果待反馈，review/接受空/50点保持。


2026-11-25T21:04:02.402394+08:00 真实QQ准备批获A“符合预期”，记录本人已本机输入授权码/启动8029、查看本轮工具口令、两独立甲登录和主管/共享查询对照、resetter未登录，尚未发码。助手仅GET核对demo/schema5/mail_configured及mode=ro核对目标ID2/auth_version1/email_version2/active/member，无找回flow/grant/发送预算或发送结果文件；四新profile目录存在，未读取Cookie或秘密。反馈见[setup-feedback](real-mail-session-01/setup-feedback.json)。按D-168既有授权继续下发一次真实发送→本人收信→原截止内改密批，真实邮件此刻仍0；不重复请求授权，不代填收信或成功。review/接受空/50点保持。


2026-11-25T21:09:54.247780+08:00 A对一次发码/本人QQ收信验证/设置新密码回P01批回复“符合预期”，据实记录真实收件和用码，不代填收件精确时刻。原send-result的SMTP1/accepted及当时收件未确认字段保留；后续本人收件事实记[receipt-and-reset-feedback](real-mail-session-01/receipt-and-reset-feedback.json)。只读核对唯一找回flow/generation1、验证码消费、grant消费及关闭共同落库，原ID2/auth_version2/email_version2/active/member保持，原head/profile/申请指纹不变。实际SMTP1，额度已用，不新增发送；最后旧登录/双入口/同库重启与停止服务批待本人反馈。review/接受空/50点及冻结1.7/2.1保持。


2026-11-25T21:21:43.869742+08:00 A对真实QQ最后三项回复“都符合预期”，记录两份独立旧登录拒绝/清内容/关闭后LOGIN_REQUIRED及公共P03切回、双入口旧密码拒绝/新密码原账号、其他主管/共享有效对照及本人同库重启保持。首次只读监听仍在，补问后A明确“还没最终停止，我现在按Ctrl+C停止”；现Get-NetTCPConnection确认8029监听为空，保留澄清原话和前后观测，不补造精确停服时刻。只读重启后仍原ID2/email_version2/auth_version2/active/member，单代flow关闭、码及grant消费，原head/profile/申请指纹不变，SMTP总1/accepted、预算文件保持。真实收信→用码→改密→双入口/两旧登录→重启闭环完成，见[最终真实反馈](real-mail-session-01/final-batch-feedback.json)。Mock15/15；仅等待最终汇总后A另行明确接受，review/in-review、accepted_at空、50点及冻结1.7/2.1保持。


2026-11-25T21:26:31.156417+08:00 最终汇总已整理，Mock本人15/15及本轮真实QQ完整闭环证据齐备，首轮P2已原评审独立关闭。等待A阅读[最终汇总](final-acceptance-summary.md)后另行明确接受，不将各批“符合预期”当最终决定。M-11本人观察时刻缺测、最终停服澄清及全部旧历史保持。当前review/in-review、accepted_at空、累计50点，本故事8点未计，1.7/2.1冻结；未暂存提交推送或开始其他故事。


2026-11-25T21:35:02.019292+08:00 A明确接受故事1.9，接受决定D-169，原话“接受故事1.9”；Mock15项与QQ本轮1次完整本人闭环之后、最终汇总已展示后作出。本记录不回写较早未接受/0封/差异时点，原证据保持。规格和原生done，计8点、累计58点；历史和缺测限制不变。见[接受决定](acceptance-decision.json)和[收口](closeout.md)。仅文档/状态同步，不访问业务/个人库或凭据、不重跑测试、不新增邮件、不Git暂存提交推送/下一故事；1.7/2.1冻结。

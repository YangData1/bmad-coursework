# 请原评审独立复验 S19-R1-001

请在原评审聊天继续顺序复验故事1.9首轮唯一P2产品问题S19-R1-001。开发修复及自检已完成，尚未由独立评审关闭；原round-01报告/findings/open及两轮失败均保持。不要据本报告直接标通过或done，不代填人工验收，不启动子agent，不暂存/提交/推送或开始冻结1.7/2.1及其他故事。

项目根：`D:\UserData\Documents\ChatGPT\软件工程项目`。先完整读取[AGENTS.md](../../../../AGENTS.md)与[规则主文](../../../../_bmad-output/project-context.md)，核对正式1.9 AC-01/07/12及相关身份/UX契约。真实HEAD/基线仍为`6b94dc1c8b49bc0a25c614372a746819417661df`，main，索引无暂存；先核对实际Git及下方全部原字节指纹。

修复面仅`frontend/src/auth.js`及`frontend/tests/auth.test.js`：确认SESSION_RESET提醒时，复用现有CSRF退出/结果核对，清理当前浏览器失效Cookie。未确认清理时保留错误/提醒，busy防重复；无其他会话/账号版本变更。重点独立确认：

1. 原失效Cookie先401/SESSION_RESET、旧受保护内容清除及正确重置提醒。关闭成功后当前Cookie已清理，context401/LOGIN_REQUIRED；其他账号或其他独立Cookie仍按各自状态核验，不能因客户端“看过提醒”绕过服务端。
2. 关闭后公共P03点击/focus/pageshow/直接重开稳定；验证码flow及新密码grant步骤、验证响应在途切回不因同一旧事件被销毁，仍可正常完成；刷新丢失内存能力按原契约重办。开发扩展已在两模式对同账号实际等待原60秒后再次找回，不改数值/库/时钟。
3. 清理CSRF拒绝、退出响应丢失但已清理/未清理及核实失败时不谎称成功，不自动重放；可人工核对重试。确认/登录/退出在途及旧响应处理、原撤销/降级提醒分支和其他账号会话保持。

入口：[开发修复报告](report.md)、[仅修复增量](fix-only.patch)、[修前源码/首轮材料指纹](preflight.json)、[当前完整故事补丁](delivery-01/source.patch)、[所有新增/修改文件](delivery-01/files.txt)、[当前manifest](delivery-01/manifest.json)、[最终机械核对](final-checks.json)。完整补丁含当前28份源码，已从真实基线重放；仅修复补丁也以修前原件独立重放。74份首轮独立评审材料以及原开发交付派生材料保持，旧manifest为其原时点，不回写为修后状态。

证据：[修前196通过/6失败](runs/frontend-red-01.log)、[修后202通过](runs/frontend-green-01.log)、[构建](runs/build-01.log)、[原评审反例原入口通过](original-repro-retest-01/results.json)、[两模式扩展](recovery-runtime-02/results.json)、[最终顺序原找回](regression-password-reset-02/results.json)、[context](runs/regression-context-02.log)、[换邮箱](regression-email-change-01/results.json)。本轮后端未变、未重跑464项；首轮后端通过结果保持原归属。工具等待失误及最初两项回归约1.18秒重叠与后续顺序重跑详见[failure-history](failure-history.json)，不要抹去或当新产品缺陷重复计数。

独立复测可直接运行未修改的首轮`probe_public_recovery.py --output <本故事新目录>`；扩展入口为`uv run --frozen python evidence/reviews/1.9/fix-001/verify_recovery.py --output <本故事新目录>`。输出不可覆盖。若再执行pytest，沿公共隔离普通入口；所有运行只用新虚构配置/库/MockSMTP，不启动个人服务、不读取个人instance或凭据，不发真实邮件。

当前仍review/in-review，人工0/15/接受空，真实QQ待验证/发信0，累计50点，1.7/2.1冻结；后续登记/任免/交接及完整NFR保持。请按实际复验决定是否关闭001，并独立记录新问题或验证限制；开发者未代填结论。

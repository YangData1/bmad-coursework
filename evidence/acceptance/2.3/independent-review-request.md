# 故事2.3新聊天独立评审请求

请在Codex的主项目目录`D:\UserData\Documents\ChatGPT\软件工程项目`新建一个空白评审聊天。请核实该聊天未参与本故事开发或修复；不要把本开发聊天的顺序自检称独立评审。无需切到实验A目录，也不创建X/Y条件。

复制以下全文到新聊天，评审完成后把报告路径和结论带回原2.3开发聊天；有问题由开发聊天接续，本评审聊天不直接修产品。

---

请使用已安装bmad-code-review独立评审故事2.3“查看服务器各成员计划与当前联系信息”。中文逐步，每批最多三个问题，顺序执行，不启动子agent，不凑缺陷数量。

项目根：`D:\UserData\Documents\ChatGPT\软件工程项目`。先完整读取根AGENTS.md及`_bmad-output/project-context.md`，再回查正式`_bmad-output/planning-artifacts/epics.md`故事2.3全部13项AC和所指PRD/技术/UX契约。已批准实施规格为`_bmad-output/implementation-artifacts/spec-2-3-shared-server-plans.md`，实施/验证说明在`evidence/acceptance/2.3/report.md`，原基线及批准记录在同目录。第二轮计划v1.1、首轮回顾R1—R3和D-201接续。

真实故事基线为完整提交`dbc6d5b4e0498a600113b1c04c5bdac232155707`，标题`feat: create and verify own server usage registrations`，分支main；本故事为未提交工作区，不把HEAD本身当当前源码。先验证commit存在、索引/保护文件状态，独立从该基线和当前磁盘重建完整差异，含所有未跟踪新增源码/测试/工具。核对`evidence/acceptance/2.3/delivery/manifest.json`、`source.patch`、`documents.patch`及`evidence-manifest.json`；新增全文已含source.patch，不只审最新摘要或漏掉新增测试。无需复制旧故事材料、制作ZIP或递归封存。

重点验证：真实服务器新增→两成员2.2登记→第三成员无本人登记读取，P07/P08当前资料同源；撤销遗留及查询者当前权限、稳定账号归属、资料/邮箱/改密联动；at到时/unknown/真实空表/更新时间不变；同一只读快照授权并查询的前后次序、默认日志提交等待、独立连接/请求和第三连接证据；旧页/pageshow/focus/后退/同目标核实重叠/快速切目标/晚响应；加载失败恢复、字段白名单、转义、no-store及持久缓存；NFR-1有效数据+正向对照+8身份完整入口逐项零泄露。不要把模拟SMTP、合法终态/角色/既有说明fixture计作真实邮件或未来更新/结束/停用/任免操作通过。

执行与风险相称的独立测试，使用公共conftest隔离、虚构临时库、真实迁移/外键/CSRF和MockSMTP；不读个人配置、数据库或凭据、不真实发信。参考根目录命令：`uv run --frozen python -m pytest --ignore=backend/tests/test_git_checkout.py -q -s`、`npm.cmd --prefix frontend test`、`npm.cmd --prefix frontend run build`。本故事两模式Edge/重启入口为`uv run --frozen python scripts/verify_shared_server_plans_runtime.py --output evidence/reviews/2.3/round-01/runtime-01`（必须新输出目录，保留失败）。与2.2相关原Edge回归也按实际影响核对。

Git原六项未执行和D22-01继续追踪；原模块内部临时仓库git add/checkout-index仍不在本任务授权内，不运行、不自动关闭、不报通过。固定0006_probe重号债务未修；若发现本故事另增风险请单列依据。NFR-2原三类30轮不由读竞争替代，也不把重跑数字相加。

当前累计接受11条81点。开发自检后停review，独立评审和A人工验收尚未填；不标done、不代填人工接受、不开始2.4。实验A继续观察至2026-12-07T19:56:03+08:00，未结算；发现真实相关原产品缺陷返工按原口径记录，不改首评历史或编造工时/反馈。

只在新的`evidence/reviews/2.3/round-01/`保存报告、问题及独立执行证据，不修改原开发/旧故事证据或已批准规则，不暂存、提交、推送或进行远端Git操作。无待修问题也如实报告，不凑数。完成后提供结论、每项有证据的发现/严重度/位置/复现、实际验证和排除影响，以及返回原开发聊天的交接说明。

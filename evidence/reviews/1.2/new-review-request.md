# 新评审聊天完整请求

项目目录：`D:\UserData\Documents\ChatGPT\软件工程项目`。

现在委托评审故事1.2“使用邮箱或系统登录名登录同一账号，并能退出”的完整未提交交付。请使用已安装的bmad-code-review；中文、每轮最多三个问题、顺序工作，不启动并行子agent。当前聊天是新的评审聊天，开发自检不能当成独立评审结论。

1. 首先完整读取根`AGENTS.md`和`_bmad-output/project-context.md`。按来源索引读取epics故事1.2全部范围/11项AC/依赖及联合接续、当前sprint-plan/sprint-status/preparation、相关PRD/A/T/V/R、正式DESIGN/EXPERIENCE、README、1.1收口及实际代码、`evidence/metrics-protocol.md`，不要凭开发报告或旧聊天重建需求。
2. 核对实际目录、完整HEAD及真实工作区。故事基线为`ff10927b0a1a5063864b91fe88a4106eacad82e3`。开发实现尚未提交，sprint-status应为review、执行规格in-review；1.1仍done、T-02未开始、1.7/2.1冻结。
3. 先读`evidence/reviews/1.2/delivery-01/manifest.json`、`files.txt`及`complete.patch`，核对逐文件SHA-256、基线与当前工作区。`review-input.zip`有当前输入快照。差异必须包含未跟踪新增代码/测试/证据；普通git diff会遗漏。本次四个派生输出自身不递归自包含，旧轮次封存仍作为输入纳入；唯一无关根日志原样保留并列在excluded_unrelated，其余相关新文件均需评审。若指纹不同，报告具体漂移并取得真实新差异，不能沿用旧封存假装一致。不暂存、不提交、不推送。
4. 实际评审后端双入口键与原值密码、错误输入、会话清理/CSRF新token/拒绝不切身份、当前版本/权限/白名单/no-store、锁外哈希和最终hash/version复核、bootstrap边界、显式退出及其他会话保留。检查前端P01/P05、路由/切回/pageshow/pagehide/实际历史后退、核实失败/结果不明、防重复/清密码/旧响应不回填、长内容/键盘/正式tokens。不能以隐藏导航或测试根本没数据证明完整NFR-1。
5. 核对实际测试，不只看报告：`uv run --frozen python -m pytest -v -s`、`npm.cmd --prefix frontend test`和`npm.cmd --prefix frontend run build`。按改动风险在新输出目录运行`uv run --frozen python scripts/verify_auth_runtime.py --output evidence/reviews/1.2/round-01/runtime`，必要注册回归使用`verify_registration_runtime.py`并指定另一个新目录。禁止覆盖已有失败/重测。可用`verify_auth_runtime.py --worker --port 8012`手动操作隔离账号，具体见人工指南。所有工具强制临时库/MockSMTP，不能发送真实邮件或动个人数据库。
6. `test_auth.py`中hash/auth_version推进及active/admin/head均是故事允许且明确标注的受控测试前置；不是找回/审核/初始化/角色变更功能。实际1.9/1.6/3.x等联合回归仍待后续，D-056三类完整提醒也按各故事接入。不要为本故事生成申请、审核、T-02、换邮箱、找回、冻结1.7/2.1代码，不能创建万能账号或关闭正常模式head保护。
7. 保留0001/0002原字节/摘要和.gitattributes SQL LF保护，不删库、不重写摘要，不升级锁/架构以便测试。秘密、授权码、个人密码/邮箱、数据库、无关日志不入评审证据；不要要求A把密码发到聊天。
8. 先报告真实评审结论及问题，给严重程度、准确文件/行号、触发步骤、原始规则/AC依据、影响和最小修复方向。无问题可以如实通过，不编造问题数；开发测试失败与产品缺陷分开，不冒充A人工已验收。按metrics协议追加本评审会话/问题/投入记录，可靠数据不足留空。证据存`evidence/reviews/1.2/round-01/`等新轮目录，重要真实决定接续最新decision-log编号；规则正文修改须先完整展示并获A批准。
9. 本次只评审并记录，不自动修复、不标done、不替A填写人工接受、不进入下一故事、不提交推送。若发现问题，留给后续明确修复任务；无问题也仍等待A实际检查和明确接受。

开发交付入口：`evidence/acceptance/1.2/report.md`（逐AC/实际测试/失败重测/未执行项）、`manual-check-guide.md`（启动、隔离前置及人工步骤）、`evidence/reviews/1.2/self-check.md`（仅开发自检）、`_bmad-output/implementation-artifacts/spec-1-2-login-logout.md`。

# 新评审聊天完整请求：故事1.3

项目目录：`D:\UserData\Documents\ChatGPT\软件工程项目`。

请在这个新聊天中对故事1.3“申请成员资格、查看本人结果并补正或重新申请”进行独立代码评审。使用已安装的bmad-code-review，中文、每轮最多三个问题、顺序工作，不启动任何子agent。不实施修复、不改人工验收结论、不标done，不暂存/提交/推送，不进入T-02、1.4或下一故事。技能关于并行、强制凑问题数或自动修复的默认建议以本请求及根AGENTS规则为准；没有实证问题就如实报告。

先完整读取根 `AGENTS.md` 和 `_bmad-output/project-context.md`，不得假定普通Markdown自动加载。随后按来源索引读取正式epics中故事1.3的全部11项AC/依赖/实现边界、最新PRD及M1原账号重申修订、相关架构/technical-contract/verification-plan/local-runbook、正式DESIGN/EXPERIENCE中的P04/P05和身份/失败流程、当前冲刺/准备/sprint-status、metrics-protocol、README、1.1/1.2收口及实际相关代码。已批准业务/架构/规则如有冲突先报告，不为实现降低标准。

实际基线为 **49c0d668d1ad6ad13bc99ae3f665d8616e708598**，当前开发在原main工作区，尚未提交。请重新核对完整HEAD、实际目录和Git状态。源码审阅入口：

- `_bmad-output/implementation-artifacts/spec-1-3-membership-application.md`：原生执行记录，规格in-review、冲刺review；仅为执行索引。
- `evidence/reviews/1.3/delivery-01/source.patch`：基线至当前完整源码差异，包含未跟踪新增的SQL、后端、前端、测试和工具，不含历史evidence正文。
- `evidence/reviews/1.3/delivery-01/documents.patch`：当期说明/追踪/决策的针对性差异。
- `evidence/reviews/1.3/delivery-01/files.txt`及`manifest.json`：全部当前改动含未跟踪文件、原字节大小和SHA-256、排除和派生文件自哈希边界。请以实际工作区核对，不能只读旧HEAD、仅tracked diff或把补丁视为最终实现已提交。
- `evidence/reviews/1.3/delivery-01/evidence-index.md`：必要证据清单与大小；历史材料仅按真实路径/基线Git引用，不读取或重包历史ZIP/完整补丁。
- `evidence/acceptance/1.3/report.md`及`evidence/reviews/1.3/self-check.md`：开发自检、逐AC映射、失败/修复/重测及未执行边界。这些不是本新聊天的独立评审。

评审重点：

1. 本人申请GET/POST只以当前会话为对象；查询参数/对象ID替换、其他申请人/普通成员、自授approved/active/admin、邮箱替换、旧Cookie、CSRF错误均不能越权。申请详情和原因不公开，不从申请approved推导当前active。
2. 新增0003、原0001/0002/摘要及SQL LF保护；只建当前申请和最小verified_profiles。提交只写申请，不改profile、accounts、角色或登记；平台键独立唯一、本人原关联允许、他人已核对占用拒绝且不泄露；两份未审核草稿不预占关联。无新长度限制或额外字段。
3. 补正/重申沿原账号和唯一申请；版本/提交时刻/本轮审核字段原子更新，失败保留旧原因。BEGIN IMMEDIATE之后重验当前身份/资格/版本/关联；双首次、双补正、等待失权/版本改变/关联被占、忙和中段回滚要有真实请求/独立连接/第三连接证据。
4. P04同页状态、P05摘要、完整本人导航、加载/失败/空/结果不明、普通输入保留、键盘/长文本/1280×720/1440/窄窗；no-store、转义、敏感数据不进URL/持久存储，切回先核实、旧响应丢弃，未知结果只GET核对、不重放提交或密码。保留IDNA和1.2的准确context时序修复。
5. 原生test临时库/MockSMTP强制隔离。`scripts/verify_membership_runtime.py --worker`生成随机临时工具口令，仅在被忽略的.analysis本机文件；不贴口令/授权码/配置到聊天、日志或Git。不要使用个人数据库，不主动真实发信。审核结果/撤销/profile fixture仅验证申请人分支，正式产品无测试或自批准入口。不能把fixture当真实审核/撤销/T-02或完整F1通过。
6. 独立运行适当测试并记录真实版本、锁、当前源码指纹、请求/数据库结果。已知工具失败原件和重测保留，未来联合回归按原故事接续，不能提前计通过。不得递归封存evidence或旧ZIP/补丁；本轮无需新源码快照包。

请在 `evidence/reviews/1.3/round-01/` 保存本新聊天的真实评审基线、输入指纹、测试输出及报告。报告明确是否需修改，每个成立问题给出优先级、当前准确路径/行号、可达触发、实际影响、契约/AC依据及最小处理建议；不成立发现保留验证依据，不为数量编造。同步真实问题/会话度量时按event+PC/ADR去重，缺测数据留空。

仍未执行：A本故事人工验收/明确接受、真实1.4跨角色审核和1.6撤销联动、T-02、E1-R1—R4后续实体/角色回归、完整NFR-1矩阵；NFR-2不适用于本故事。本请求只授权独立评审，开发自检不算首轮通过。

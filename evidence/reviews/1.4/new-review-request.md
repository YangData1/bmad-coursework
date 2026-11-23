# 故事1.4新聊天独立评审完整请求

请在新的Codex聊天使用已安装的`bmad-code-review`，独立评审“故事1.4：管理员核对申请并反馈审核结果”。本请求是交接材料，本开发聊天没有执行新聊天独立评审。

项目目录：`D:/UserData/Documents/ChatGPT/软件工程项目`。中文，零基础用户，每轮最多三个问题；顺序工作，不启动并行或其他子agent。只评审并记录，不修复产品、不代填人工接受、不标done、不暂存提交推送、不开始其他故事。技能默认并行、凑问题下限及自动done与本请求冲突时按本请求/项目规则执行；没有真实问题允许0项，不为数量虚构缺陷。

## 真实基线与送审输入

- 基线与开发HEAD：`289a9a443a31e95a308a2eacaad70b3f2e02b939`，main；当前为完整未提交工作区。请自行核对git rev-parse HEAD及实际status，基线不同或存在额外修改须明确报告，不能假定当前HEAD已经包含1.4。
- [delivery-01/manifest.json](delivery-01/manifest.json)：源输入与派生文件原字节SHA-256/大小；自身不自散列。
- [完整源码差异](delivery-01/source.patch)：包括全部未跟踪产品、测试及工具；不是仅git diff的已跟踪子集。
- [全部修改/新增文件清单](delivery-01/files.txt)、[文档差异](delivery-01/documents.patch)、[过程CSV差异](delivery-01/process.patch)、[证据清单](delivery-01/evidence-index.md)。历史T-02/1.1—1.3按真实基线和原路径引用，无递归ZIP/补丁正文包。
- 请先逐项核验manifest，再阅读当前源码/完整差异。代码或证据已漂移时区分原交付和本轮实际代码，不用旧指纹冒充当前状态；新增评审证据另存`evidence/reviews/1.4/round-01/`，不得覆盖开发证据。

## 必须先读取的正式依据

完整读取根`AGENTS.md`和`_bmad-output/project-context.md`，再按来源读取`epics.md`故事1.4全部11项AC、1.3审核真实接续和E1-R1—R4，以及最新PRD/原账号重申及适用修订、架构spine/technical-contract/verification-plan/local-runbook、DESIGN/EXPERIENCE的P09/P10/P04/P05/F1/F5及身份变化/确认；当前冲刺/准备/status、README、T-01/T-02及1.1—1.3最终接受收口、实际代码和`evidence/metrics-protocol.md`。历史进度不代替当前记录。

执行规格：`_bmad-output/implementation-artifacts/spec-1-4-membership-review.md`，应为in-review；原生1.4应为review，1.1—1.3 done、另16条backlog、累计23点。T-01/T-02不计点，1.7/2.1冻结。

## 实际变更与重点独立核对

新增管理申请列表/详情/审核接口族`/api/management/members/applications`，管理入口P09→P10同页选择/核对/页内审核，申请人P04/P05读实际结果。复用0003/0004，无新迁移；不改已应用0001—0004/摘要/SQL LF、锁或技术栈。当前身份提醒/ack承接已有授权UX，无任免/撤销/交接业务。

1. 审核是否在取写锁后重新读取当前会话auth_version/资格/admin或head、目标pending/版本/普通账号条件；匿名/普通成员/申请人无管理读取或写入，原因仅本人及有职责管理员，无权错误零详情，不能靠前端隐藏。
2. 通过是否同事务写profile/active-member/approved+审核元数据，拒绝是否必填原因并保留none/revoked及原profile；邮箱、密码、auth_version/head/稳定ID及其他账号不改，旧审核不能重置active管理员角色。
3. 平台键是否事务内重新检查且独立唯一；自己原关联允许，两pending草稿不预占，两申请同键及同申请相反决定真正独立连接重叠最多一者提交；旧版和补正两种先后及等待期间失权/版本/占用变化均正确。
4. 中段故障是否三个对象共同回滚、数据层不提前commit；busy503/冲突409/无权401或403/字段422分开；未知提交不自动重放，核对目标当前申请/资格/profile且不据现状重建本次超时一定成功。
5. 正式管理层级、实际目标/当前版本/已核对资料区别、读失败/空/处理中、长文本/字段焦点/键盘/窄窗、no-store/白名单/转义；身份暂停/换账号/目标切换/失权/晚响应不回填。普通审核不新增未批准确认；既有身份提醒小窗口焦点/Tab/确认不恢复权限。
6. 独立用真实1.1/1.2/1.3及T-02 CLI准备正常管理员/申请人，真实审核→本人结果→拒绝补正重审，并接续1.3对应AC；保留IDNA、登录切回恢复、旧响应丢弃、旧pending提示清理。不要用approved/rejected fixture代替正常闭环。

## 可复跑的隔离验证

从项目根执行，输出目录均须是新目录（不要覆盖以下既有开发轮次）：

```powershell
uv run --frozen python -m pytest -v -s
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
uv run --frozen python scripts/verify_review_runtime.py --output evidence/reviews/1.4/round-01/runtime-01
uv run --frozen python scripts/verify_idna_regression.py --output evidence/reviews/1.4/round-01/idna-01
uv run --frozen python scripts/verify_auth_context_return.py --output evidence/reviews/1.4/round-01/auth-context-01
```

按需要复跑原注册/本人申请脚本；独立调查不得将开发报告结论直接当自己的评审。runtime工具复制当期应用到.analysis临时目录，MockSMTP、原API及真实交互CLI，然后正常demo/Vite模式。普通admin及降级/撤销等受控fixture单独标明，不冒充尚未实现3.x/1.6。没有测试后门管理API。

个人库已实际只读核对仅迁移1/2、无head；**不得升级/初始化/修改个人库，不真实发信**。若确需个人库或真实邮件，先说明目标/备份/会修改内容，或原因/地址/用途，等A明确确认；本轮隔离评审不需要这些操作。密码/授权码/秘密不入聊天、证据、日志或Git，随机工具口令只在被忽略的.analysis私有文件/子进程内存。

## 开发事实与后续义务

最终开发自检：301后端/91前端、构建、runtime-06双模式Edge158.0.4370.33/重启，7组IDNA、原注册/申请、两路径各5种登录context时序通过。逐AC及失败见`evidence/acceptance/1.4/report.md`、`failure-history.json`和`self-check.md`。三项开发产品问题已修复，原失败/截图保留；开发自检不当作独立通过。请核对这些实际修复及完整现存差异。

1.6真实撤销、E1-R1登记保持、E1-R4真实任免/降级/交接及完整共享NFR-1、NFR-2登记三十轮仍待正式后续故事。不得提前实现/预生成1.7/2.1或把空入口算全系统通过。

请输出独立首轮结论（通过/需修改）、真实问题及来源/触发/证据/影响/位置/建议，区分产品与工具问题、已证实与未验证；记录独立聊天ID、真实完整基线、测试/输入指纹、原失败及未执行项。无可靠个人工时/消息数留空。若有问题仅记录、留后续明确修复，不在本次直接修改产品。维持review，A人工检查及最终接受留空；不开始下一故事，不写Git索引/提交/推送。

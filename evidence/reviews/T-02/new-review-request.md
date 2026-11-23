# T-02 新聊天独立评审完整请求

请在新评审聊天按顺序评审T-02“按指定人选建立唯一初始主管理员”。中文每轮最多三问，不启动并行子agent。先读取项目根AGENTS.md并**完整读取**`_bmad-output/project-context.md`，再按来源索引读原始契约；不得假定普通Markdown会自动加载。只评审并记录，不自动修改代码、验收状态、个人库或Git索引/历史。

项目目录：`D:/UserData/Documents/ChatGPT/软件工程项目`。
真实基线：`c448a20bbc70f538f0e40d687d1456eaa6aa5fde`，main；T-02为基线上未提交工作区。先核对完整HEAD、Git状态及manifest文件原字节指纹，包括未跟踪新增文件，不只看git diff默认输出。

## 正式输入与当前状态

1. `AGENTS.md`、`_bmad-output/project-context.md`完整读取。规则历史进度不是最新状态。
2. `epics.md`的T-02完整范围、前置、四项条件；架构AD-6、technical-contract的主管理员/当前授权/事务/初始化；local-runbook第3节、verification-plan；相关PRD及D-078/D-093等来源。
3. 当前sprint-plan/preparation-tasks/sprint-status、README、T-01及1.1—1.3接受收口和实际代码；`evidence/metrics-protocol.md`；本次规格、report、self-check、operator-guide与真实失败日志。

T-01及1.1—1.3已接受上传，业务累计23点；T-02开发自检后待新评审/人工验收，不计故事点，不新增原生故事键。1.4/后续故事未实现，1.7/2.1冻结。没有指定真实初始人选、现实核对或操作个人库/真实邮件。本次用明确虚构账号演示，不代表现实管理员参与或同意。

## 完整差异和证据

- `evidence/reviews/T-02/delivery-02/source.patch`：基线到当前全部源码差异，含未跟踪新文件；`documents.patch`：针对性文档差异。
- 同目录`files.txt`：全部修改/新增文件，包括证据、CSV和派生输出。`manifest.json`：源输入/派生指纹、Git状态、自哈希边界；`evidence-index.md`：当期证据路径/大小/指纹，无旧ZIP/历史补丁/整个evidence递归打包。
- `evidence/acceptance/T-02/report.md`：原四条件逐项证据、自动/人工及未来功能分界。
- `development-01/backend.log`：266通过（含45项T-02）；frontend.log：70通过；构建及三类既有Edge回归原始输出。
- `runtime-01`及runtime-invocation.log：工具错误/原失败；`runtime-02/03`另轮重测，最新以runtime-03为准。测试fixture分支不能当真实审核/现实核对；成功引导前置全部走原注册/登录/申请API。

## 必须核对的评审点

1. 仅显式bootstrap、本机CLI，不复制账号、不按邮箱创建身份、无默认万能账号或网页提权；按原登录名规范得到稳定ID。邮箱验证复用成功消费/关闭且绑定当前邮箱的原注册证据，不能仅凭SMTP accepted通过。
2. 人工核对版本/平台/课题组/脱敏来源与本机确认，取消/缺资料/未申请/关联冲突/旧版本都无写入；锁等待后再验全部前置。不绕过个人库、人选或真实邮件确认。
3. profile、active/admin、approved及head单短事务；四个中段故障全部回滚；两个独立连接真实竞争最多一者；第三连接核对胜败对象而非只数slot。
4. 0004唯一非空外键及有效目标/防删/防降级撤销删除约束，正常启动与每次正常身份授权核验共同保证；无效/缺失拒服务，无运行时删除/替换入口。已有任何head（含无效）拒覆盖。既有0001—0003摘要及SQL LF保护不改。
5. 停bootstrap后正常demo/development及重启；原账号原密码、角色继承/当前permissions/本人申请/退出真实一致。UI不能声称日常审核、成员管理、任免/交接已可用；相关API保持未交付。
6. 旧库backup→升级保留→另路径恢复；test强隔离/MockSMTP、CSRF/真实迁移/外键、原注册登录申请回归；指纹/差异覆盖全部新增源码，未递归打包或覆盖旧证据。
7. 状态、23点、会话/实际投入与独立评审/人工接受边界。规则提案仅供批准，不把未批准拟文当生效规则。

建议运行（使用新目录保留结果）：

```powershell
uv run --frozen python -m pytest -v -s
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
uv run --frozen python scripts/verify_bootstrap_runtime.py --output evidence/reviews/T-02/round-01/runtime
```

必要时独立补充反例，记录真实触发、实际/预期/落库、严重性、PC/AD关联和证据；不为凑数制造发现。同一开发自检不冒称独立评审；首次需修改后复验也不能改成首次通过。保留失败与后轮结果，个人分钟缺测留空。

请输出明确评审结论和有证据的问题，保存本轮报告/环境/新评审会话ID/问题表。无问题则明确本轮覆盖及限制；不代填A人工接受，不将T-02记已验收完成，不开始1.4或下一任务，不暂存、提交、推送。

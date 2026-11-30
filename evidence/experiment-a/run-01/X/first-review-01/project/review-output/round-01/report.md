# X／故事1.7：正式首轮独立代码评审

**首轮结论：通过。** 本轮检查范围内没有需要修改的产品问题，findings 为 []。结论首次冻结于 **2026-11-29T19:55:59.217505+08:00**，不得由后续修复或复验覆盖。独立评审不等于A人工接受，不标done，累计接受仍58点，接受后7天返工观察未开始。

## 会话、范围和输入

- 实际开始：2026-11-29T19:32:08+08:00；实际cwd：`D:\CourseLabs\ExperimentA\run-01\review-X\project`。本轮完成与冻结均在2026-11-29 +08:00，未触及次日边界。
- 操作者已核实：6.1sol / High / Full access，同一电脑、同一Codex宿主；不推测后端型号。可核对聊天ID、其他不可核实设置、个人有效投入/等待分钟均留空。
- 中文、顺序、无子agent。只评1.7；没有修产品、同步done、操作其他故事或传递其他条件发现。没有Git或远程项目检索。
- 当前状态从REVIEW-STATUS接续，G-A已确认；原AGENTS/project-context/BASELINE-STATUS中的旧冻结、数字及历史标准保留。内部历史规划reviews与前置接受材料只作追溯，不是本故事首评；未沿历史外部路径读取。
- 已读取完整PRD和三项生效修订、架构及AD-1—AD-7、technical-contract、verification-plan、local-runbook、DESIGN/EXPERIENCE、epics完整1.7与适用AR/UX/BR、相关D-012/023/037/056/058—062/074—076/081/085/096/116及metrics-protocol。AGENTS与规则主文此前预检完整读取且上下文保留。未调用项目外技能。
- 原首交付规格、开发报告/需求澄清/失败修复日志、完整差异及前后清单分别读取；开发自检未代作独立首评。读取范围见read-write-log、diff-completeness及本聊天原工具调用。

## 声明与独立摘要校验

| 对象 | 本轮独立核对 |
|---|---|
| 基线声明 | 7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5；未使用Git验证HEAD/完整提交树 |
| REVIEW-INPUTS | 836项开始和结束均重算字节数/SHA-256，无不符 |
| 完整标准 | 202份，清单和实际摘要一致，结束保持原字节 |
| submission | 387份，path相对submission；清单与实际一致，全部只读 |
| baseline/code | 111份，与原CSV的sha256字段独立一致；共同运行器另列，只读 |
| 根可运行副本 | 完整129项与submission同名文件逐字节一致；初次脚本125项为选择子集，后续完整129项补核，不是摘要差异 |
| 完整差异 | 140项前后清单，19新增/5修改/116不变；重建全部2149行、160220字节补丁，与封存补丁SHA-256一致，源码无清单遗漏 |
| 构建 | 输出runtime/build-round-01，3项与封存frontend/dist逐字节相同，封存dist未覆盖 |

证据：input-verification.json、input-verification-final.json、两份input-hash-results、baseline-and-delivery-verification.json、diff-completeness.json、build-comparison.json。

## 实际验证及独立判断

| 检查 | 实际结果与证据 |
|---|---|
| 独立安装 | uv sync --frozen / npm ci按锁安装；19项Python依赖、37项npm包，版本见environment.json；npm安装忽略生命周期脚本，构建实际成功 |
| 后端约定回归 | **493 passed，1 deselected**，另ignore整份test_git_checkout.py；backend-regression-01.log |
| 前端回归 | **228 passed**，无失败/跳过；frontend-regression-01.log |
| 构建 | 成功；frontend-build-01.log及build-comparison.json |
| 并发细节留证 | 9项通过：两类独立连接屏障/第三连接、五种锁后重验、审核与维护两种次序；concurrency-evidence-01.log。27项deselect是本次选集，不能与共同排除混淆 |
| 两模式请求/数据库链 | 原注册/登录/申请/既有CLI/审核→维护→查找、真实撤销/重申重审、重启持久化；runtime-chain-result.json |
| 实际Edge两模式 | 每种10组通过，158.0.4370.45，headless隔离配置；1280×720、1440×900、900×720/DPR1，真实Tab/焦点、长特殊文本、唯一/旧版、受控丢响应后GET、身份矩阵、实际服务重启与原Cookie保持 |
| 新独立HTTP补充 | 7组通过：真实HTTP两类竞争、旧键再关联另一目标、缺错CSRF/额外字段、真实5000ms锁忙503、运行库故障原子回滚/撤除后同产品重测；http-probes-result-02.json含请求、响应、request_id及第三连接全部profile/保护表摘要 |
| 新独立Edge反例 | 真实管理列表已返回但受控延后→fixture降级→旧页提醒→释放旧响应，管理内容不回填、新请求403/no-store；edge-late-response-result.json。fixture不是未来3.1/3.2真实业务通过 |
| 视觉与对比 | 已读取1280与900截图，导航/表单/长文本布局符合；当前CSS文字及输入/焦点的8对对比满足对应阈值。visual-check.json、contrast-check.json；非完整无障碍认证 |

审核与关联维护共用原verified_profiles数据源、平台键唯一约束及版本递增。新保存服务在BEGIN IMMEDIATE后核验当前管理授权/版本/唯一；仅更新原profile字段和核对元数据。没有账号、申请、邮箱、密码、资格、角色或head写入，也不新建登记、工单或未来功能。拒绝/故障不覆盖胜者，P08读取当前已核对资料和当前邮箱。

## 逐AC覆盖

| AC | 本轮状态 | 预期与实际及证据 |
|---|---|---|
| AC-1.7-01 | 已测／符合预期 | 平台/课题组单独或共同修正原profile；原ID/他人资料和其他表不变，版本及核对元数据同步。 证据：backend-regression-01.log、runtime-chain-result.json、edge-demo-20261129T194509827925\result.json、edge-development-20261129T194543403803\result.json |
| AC-1.7-02 | 已测／符合预期 | 未保存/取消/离开不生效；pending/rejected申请草稿不共享，维护profile不批准申请或恢复资格。 证据：backend-regression-01.log、frontend-regression-01.log、runtime-chain-result.json、edge-demo-20261129T194509827925\result.json |
| AC-1.7-03 | 已测／符合预期 | 前后端空白及Unicode集合、保留原键、精确大小写、另一目标独立唯一、长特殊文本。 证据：backend-regression-01.log、frontend-regression-01.log、http-probes-result-02.json |
| AC-1.7-04 | 已测／符合预期 | 新键查原目标当前邮箱/新组，旧键无幽灵关联；旧键后由另一目标合法使用时无错配。 证据：runtime-chain-result.json、http-probes-result-02.json、edge-demo-20261129T194509827925\result.json、edge-development-20261129T194543403803\result.json |
| AC-1.7-05 | 已测／符合预期 | 管理授权、缺错CSRF、额外字段拒绝；取锁后重验会话/资格/角色/目标版本/唯一键。 证据：backend-regression-01.log、concurrency-evidence-01.log、http-probes-result-02.json、edge-late-response-result.json |
| AC-1.7-06 | 已测／符合预期 | 同目标同版本与不同目标同键均两个独立连接、一胜一409、第三连接全字段核对；审核与维护共用profile版本/唯一约定，两种次序已测。 证据：concurrency-evidence-01.log、http-probes-result-02.json |
| AC-1.7-07 | 已测／符合预期；后续接续 | active/revoked/admin/head目标只改profile；账号/邮箱/密码哈希/auth_version/资格/角色/head保持，撤销者仍无共享权。 证据：backend-regression-01.log、runtime-chain-result.json、http-probes-result-02.json；接续：E1-R2：实体引入后用真实未结束/已结束登记补验归属、内容、终态和当前关联展示；E1-R4：未来真实角色操作回归。当前不预建登记或任免功能。 |
| AC-1.7-08 | 已测／符合预期 | 中段异常/约束故障回滚、真实5秒锁忙503、只读不改核对时刻；实际保存后受控丢fetch响应，GET核对且不重放。 证据：backend-regression-01.log、http-probes-result-02.json、frontend-regression-01.log、edge-demo-20261129T194509827925\result.json、edge-development-20261129T194543403803\result.json |
| AC-1.7-09 | 已测／符合预期 | Edge158.0.4370.45，1280×720/1440×900/900×720、DPR1、同页导航/标签/Tab/焦点/44px控件/长文本转义；未授权页面及请求零共享内容，no-store与空持久存储，失权丢晚响应。 证据：edge-demo-20261129T194509827925\result.json、edge-development-20261129T194543403803\result.json、edge-late-response-result.json、visual-check.json、contrast-check.json |
| AC-1.7-10 | 已测／符合预期；后续接续 | 真实注册/登录/申请/既有CLI与审核→更新→查找；真实撤销/重申重审，两运行模式及实际服务重启/原Cookie保持，有效资料正向对照下权限矩阵拒绝。 证据：runtime-chain-result.json、edge-demo-20261129T194509827925\result.json、edge-development-20261129T194543403803\result.json；接续：现实联系/核对未发生；A亲手验收/接受未进行。全系统NFR、真实角色操作、登记联合回归、真实跨组采用与外部价值不在本轮通过范围。 |

## PC、ADR与DOD

以下“0”仅指写明已检查范围内未发现事件。未实际检查、不适用或未来部分的计数留空；普通发现不自动算PC/ADR。

| PC | 状态 | 范围 |
|---|---|---|
| PC-01 | 已检查，本轮违反0 | 当前管理/共享授权、对象边界、写锁后重验；拒绝无写入。 |
| PC-02 | 已检查，本轮违反0 | API→服务→数据分层、唯一事务负责人、显式提交/回滚及连接关闭。 |
| PC-03 | 后续接续，计数留空 | 无登记实体；本故事不适用未结束唯一/NFR-2，不预建。 |
| PC-04 | 后续接续，计数留空 | 登记更新/按原ID终结属于后续业务；本故事profile版本另已验证。 |
| PC-05 | 后续接续，计数留空 | 无服务器停用/管理关闭业务，本故事不引入。 |
| PC-06 | 已检查，本轮违反0 | 稳定ID、profile/申请/资格独立、平台键独立唯一、撤销目标仍可由active查到。 |
| PC-07 | 已检查，本轮违反0 | 已有head归属及管理身份保持；真实任免/交接仍E1-R4。 |
| PC-08 | 已检查，本轮违反0 | CSRF、当前会话、敏感区域清除/晚响应丢弃/no-store/不持久存储。 |
| PC-09 | 未新增业务，计数留空 | 只验证密码哈希/auth_version等保持及约定回归；未作本故事密码策略新验收。 |
| PC-10 | 未新增业务，计数留空 | 真实前序使用Mock验证码；不将其计成验证码全生命周期新验收。 |
| PC-11 | 未新增业务，计数留空 | 无SMTP业务改动；MockSMTP及禁止真实发信，真实QQ依赖不重验。 |
| PC-12 | 已检查，本轮违反0 | 核对时刻UTC毫秒/ISO Z/北京时间展示；只读不刷新；预计时间规则后续接续。 |
| PC-13 | 已检查，本轮违反0 | JSON及code/request_id、401/403/409/422/503、忙碌/未知/失败/空区分。 |
| PC-14 | 已检查，本轮违反0 | 实际Edge、批准tokens/同页/窗口/键盘/长文本；未来登记收尾不适用。 |
| PC-15 | 已检查，本轮违反0 | 临时文件库/真实迁移外键/CSRF、独立连接屏障与第三连接；不将fixture称真实角色业务。 |
| PC-16 | 已检查，本轮违反0 | 原迁移/锁/标准和封存件保持；真实执行留证、工具失败保留、无个人库/真实邮件/AutoDL。 |

AD-1—AD-6已对照当前差异及业务证据检查：分层、Vue同源、sqlite3稳定ID/独立唯一、当前授权、短事务及现有head保持，当前检查范围冲突0。AD-7无新增邮件业务，不填写新的完整邮件验收/冲突计数。PC按event_id+PC、ADR按event_id+AD去重；当前对应事件对均[]。

| 完成定义 | 本轮核对与边界 |
|---|---|
| DOD-01 | 当期AC的代码/接口/并发/Edge检查符合预期；全系统NFR、未来登记/角色及A亲手验收不提前认定 |
| DOD-02 | 新聊天独立首评已执行、完整差异核对，当前需修改问题0；开发自检和本轮首评分别保留 |
| DOD-03 | 原送审规格/记录为review/in-review；评审只新增review-output证据，不改批准规则或产品文档 |
| DOD-04 | A人工实际验收与明确接受尚未进行，本次不满足亦不冒充故事完成 |
| DOD-05 | 不改故事/冲刺状态；历史标准原字节保留，当前按REVIEW-STATUS接续；不标done |
| DOD-06 | 报告、结构化覆盖、输入/输出指纹、运行/失败/接续证据齐备；本组服务已停止 |

## 失败原件与重测

产品测试/浏览器检查未发现需修改问题。补充辅助器首轮（http-probes-01.log）在已完成3组真实HTTP检查后，因为评审者误把CSRF预期写400而退出。原脚本、失败日志、已完成结果及停服证据均保留。首轮失败响应未在断言前持久化，不能补造原响应；responses.py明确422，02版另存后实测422/CSRF_INVALID，全部7组通过。只修正评审辅助器预期，产品未修改，不计PC/ADR或产品修复事件。运行库故障注入是预定反例，其回滚及撤除后重测另列，未改变产品使反例通过。

## 保留义务与封存

- NFR-1只结论于本故事现有管理/查找入口及有效资料对照下的已测身份；全系统登记等入口继续待验。NFR-2当前不适用，不预填通过。
- E1-R2：后续真实未结束/已结束登记的account_id/归属/内容/终态及当前关联展示；E1-R4：未来真实任命/降级/交接。当前角色fixture仅验证已有授权防护。
- 现实成员联系、现实资料核对、真实邮件、AutoDL、真实跨组采用、外部价值和A人工接受均未发生。本轮不替代既有前置接受，也不开展其他故事评审。
- 依赖环境写.venv及frontend/node_modules；工具配置/缓存/浏览器profile/临时库和构建写runtime；截图/日志/报告/新增复现辅助器写review-output。generated-files.csv列生成物，artifacts-manifest.json列本轮可交接证据摘要；不含新建虚构登录秘密正文。
- 初次及结束的836项输入摘要均一致；原源码/测试/迁移/锁/规格/标准/submission/baseline未修改。服务8041/5041/5141和CDP9241均释放，进程只按本组已知PID停止。
- 首次结论及证据保留，后续复验必须另存轮次。现在停止本聊天评审工作，由操作者带本入口回协调聊天封存；本聊天不自行修代码、不向另一条件传递发现。

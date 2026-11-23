# T-02 开发顺序自检（不是独立评审）

2026-11-23，基线`c448a20bbc70f538f0e40d687d1456eaa6aa5fde`，未提交工作区，开发聊天`01a20787-d63a-7e62-8a26-4e3c48de97c2`。按根AGENTS入口读取唯一规则主文/正式来源，未启动任何子agent。独立评审和人工验收未执行，不填首轮通过率或接受结果。

## 规格矩阵与实际覆盖

| 规格行 | 执行并通过的测试/证据 |
| --- | --- |
| 正常 | test_first_bootstrap_original_identity_normal_start_login_and_logout；runtime-03真实命令和正常模式Edge |
| 拒绝 | test_refusal_branches_no_partial_writes的15分支；explicit_bootstrap_required三模式；interactive_cancel；existing_head拒重复/覆盖 |
| 并发/故障 | two_independent_connections三轮屏障/第三连接；waiting_initializer锁后复核；each_midpoint四写阶段后故障全部回滚 |
| 正常运行防护 | database_guards十一类、无效目标/slot；missing_and_invalid启动；running_mode_identity损坏无数据；原边界探针对缺失/多行/空版本等继续验证 |

上述45项T-02均在全后端266项输出实际运行；前端70通过，构建成功。注册/登录/申请各自实际Edge回归与当期正常模式Edge通过。详见acceptance/T-02/report及原输出，未注册/未运行/未来依赖的检查不计通过。

## 顺序源码核查

- 复核新0004完整DDL/触发器、CLI、服务、数据层、接线、当前权限变化及完整差异，包括未跟踪新增文件；数据库表固定slot/非空唯一外键/正版本，触发器防删/无效目标/直接降级撤销删除及REPLACE；业务无删除、任免或交接入口。
- 初始化最外层服务唯一SQL事务；子操作不提交。预览/人工输入/确认在写锁外，BEGIN IMMEDIATE后重新读指定账号、邮箱验证、申请及关联；中段异常全部回滚，连接由opened显式关闭。邮件/哈希不在该事务执行。
- 原ID/邮箱/登录名/password_hash/auth_version/计数/创建时刻保持；申请与已核对资料分离；平台键只trim、保留大小写，唯一冲突不覆盖他人。原注册closed-flow/consumed-challenge绑定验证，不把发送成功等同邮箱验证。
- 正常模式启动沿require_head，新受保护身份核验同检查；bootstrap共享/管理permissions仍False。原会话读取当前角色；没有复制head标记或默认账号，没有新增HTTP提权接口。API仍统一错误/no-store，不把数据库/秘密暴露。
- 角色/能力文案明确当前已交付边界，Setup不误判bootstrap一定无head；原UX布局/导航不新增未来管理页面。
- 新迁移只0004；旧0001—0003、.gitattributes、锁、AGENTS/project-context及sprint-status原字节与HEAD核对一致。测试探针移到0005，不减弱原迁移摘要/LF/备份/回滚测试。
- 新运行工具复制应用到临时目录，worker路径限.analysis，前置用原API及MockSMTP；正常/CLI运行读取复制工作区配置，无真实邮件。备份检查显式close，首轮工具失败保留，不冒充产品故障或真实核对。

最后差异核查将资料不一致提示从“本人补正后再办”校正为核对实际申请与依据，避免误导pending可直接覆盖；15类拒绝另轮通过，状态/事务判断不变。开发自检未发现仍未修复的实现阻断问题；这不是独立评审通过结论。真实个人库/人选、现实核对和A本人操作均未执行，后续管理/交接和全系统FR/NFR仍待原故事。

## 证据与状态核查

完整源码差异/针对性文档差异、全部修改/新增路径及原字节指纹在delivery-02；未跟踪源码进入差异，不递归复制历史ZIP/补丁或整个evidence。捕获目录不可覆盖，manifest不自哈希。

T-02仅准备任务跟踪与规格in-review，原生故事和业务23点不变；无Git暂存/提交/推送、规则正文写入或下一任务开工。真实会话与观测范围单列T-02，分钟/等待缺测空缺；无独立评审发现，issues/metrics不编造数据。完整规则提案只更新事实/索引，PC正文保持，待A另行批准。

# T-01开发自检

同一开发助手顺序自检，未启动子agent；这不是新评审聊天，也不记首轮评审通过。

核对来源为根AGENTS、唯一规则主文、epics原T-01和完整架构配套、冲刺计划与metrics-protocol。实际测试及失败重测详见acceptance/T-01/report.md，最终应用与测试代码由clean-final的干净副本安装/构建和运行验证。

| 自检范围 | 代码/可观察依据 | 结论边界 |
| --- | --- | --- |
| PC-02/AD-1/3/5 | 接口只编排状态读取；数据库transaction用显式BEGIN/COMMIT/ROLLBACK，连接退出rollback/close；无executescript/ORM/全局连接 | 基础可用，未来业务服务仍须唯一事务负责人 |
| PC-07/AD-6/T-01条件4 | 正常两模式检查实际head有效指向；bootstrap当前仅运行页和csrf/status；业务表只在隔离探针出现，不在迁移/演示库中 | 无head正常模式实际拒绝，未把假fixture当真实head |
| PC-08/13/AD-2/4 | Flask-WTF全局接入；未知API有端点，修改请求先CSRF；统一JSON/稳定code/request_id/no-store；fetch只相对/api且无自动重放 | 已验证现有基础，登录版本/旧身份内容须随业务故事加入 |
| PC-13错误与静态 | API/缺文件不返回200首页；500不打印原始异常/秘密；busy503，未知API404，CSRF422 | CookieJar和API兜底真实缺陷已修，完整保留失败 |
| PC-15 | test在读个人TOML前先强制临时文件库/MockSMTP/CSRF；真实文件哨兵不变；请求用真实迁移和sqlite | 不冒称NFR或真实发信通过 |
| PC-16 | 连续编号/原脚本hash/user_version检查，升级先backup，失败DDL和版本共同回滚；干净锁安装和源码构建实跑 | 元数据备份探针不替代后续业务恢复 |
| 正式视觉基础 | 正式深蓝/蓝紫tokens、完整文字导航、提示/失败/焦点/窄窗；两运行路径实际Edge操作并检查截图 | 只交付运行准备页，无全站空页面和提前业务 |
| 范围/状态 | 原生sprint-status保持所有故事backlog，T-01单列送评审，无业务点；1.7/2.1无实现；规则原文/批准基线不改 | 待新评审、A实际接受，不自动done/提交/进入下一任务 |

检视了全部文本差异及源码/锁/证据范围；截图作为独立二进制证据按路径/指纹交接。没有将本轮自检替代DOD-02/DOD-04。完整差异可按handoff重新生成以捕捉交付文档的最后更新。

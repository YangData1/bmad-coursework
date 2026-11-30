# 规则及ADR证据映射

| 规则 | 核验结果 | 证据 |
| --- | --- | --- |
| PC-01 当前授权与对象 | 后端当前权限/对象白名单/锁后重验通过；F01单列PC-08 | backend/app/services/auth.py; member_profile.py; servers.py; backend-junit.xml |
| PC-02 分层及唯一事务负责人 | 接口→服务→数据；外层事务、故障回滚与关闭验证通过 | backend/app/data/database.py; backend-junit.xml |
| PC-03 登记唯一/多人共享 | 后续登记范围未执行 | 当前无registrations，不用清单并发替代NFR-2 |
| PC-04 登记版本/按原ID终结 | 后续登记范围未执行 | 当前无registrations |
| PC-05 停用/管理关闭/启用 | 后续清单维护范围未执行 | 当前无状态修改入口；0007只保存合法初始状态 |
| PC-06 稳定身份与资料独立 | 适用资料/资格/邮箱/密码/清单交叉通过；登记义务后续 | backend-junit.xml; artifacts/story17-runtime-20261130T120547755012/result.json |
| PC-07 唯一head及任免 | 保持原head/启动保护通过；真实任免交接后续 | backend-junit.xml; artifacts/integration-migration-result.json |
| PC-08 会话/CSRF/旧页 | 需修改INT-R1-F01；其余已测CSRF/代次/缓存/清单前置核实通过 | findings.json; counterexample-edge.log; frontend-tests.log |
| PC-09 密码/重置 | 既有回归及跨故事旧会话/资格保持通过；无新增密码策略 | backend-junit.xml; predecessor-smoke.log |
| PC-10 验证码绑定/时限/消费 | 既有回归/Mock联动通过；真实邮件未执行 | backend-junit.xml |
| PC-11 邮件异常/晚回调 | 既有MockSMTP回归通过；不新增真实投递结论 | backend-junit.xml; backend/tests/conftest.py |
| PC-12 统一时间/派生提示 | 适用库存UTC毫秒→三位Z→北京时间/只读时刻通过；预计派生后续 | test_servers_fix02; frontend/tests/servers-fix02.test.js; 两模式Edge结果 |
| PC-13 接口及结果反馈 | 当期JSON/错误/未知不重放/字段反馈通过；F01仍影响旧页核实 | backend-junit.xml; frontend-tests.log; 两模式Edge结果 |
| PC-14 正式视觉与交互 | 适用tokens/层级/同页/焦点/长文本/尺寸抽查通过，F01见PC-08 | visual-check.json; artifacts/long-server-edge-02/result.json |
| PC-15 测试隔离/真实路径 | 收集期隔离及新虚构API/CLI/独立连接通过；完整NFR后续 | backend-tests.log; concurrency-evidence.log; artifacts/integration-migration-result.json |
| PC-16 运行/维护/证据 | 新锁安装/构建/迁移/备份/重启/输入保护核验；排除/缺测如实保留 | commands.jsonl; inputs-start.json; inputs-end.json; failure-retest-unexecuted.json |

| ADR | 当前适用核验 |
| --- | --- |
| AD-1 分层单体/外层事务 | 适用实现与测试通过 |
| AD-2 Vue同源/两模式 | 适用两模式与页面路径通过；旧页核实F01关联 |
| AD-3 sqlite3/迁移/稳定ID | 适用空库/v5/v6/备份/外键/幂等通过 |
| AD-4 当前权限/会话/旧页 | 服务端通过，前端操作前核实存在F01 |
| AD-5 短写事务/并发/版本 | 适用清单/profile/等待失权/回滚通过；登记未引入 |
| AD-6 唯一head | 保留与启动保护通过；真实任免交接未引入 |
| AD-7 SMTP/挑战消费 | 既有Mock回归与联动；无新真实邮件授权或结果 |

适用AR/UX：AR-1—8、AR-10—14、AR-19/20、AR-30—32及head保持部分；UX-DR1—9、17、19—22、24—27、35—38及身份变化适用段。具体契约原文已读取，证据按22项AC追溯。未引入条款保留后续，未更改批准标准。

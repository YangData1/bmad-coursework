# 当期AC自动证据接续

均为整合开发自检；人工结论全为“待执行”。原22项正文/范围未修改，原X/Y首评不回填。

| AC | 本轮实际证据 | 本人检查 |
| --- | --- | --- |
| AC-1.7-01 | 原profile保存及其他表保持：test_real_original_profile_save_lookup_and_identity、两模式运行链；日志/JSON见report | 待执行 |
| AC-1.7-02 | 未保存/取消/草稿及真实撤销重申：对应后端用例及Edge步骤2；日志/JSON见report | 待执行 |
| AC-1.7-03 | 精确键/空白/自保留/占用/长特殊文本：member_profile相关输入测试和Edge；日志/JSON见report | 待执行 |
| AC-1.7-04 | 新旧键及仅课题组：原查询联动测试、两模式运行链；日志/JSON见report | 待执行 |
| AC-1.7-05 | 权限/CSRF/字段范围/锁后重验：test_authorization_privacy_csrf_and_read_only及waiting_write；日志/JSON见report | 待执行 |
| AC-1.7-06 | 同目标/争键/审批竞争：test_independent_overlapping_updates_third_connection_complete_winner及real_reapproval；日志/JSON见report | 待执行 |
| AC-1.7-07 | 账号/head/资格保持：原profile断言及test_profile_email_reset_servers_original_identity_and_all_old_sessions；日志/JSON见report | 待执行 |
| AC-1.7-08 | 中段回滚/忙碌/未知/只读：fault/busy用例、前端及Edge实际丢响应；日志/JSON见report | 待执行 |
| AC-1.7-09 | Edge三窗/Tab/长文本/隐私矩阵/晚响应：本轮Edge、前端284回归；日志/JSON见report | 待执行 |
| AC-1.7-10 | 真实注册/申请/CLI/审核/撤销/重申重审/重启：两模式运行JSON、实际Edge；日志/JSON见report | 待执行 |
| AC-2.1-01 | P09→P11保存及同对象状态：test_head_admin_create_second_member_read_and_restart及Edge；日志/JSON见report | 待执行 |
| AC-2.1-02 | 名称/说明/Unicode空白：test_validation_no_partial_record、exact_name、前端与Edge；日志/JSON见report | 待执行 |
| AC-2.1-03 | 重复不覆盖/精确键：exact_name及fix01重复只读测试；日志/JSON见report | 待执行 |
| AC-2.1-04 | 独立成员同ID/状态/版本/Z时间：fix01/fix02及Edge成员截图；日志/JSON见report | 待执行 |
| AC-2.1-05 | 真实正向共享与无权/CSRF：invalid_members及member_cannot_add，原1.5矩阵保持；日志/JSON见report | 待执行 |
| AC-2.1-06 | 同名/不同名双连接重叠及第三读：新增test_servers_two_overlapping_independent_connections_third_read；日志/JSON见report | 待执行 |
| AC-2.1-07 | 写等待后当前资格/角色/登录版本：waiting_writer；真实撤销/重置跨故事、Edge核实与晚响应；日志/JSON见report | 待执行 |
| AC-2.1-08 | 新增中段回滚/忙碌/失败读取：failure_rolls_back、write_busy；日志/JSON见report | 待执行 |
| AC-2.1-09 | 处理中/未知/只一次POST/GET核对：前端服务器用例与Edge Response断开；日志/JSON见report | 待执行 |
| AC-2.1-10 | 加载/失败/空结果/只读/深链接：前端模板/行为及Edge与后端边界；日志/JSON见report | 待执行 |
| AC-2.1-11 | 实际Edge键盘/三窗/长文本转义/状态/焦点：两模式服务器24项检查；日志/JSON见report | 待执行 |
| AC-2.1-12 | 空库/v5/v6升级/备份/外键/幂等、两模式进程重启及保留：本轮迁移JSON/pytest/Edge；日志/JSON见report | 待执行 |

后续登记/角色/真实使用/完整NFR部分继续按原故事接续；没有用虚构fixture代替未来真实业务接受。

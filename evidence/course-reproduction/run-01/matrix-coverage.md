# 已批准矩阵与开发执行对应

仅本工具开发验证；不是独立评审、故事重验收或教师通过。12项专项在targeted-03与cold-targeted-01分别实际执行，均12通过；以下重复引用不重复计数。

| 已批准Given/When/Then行 | 覆盖测试/实际运行 | 证据 |
| --- | --- | --- |
| 新检出装锁构建后prepare→虚构库/CLI唯一head/角色/共享计划 | test_prepare_real_api_cli_roles_and_shared_data；完整冷检出/安装/prepare；四账号Edge | cold-targeted-01.xml；install-python/node/build/prepare-01日志；edge-first-02/results.json |
| 已有目录/仓库或祖先/链接/网络路径→写前拒绝 | test_existing_directory_refused_without_writes、test_repository_and_ancestor_refused三参数、test_network_path_refused、test_junction_refused_before_read | 同XML全部PASSED；已有目录逐文件SHA256相等 |
| 污染环境→只用虚构目录，真实SMTP拒绝 | prepared夹具传入假数据库/秘密/SMTP/PYTHONPATH，公开结果无秘密，错误库未创建；test_smtp_configuration_refused、test_smtp_and_other_sqlite_hard_refused | 同XML实际运行；真实目标构造前被拒，没有真实SMTP连接 |
| 已准备且来源匹配serve→正常demo/登录/重启 | 默认8000实际启动、Edge四账号及共享/待审拒绝，新PID同库重启 | runtime-start-01/restart-01.json；edge-first-02及edge-restart-01/results.json |
| 端口占用/不完整/版本不符→拒绝，换端口 | test_busy_port_refused_and_owner_preserved、test_incomplete_directory_refused、test_changed_source_copy_refused；实际占用8000返回1/改8001启动 | 同XML；occupied-port-01-command.json；changed-port-01.json |
| 前台Ctrl+C→本服务退出、端口释放 | 三次真实PTY Ctrl+C，8000/8001可重新独占绑定；没有taskkill其他进程 | runtime-stop-01/02.json与final-stop.json；PTY宿主返回1单列，不伪写0 |

验收条目接续：新目录复现与无真实邮件已有开发证据；“新未参与聊天评审及本人必要确认”尚未执行，已准备独立请求并停in-review，不能打勾为已完成。

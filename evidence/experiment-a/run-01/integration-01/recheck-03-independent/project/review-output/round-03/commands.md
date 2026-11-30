# 本轮实际命令及来源

所有顶层工具命令均显式workdir为本project。commands.jsonl保存依赖安装、测试、构建、prepare及两模式Edge执行的真实开始/结束、子命令、退出码和日志；子进程cwd明确为runtime/round03/project。工具墙钟不换算个人有效分钟或等待。

顺序执行：install-python → install-frontend → frontend-focused → frontend-all → build → prepare → f01-demo → f01-development → extra-demo → extra-development → integration-demo → integration-development。

另直接执行本轮tools/assemble.py、static-check.py、collect.py、end-audit.py；node review-output/round-03/tools/independent-model.mjs；原Node脚本原字节复制到新运行根后执行node runtime/round03/project/review-output/round-03/profile-preflight-probe.mjs。独立脚本及输出均在本轮目录。没有调用smoke或guard-probe，没有收集pytest。

只读调查使用Get-Location/Get-Content/Get-FileHash、JSON整体解析、rg定向原文/行号和程序逐项SHA/字节核验；只在本project定位。Get-CimInstance只输出本运行根关联的python/node/msedge残留，Get-NetTCPConnection筛四指定端口；没有结束未知进程。版本检查和安装使用已安装系统工具，但未读取外部项目/个人材料。依赖下载由原锁决定，未作外网检索。

首次装配父目录错误和3次包装器打印编码错误见failure-retest-unexecuted.json。子测试0退出未因包装器失败重复运行。其余直接审计时刻未单独记录者不补造；精确聊天ID/消息数/个人分钟/等待缺测空。

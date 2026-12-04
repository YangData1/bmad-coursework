# 本评审工具失败历史

- REVIEW28-T01：独立包装器首次启动在被测命令执行前失败。Windows Python未安装tzdata，`ZoneInfo('Asia/Shanghai')`抛`ZoneInfoNotFoundError`，退出1；产品测试尚未开始，未生成backend-full-01日志或命令记录。完整异常见本聊天工具输出。仅将评审包装器时间改为固定UTC+08:00，未安装依赖、未改产品或原交付。随后使用同标签首次实际启动后端验证。
- REVIEW28-T02：一次只读定位命令误用Bash的`backend/app/{api,data,services}/servers.py`写法，PowerShell在执行前报`ParserError: Missing argument in parameter list`。随后列出三个完整路径重新检索成功；未据失败推断源码缺失，未改变被审文件。
- REVIEW28-T03：前端测试命令实际退出0，frontend-01.log和frontend-01-command.json均已完整保存；包装器随后向GBK终端输出含`✔`的日志尾部时抛UnicodeEncodeError，自身退出1。仅为评审包装器增加UTF-8标准输出，直接核对既存日志/命令JSON的517项通过和退出0，不把显示错误称产品测试失败，也不覆盖原日志或无理由重跑。

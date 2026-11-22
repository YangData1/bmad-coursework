# 首次运行验证失败

命令：`uv run python scripts/verify_runtime.py --edge --output evidence/acceptance/T-01/runtime-initial`

真实退出码1。迁移命令和无head正常启动拒绝已执行，Flask/Vite已启动；验证脚本在创建CookieJar时失败：`AttributeError: 'function' object has no attribute 'cookiejar'`。原因是脚本内`http()`函数与`http`包同名。此次不能计作运行整体验证成功，尚未进入Waitress/Edge阶段。

修复为直接导入`CookieJar`，重测保存在独立目录`runtime-retest`；原命令日志保留。验证脚本错误属于本轮开发自检修复，没有新业务/架构取舍。

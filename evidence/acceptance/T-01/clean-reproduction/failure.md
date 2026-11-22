# 首次干净目录复现未完成

命令：`uv run python scripts/verify_runtime.py --clean --edge --output evidence/acceptance/T-01/clean-reproduction`

真实退出1。干净目录中的`uv sync --frozen --group dev`、`npm ci`和Vite构建均成功；随后`uv run --frozen pytest -v`退出2，Windows应用程序控制阻止新生成的pytest.exe，错误4551。不能计作干净复现成功，也没有进入该轮Waitress/Edge。

改为同一锁定pytest的标准模块入口`uv run --frozen python -m pytest -v`，并清除子环境继承的VIRTUAL_ENV（首轮警告其指向原项目）。没有改动操作系统策略或全局工具。完整失败输出保存在本目录，重测另存`clean-reproduction-retest`。

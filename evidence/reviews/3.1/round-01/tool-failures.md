# 本轮工具失败与边界

全部开发失败和本轮失败均保留，没有改写为从未失败。

1. 开始加载时误调用不存在的`C:/Users/A/.codex/skills/../skills/nonexistent`，Get-Content退出1；随后完整读取实际`.agents/skills/bmad-code-review/SKILL.md`并解析配置。此读取没有执行评审层或修改任何文件，不算验证通过。
2. `frontend-540`实际npm子进程退出0，原始UTF-8日志记录540通过、0失败/取消/跳过。其外层`run_check.py`在日志和command.json已保存后，向GBK控制台打印✔字符时抛UnicodeEncodeError，外层退出1。原日志与命令记录保留；只给评审自己的runner增加stdout UTF-8设置，随后其他命令正常。没有改产品、没有重复累加测试数，也没有将外层退出1写成0。执行结果以子进程原日志和command.json的returncode=0为依据。
3. `focus-probe`退出0表示成功观察到R31-01，不表示产品符合焦点契约；两模式每份results.json都明确记录`focus_stolen:true`。未删除探针观察到的错误行为。

本轮没有全量重跑后端935项；935仅是独立收集数。实际执行90项任命/bootstrap、前端540项、构建、两模式原矩阵/重启和新增焦点复现。没有执行Git六项，没有临时仓库add/checkout-index。

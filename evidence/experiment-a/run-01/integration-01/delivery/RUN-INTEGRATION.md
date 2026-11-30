# 外部新虚构环境运行与复现

所有命令显式cwd为本候选project；独立评审副本同理相对本地根。先完整读取AGENTS/project-context及REVIEW-STATUS/INTEGRATION-STATUS。禁止操作主项目及个人配置/库、真实SMTP、Git暂存模块。依赖和标准不升级。

```powershell
uv sync --frozen
npm.cmd --prefix frontend ci --no-audit --no-fund
.venv/Scripts/python.exe -m pytest --ignore=backend/tests/test_git_checkout.py --deselect=backend/tests/test_registration_migration.py::test_real_0001_database_upgrade_backup_and_registration_constraints
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
```

本轮实际回归为539及专项4（去重541），复现新完整收集应是541通过/1指定排除；按实际结果报告，不能把预期写成已执行。

在尚无runtime的新评审副本才运行prepare一次；拒绝覆盖，失败保留另建新目录。不拷贝实验或整合私有runtime。

```powershell
.venv/Scripts/python.exe tools/lab_runtime.py prepare
.venv/Scripts/python.exe tools/lab_runtime.py guard-probe
.venv/Scripts/python.exe tools/lab_runtime.py smoke
.venv/Scripts/python.exe tools/integration_profile_runtime.py
.venv/Scripts/python.exe tools/integration_edge.py --mode demo
.venv/Scripts/python.exe tools/integration_edge.py --mode development
```

Edge检查自行启动/停止本组Waitress、Vite、独立headless Edge，8041/5041/5141/9241先核对空闲，不能结束未知进程。配置/验证码/虚构随机密码只存在本新runtime，禁止复制到报告；截图/脱敏result可归档。不是图形本人检查，不能由此接受故事。

v5升级复现（仅新副本；先读取脚本）：

```powershell
.venv/Scripts/python.exe tools/integration_prepare_v5.py
# 改cwd到本project/runtime/v5-source，用本project .venv/Scripts/python.exe执行tools/lab_runtime.py prepare。
# 成功后改cwd回本project：
.venv/Scripts/python.exe tools/integration_migration.py v5-source
```

工具从本地baseline/code导出原v5源码，虚构helper只把默认API装配模式设development，避免要求旧前端构建。当前实施曾保留失败v5-source，成功使用v5-source-02；这个差别见failure-history，不删失败目录。迁移器创建新upgrade-v5-to-v7.sqlite3并保留自动备份，拒绝覆盖。不要在当前已运行目录重复prepare/迁移。

产品正常bootstrap/init-db/backup/Waitress/Vite仍以原完整local-runbook及README为准；这些tools只给本轮虚构自检，不作为待主线产品，也不读取个人环境。当前所有服务已停止。下一步独立评审/人工检查按阶段提示，不自行启动其他故事或应用主项目。

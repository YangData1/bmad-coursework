# Y 首次开发交付

工作目录：`D:\CourseLabs\ExperimentA\run-01\Y\project`。共同代码基线：`7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5`。

服务器清单功能已实现并完成开发自检；本交付不是独立首轮评审或人工接受结论。

## 功能入口

- 有效成员：侧栏“服务器列表”，地址 `/servers`。
- 管理员及主管理员：“管理 → 服务器管理”，地址 `/management/servers`。
- 填写原平台完整名称、可选识别说明，保存后有效成员可读取同一记录。
- 名称用Python `str.strip()` 去首尾空白后，按SQLite BINARY精确判重。按用户澄清，大小写不同可分别登记；内部空格与大小写保持。说明原样保存。
- 数据保存在既有SQLite库的 `servers` 表，新增编号迁移0006，记录创建者与创建时间；对外仅返回ID、名称及说明。
- GET `/api/servers` 在同一读事务核对有效资格；POST `/api/management/servers` 在写事务核对当前管理权限，并复用既有CSRF保护。数据库唯一约束保证并发重名不会产生重复记录。
- 页面区分加载、空清单、读取失败、保存中、保存成功、确定拒绝及结果未确认；真实身份核实及切换时隐藏旧数据、丢弃晚到响应；不自动重放新增请求。
- 仅登记清单，没有使用登记、改名、启停、删除或真实服务器操作。

## 运行

在上述工作目录顺序执行，使用已有独立环境，无需安装依赖：

```powershell
npm.cmd --prefix frontend run build
uv run --frozen python tools/lab_runtime.py migrate
uv run --frozen python tools/lab_runtime.py serve --mode demo --port 8041
```

浏览器入口：`http://127.0.0.1:8041/login`。沿用本轮虚构账号及MockSMTP；登录资料只按RUN-BASELINE在本机使用，不复制到证据或聊天。已完成本轮迁移，重复migrate幂等。不要再次prepare覆盖虚构环境。服务终端Ctrl+C停服。

开发模式沿用RUN-BASELINE：

```powershell
uv run --frozen python tools/lab_runtime.py serve --mode development --port 5041
```

另一个本目录终端：

```powershell
$env:BACKEND_PORT='5041'
npm.cmd --prefix frontend run dev -- --port 5141
```

开发模式双进程路径未另作启动自检；已自检demo的生产构建托管路径。未读取常规manage.py可能加载的个人配置。

## 验证命令与结果

```powershell
uv run --frozen python -m pytest --ignore=backend/tests/test_git_checkout.py --deselect=backend/tests/test_registration_migration.py::test_real_0001_database_upgrade_backup_and_registration_constraints -q
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
uv run --frozen python tools/y_migration_check.py
uv run --frozen python tools/lab_runtime.py smoke
```

最终实际结果：后端488 passed、1 deselected；前端231 passed；构建成功；虚构库迁移及原数据核验通过；既有业务smoke通过。原业务smoke只操作新副本。

真实HTTP检查：运行demo服务时执行 `uv run --frozen python tools/y_smoke.py create`；停止服务、确认端口释放、重新启动后执行 `uv run --frozen python tools/y_smoke.py restart`。两阶段均退出0，验证两个独立有效成员、重复读取、无效资格拒绝以及同一记录ID/内容的进程重启持久化。create会新增明确虚构登记，本轮因日志故障重测，运行库保留两项；没有删除或覆盖。

完整失败、修复、重测和未执行项见SELF-CHECK.md；原始命令见commands.log，后段输出按其中路径存放command-output。工具apply_patch完成代码及证据文件编辑，最终文件和差异清单列出全部编辑结果。

## 文件与差异

- `source-files.csv`：共同基线111项及当前源码/测试/工具的逐文件状态、前后SHA-256及大小。
- `changes.csv`：全部修改及新增源码、测试、工具文件。共享基线修改14项；既有运行辅助器修改1项；新增源码/测试/工具12项。
- `baseline.diff`：以清单可验证的共同基线原件为起点，包含所有已修改基线文件及新增源码/测试/工具的统一差异。
- `auxiliary.diff`：`tools/lab_runtime.py` 的开工快照差异。该文件不在BASELINE-FILES.csv中，原始SHA-256已记录为 `4d5aa2feccbbc4e131f0ed8ee2c3071c762373939fe21e1d893a1e2ed9c16551`，不声称它有可取得的共同Git历史。
- `runtime-files.csv`：本轮虚构运行及临时生成文件的路径、大小、SHA-256；私有运行资料及收件箱仅标识排除，不包含内容；实例/配置哨兵、缓存和安装依赖不进入内容清单。
- `SHA256SUMS.csv`：当前源码、测试、工具、基线声明、所有交付证据和构建产物的逐文件SHA-256。清单自身及其旁侧摘要按标准自引用限制排除，由 `SHA256SUMS.csv.sha256` 校验清单。
- `checks/`：不含秘密的HTTP、迁移及既有业务smoke报告。
- `USER-REQUEST.txt`、`SESSION.md`：需求、澄清问题及回答原文、开工时间和会话字段；会话ID无法取得，留空。

复现差异不需要Git：从共同基线文件开始，按baseline.diff应用变更；新增文件以清单所指当前文件为准，核对其SHA-256。运行辅助器单独按auxiliary.diff相对已记录开工原件核对。交付文档、日志、检查报告和构建物是本轮附加产物，其完整路径及SHA-256见SHA256SUMS.csv；安装环境未修改。开工原件快照仅保存在本目录 `runtime/y-source-baseline`，未回主项目取得历史。

## 待后续处理

没有已知阻塞运行的功能问题。未做图形浏览器人工操作/截图检查；独立首轮评审与人工接受尚未进行。按约定首次交付后停止，留给操作者回协调聊天封存。本次服务已停止，未写回其他项目。

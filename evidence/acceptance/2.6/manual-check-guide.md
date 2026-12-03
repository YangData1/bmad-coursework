# 2.6本人检查指南（待独立评审通过后执行）

本指南是准备材料，当前A本人结果和接受决定为空。先完成新聊天独立评审并将结论带回本开发聊天，再在本聊天逐批指导；不要一次执行全部批次。每批最多三项，若不符，停在该项，反馈编号、实际文字、当前账号/服务器/版本及可选截图；不要贴口令、配置或个人数据。

## 环境与复用范围

唯一项目目录：`D:\UserData\Documents\ChatGPT\软件工程项目`。只使用`scripts/server_correction_manual.py`准备的`.analysis/review-isolated-correction-manual-*`虚构副本。不要启动根目录个人应用或使用以往故事的运行副本。本轮机器预检与正式交付版本的对应入口见`report.md`及`manual-preflight/result.json`；预检最终停止服务，尚无本人操作。

所有命令在同一个PowerShell窗口执行，先执行：

```powershell
Set-Location -LiteralPath 'D:\UserData\Documents\ChatGPT\软件工程项目'
```

已有锁定依赖使用`.\.venv\Scripts\python.exe`，避免触发依赖安装。若环境指纹过期，工具会拒绝启动，先返回本聊天核对，不自行更新依赖或重做旧故事。只有明确需要全新前置时才在停服后运行`prepare`，旧库保留，原失败/检查历史不覆盖。

虚构账号在本机生成的`private-login.json`记事本中查看，口令不贴聊天：主管理员`Review_主管`；普通成员/本人登记所有者`Review_甲`；共享观察者`Review_长资料`；另一普通成员`Review_普通管理员`（名称是历史虚构登录名，当前角色确为member，不能据名称判断角色）。`Review_乙`已通过真实撤销流程成为遗留登记目标，无共享权。

浏览器用工具的不同`--profile`打开，各自独立Cookie。两个head窗口登录同一账号，用于旧管理页版本检查。初始4服务器：原完整长名S（ID 1）、另一服务器T（ID 2）、未知核对目标U（ID 3）、读取失败目标V（ID 4）。S初始version 1，既有真实self原记录1、本人最新计划2/version 2，以及被撤销乙与观察者的未结束记录。无需创建这些前置。

精确独立连接竞争、回滚/忙碌、提交响应丢失和持续悬挂响应由技术证据及独立评审核对，普通点击不冒充已执行这些条件。P07本人业务未改，按本故事必要连通路径验证，不重复旧故事全部人工矩阵。

## 第一批：M01—M03，环境、角色与两个旧管理页

1. **M01｜PowerShell＋本机记事本**：运行下面三条，看到虚构副本已启动，记事本只展示本工具生成的账号与口令，再打开head独立Edge。若已有同版本新副本，不重复prepare。

   ```powershell
   .\.venv\Scripts\python.exe scripts/server_correction_manual.py start
   .\.venv\Scripts\python.exe scripts/server_correction_manual.py open-login
   .\.venv\Scripts\python.exe scripts/server_correction_manual.py open-browser --profile head
   ```

   预期地址为`http://127.0.0.1:8026/login`，仅用虚构`Review_主管`登录。若端口占用/指纹不符，停止在M01反馈完整错误，不关闭其他项目进程。
2. **M02｜head Edge**：从左侧“管理”→“服务器管理”，在已登记清单找到原长名S，点击“修正此服务器”。预期同页显示原ID 1、已保存全名/说明、已启用/version 1及编辑区，焦点进入修正名称；仍有新增区，未打开新编辑页。
3. **M03｜PowerShell→第二个head Edge**：运行下面命令，在新窗口同样登录`Review_主管`并选择S，停留不保存。两个窗口都应显示S/version 1。

   ```powershell
   .\.venv\Scripts\python.exe scripts/server_correction_manual.py open-browser --profile head-second
   ```

## 第二批：M04—M06，名称规范、键盘与旧版本

1. **M04｜第一个head窗口、S**：将“修正后的完整名称”只填空格，按Tab到说明，再Tab到“保存原服务器修正”并按Enter。预期名称旁有必填错误、焦点回名称，原已保存摘要/version 1保持；无普通保存确认弹窗。记录实际错误文字。
2. **M05｜第一个head窗口、S**：名称填`  虚构2.6本人修正 A  B <script>示例</script>  `（两端有空格，中间A与B之间两个空格），说明填`本人虚构识别说明`；以Tab/Enter保存。预期明确成功、原ID 1/已启用保持，版本递增，首尾空格去掉、内部字符/大小写保留，`<script>`只显示文字，长完整名可完整查看。核对1280×720/100%和较窄电脑窗口的焦点、文字导航及主要操作定位，不要求只凭截图判断后端。
3. **M06｜第二个head窗口、S旧页**：修改说明并保存。预期“本次修改未保存，请刷新查看最新内容后手动修改”，第一窗口成功值保持。点击“重新读取原服务器 / 核对已保存结果”，预期显示新值、草稿不自动提交；保留当前名称，清空说明，再手动保存，应成功且版本再增1。若额外保存过，报告实际版本，勿把合法递增误报故障。

## 第三批：M07—M09，重名、成员发现与权限

1. **M07｜head、原S**：把S名称改为T完整原名`虚构另一服务器原名`，并改说明后保存。预期名称冲突，S原保存名称/说明/版本/状态不变，T不变。点击重新读取，核对S仍是原ID，再停留，不再次保存。
2. **M08｜PowerShell→viewer Edge**：运行下方命令，用`Review_长资料`登录。在“服务器列表”按M05后的新名称找到S，进入详情并刷新原ID入口`http://127.0.0.1:8026/servers/1`。预期新名称/空说明正确，仍有三条未结束计划，含甲的已更新计划与乙的停用提示/虚构邮箱；既有self不列为未结束。宽表在局部滚动，完整文字可查看。

   ```powershell
   .\.venv\Scripts\python.exe scripts/server_correction_manual.py open-browser --profile viewer
   ```

3. **M09｜viewer Edge普通成员**：直接在地址栏打开`http://127.0.0.1:8026/management/servers`。预期不能取得管理修正内容，无名称修正表单。返回“服务器列表”仍可读S。接口权限/CSRF及非成员零共享内容以报告和独立评审矩阵核对，不以隐藏按钮替代它们。

## 第四批：M10—M12，原服务器下继续本人业务

1. **M10｜PowerShell→owner Edge**：运行下方命令，用`Review_甲`登录并打开S原ID详情。预期本人仍是原登记2/version 2，计划为修正前真实更新值。把预计改为“无法预计”，填写`本人在服务器修正后继续维护计划`并保存；随后点击“结束本人登记”，在普通小窗口先点取消。预期更新成功，取消不结束、不新增。

   ```powershell
   .\.venv\Scripts\python.exe scripts/server_correction_manual.py open-browser --profile owner
   ```

2. **M11｜owner、S**：再次结束并确认。预期提示正常收尾责任（虚构测试无需操作真实AutoDL），明确原记录保留，原条从未结束共享表移除；再选择“无法预计”新建本人登记。预期新记录ID不同，仍属原S，不复活原self记录。
3. **M12｜viewer、S**：重新读取原ID详情。预期甲的最新本人新登记可见，乙遗留停用提示/当前邮箱及观察者本人计划仍在，服务器新名称/ID保持。报告实际本人新记录ID和可见内容，不要求手工伪造晚响应/并发。

## 第五批：M13—M15，重启保持与明确停止

1. **M13｜PowerShell**：记录当前S名称/版本和甲的新登记，再顺序运行下方两条。预期只停止本故事已核对PID，使用同一虚构数据库重启，不prepare、不删库。

   ```powershell
   .\.venv\Scripts\python.exe scripts/server_correction_manual.py stop
   .\.venv\Scripts\python.exe scripts/server_correction_manual.py start
   ```

2. **M14｜head及owner/viewer原Edge**：刷新P11并选S，再刷新P07原ID。预期名称/说明/version/启用状态、本人新记录、其他共享计划保持，原终态不重新出现。记录实际结果；重启可能需重新登录时仅用原虚构账号，不另注册。
3. **M15｜PowerShell**：运行下方两条。预期停止成功，status返回`process: null`；数据库保留，A本人检查结果带回本开发聊天，随后展示最终汇总并等待明确接受。

   ```powershell
   .\.venv\Scripts\python.exe scripts/server_correction_manual.py stop
   .\.venv\Scripts\python.exe scripts/server_correction_manual.py status
   ```

不要据本指南自动填“符合”。Git六项/D22-01、未来停用启用/管理关闭及角色联动继续保留；实验A仍观察至2026-12-07 19:56:03北京时间，不因本故事检查提前结算。

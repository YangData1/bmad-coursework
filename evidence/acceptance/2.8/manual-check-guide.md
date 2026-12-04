# 故事2.8本人检查指南

仅供独立评审通过后由A在本开发聊天逐批办理；当前没有任何A人工结果。每批最多3项，请按顺序操作并反馈“编号、实际结果、差异/报错”；不符就停在该项，不自行prepare或重试写请求。真实并发、注入故障及精确晚响应引用技术证据，普通点击不冒充这些检查。

所有终端命令均在Windows PowerShell项目根：
`D:\UserData\Documents\ChatGPT\软件工程项目`。
本故事地址固定`http://127.0.0.1:8028/login`，与旧2.7的8027不同。环境已由AI另行预检，最终记录见manual-preflight/result.json；交接时副本停止。只用本故事工具启停，不操作个人库或原AutoDL。

## 第一批：M01—M03，确认版本、窗口与原对象

**M01（PowerShell）** 运行以下命令。预期无指纹错误并启动2.8虚构副本；保留本窗口。若端口已占用或提示版本不符，停下反馈完整错误，不能删除库。

```powershell
Set-Location 'D:\UserData\Documents\ChatGPT\软件工程项目'
.\.venv\Scripts\python.exe scripts/server_enabling_manual.py start
.\.venv\Scripts\python.exe scripts/server_enabling_manual.py open-login
```

记事本只显示本副本随机虚构口令，不是个人凭据。请勿把口令复制到聊天/截图；账号名称见下项。

**M02（PowerShell→Edge主管窗口）** 运行下列命令，确认地址栏为8028。用`Review_主管`和记事本password登录，点“管理→服务器管理”。预期有四台“虚构2.8…”服务器；原S为第一台长完整名、ID1、初始已启用/版本1，另U/V已停用/版本2。实际ID以当前完整名称和页面为准，若不同先反馈。

```powershell
.\.venv\Scripts\python.exe scripts/server_enabling_manual.py open-browser --profile head
```

**M03（同一主管Edge）** 在S清单行点“核对停用此服务器→停用已核对的服务器”，确认窗口核对完整目标/限定影响后，点“确认停用并管理关闭”。再在同一行点“核对重新启用此服务器”。预期原S已停用、版本2；仍是相同ID/名称。此为虚构清单操作，没有真实AutoDL停机。

## 第二批：M04—M06，普通确认、取消、启用

**M04（主管Edge）** 点“重新启用已核对的原服务器”。核对原ID/完整名称/管理版本，提示包含管理员先去AutoDL核实、旧记录不恢复、需要时新登记、实验本人另行处理。预期没有核实勾选、证明上传、名称输入或额外页面。按Tab应只在取消/确认间循环；按Escape关闭，焦点回启用按钮；原S仍停用。再打开点“取消”，仍停用。

**M05（主管Edge）** 再打开确认窗口，点“确认重新启用原服务器”。预期明确反馈原清单项已启用、旧结束/管理关闭不恢复；S管理版本3，ID/名称保持，未新增同名替代项。成功后焦点在当前反馈区。若提示结果不明，只点“按原服务器核对启用的当前结果”，不要重复点写按钮；把当前文字/状态/version反馈即可，不推测之前是否提交。

**M06（主管Edge）** 点击只读核对和“刷新清单”，预期仍同一已启用原S/版本3、更新时间不因查看变化。尝试1440参考和较窄电脑窗口（可约900/640宽）；确认完整名称与提示可查看、按钮/Tab可用，无整页横向失控。人工窗口若未测CSS精确尺寸/100%请据实写未测，技术CDP已有精确证据；不要把全页预览缩放等同浏览器比例。

## 第三批：M07—M09，成员新登记与多人共享

**M07（PowerShell→甲独立Edge）** 运行下列命令，用`Review_甲`和虚构password登录。点“服务器列表→S长完整名”。预期原S已启用，本人无未结束、各成员“暂无未结束登记”；旧self/管理关闭没有恢复，不显示资源空闲或实验恢复。

```powershell
.\.venv\Scripts\python.exe scripts/server_enabling_manual.py open-browser --profile owner
```

**M08（甲Edge）** 在S本人区选“无法预计”，点“保存本人使用登记”，预期出现新本人计划、更新时间及更新/结束按钮，只出现一条本人未结束。点只读“核对已保存结果”后仍是该条。新ID与旧条不同由技术快照验证，页面不增加历史查询入口；不要求您自行猜ID或发送直请求。

**M09（PowerShell→另一有效成员Edge）** 运行下列命令，用`Review_长资料`和password登录，同样进入S，选择“无法预计”并保存本人登记。预期另一人同台成功，两人均能在共享表看到两条，各自只可维护本人。若完整长账号/课题组/邮箱影响布局，请反馈所在区域。

```powershell
.\.venv\Scripts\python.exe scripts/server_enabling_manual.py open-browser --profile viewer
```

## 第四批：M10—M12，再次停用与原对象修正

**M10（主管Edge）** 刷新S清单，按“核对停用此服务器”重新取得当前版本，再确认停用。预期S版本4/已停用；甲和另一成员刷新S详情后无未结束、无创建入口，旧记录不再列当前计划。此时也不能推断真实任务已停。

**M11（主管Edge）** 对S重新核对并确认启用，预期同一ID/版本5；两成员刷新后仍无未结束，旧记录未恢复。甲按M08再新建一条，预期成功。旧R请求拒绝、新旧ID隔离及跨周期旧相反请求409属于已留技术证据，不要求您通过普通点击模拟。

**M12（主管Edge→甲Edge）** 对S点“修正此服务器”，等待当前已保存值加载；完整名称保持不改，仅将识别说明改为“虚构2.8本人核对说明”，点“保存原服务器修正”。预期同一S仍启用、管理版本6，甲刷新可见新说明及本人新计划；其他服务器保持。读到冲突就先刷新核对，不覆盖旧草稿。

## 第五批：M13—M15，资格边界、重启和交回

**M13（PowerShell→已撤销成员Edge）** 运行下列命令，用`Review_乙`和password登录（账号仍保留）。预期只可办理本人事务，不能取得服务器/共享计划；S重新启用不恢复成员资格。不要在本轮开发角色任免或手改数据库。

```powershell
.\.venv\Scripts\python.exe scripts/server_enabling_manual.py open-browser --profile member
```

**M14（PowerShell→原Edge窗口）** 先关闭/留置页面，不需再prepare。执行stop再start，重新打开或刷新主管/甲原窗口。预期原S同ID、已启用/版本6、已修正说明；甲新登记保持，旧终态仍不恢复。若窗口仍指旧地址，先核对8028；不要把未刷新视为已丢数据。

```powershell
.\.venv\Scripts\python.exe scripts/server_enabling_manual.py stop
.\.venv\Scripts\python.exe scripts/server_enabling_manual.py start
```

**M15（PowerShell→返回本开发聊天）** 执行stop，预期只停止本故事核对过的PID进程树，虚构库保留。反馈M13—M15实际结果及本轮指导是否清晰；人工记录仅按您的回复填写。完整业务恢复的全表/外键/索引/head及故障竞争由技术证据支持，不把此次重启当作您亲自执行过恢复。

```powershell
.\.venv\Scripts\python.exe scripts/server_enabling_manual.py stop
```

完成15项不自动标done：返回本聊天核对独立评审、技术证据及人工结果，之后才由您决定是否明确接受。O26-01若出现，保留当前页面/错误/request_id并反馈，不能凭重试成功称根因解决。

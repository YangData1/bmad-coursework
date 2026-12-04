# 本人补核：仅最新head另路径恢复，三项

当前机器证据已完成：当前候选完整库恢复、最新head/角色周期保持、真实Edge读回/重启，以及真实完整检出＋D22补丁重放后的锁定安装/两模式/重启。3.3同版本故事本人验收与2.8历史恢复操作继续引用，不重做20条故事。

本批新增本人证据仅限：最新ID2/version4归属及角色周期后的另路径恢复，在正常浏览器中确认结果。此前2.8本人恢复发生在角色功能交付前，不能直接标成这一数据/角色版本的本人核对。下面只读页面操作，不要求重新备份、操作SQL、发送邮件或操作AutoDL；机器并发/NFR仍引用技术证据。A现已对M1—M3回复“都符合预期”，步骤保留供追溯，不要求重做；结果及反馈后核对见manual-results.json与manual-confirmation-01。

## 准备（与M1一起进行）

窗口：主项目PowerShell，目录D:\UserData\Documents\ChatGPT\软件工程项目。以下工具只启动本轮专用恢复库；不是个人数据库命令。内部口令在本机终端显示，属于新生成虚构账号，**不要回贴口令**。

```powershell
Set-Location -LiteralPath 'D:\UserData\Documents\ChatGPT\软件工程项目'
$systemPython = '.\.venv\Scripts\python.exe'
$systemManual = 'evidence\system-verification\2026-12-05-02\system_manual.py'
& $systemPython $systemManual start
& $systemPython $systemManual open
```

预期：显示本轮URL、两虚构登录名和内部口令；打开两份专用Edge配置窗口。若任何命令失败，停在该项，反馈命令/返回码/非秘密错误，不改用个人库或删除数据。两窗口各自登录，不使用个人Edge配置。

代码源：D:\UserData\Documents\ChatGPT\_codex-isolated-validation\system-20261205-02\restore-source（319源码与D22候选一致）；解释器来自本轮真实检出、锁定安装的新.venv。数据库：D:\UserData\Documents\ChatGPT\_codex-isolated-validation\system-20261205-02\restore-source-restored.sqlite3。原库与备份均保留，当前操作不覆盖它们。

| 项目 | 角色、动作 | 预期 | 不符时反馈 |
| --- | --- | --- | --- |
| M1 最新head恢复后可用 | 第一专用Edge登录System_B；查看我的账号/管理入口，再进服务器列表的SystemRestoreS | 当前为主管理员；能进入管理员与职责交接；S只有两条未结束计划、均无法预计，已结束旧条不出现在当前计划 | 当前URL、登录名、角色文字、S实际条数；不要贴口令 |
| M2 原H未被恢复为管理员 | 第二专用Edge登录System_Head；查看我的账号、导航及SystemRestoreS | 当前为有效普通成员；能看S两条当前计划；没有管理入口。新head窗口仍是System_B | 哪个窗口、角色/入口及实际显示；不自行任命、撤销或修改计划 |
| M3 同一恢复库重启 | 保留两窗口，回同一PowerShell运行下方restart；刷新两窗口再核对M1/M2的角色与S两条计划，最后stop并关闭两专用窗口 | URL/恢复库保持，服务PID换新；B仍head、H仍member、计划保持；stop仅停止本轮服务 | 重启/停止返回码、角色或计划差异；不推断原因 |

```powershell
& $systemPython $systemManual restart
# 服务就绪后刷新两窗口，只核对上述M3；完成后再执行：
& $systemPython $systemManual stop
```

请按M1、M2、M3分别回复“符合预期”或实际差异。普通操作反馈不代替机器故障/并发/SQL证明，也不是自动关闭史诗、冲刺或项目。O26若自然出现，保留页面错误和本轮窗口/时序，反馈后再取证，不把重试成功当根因解决。

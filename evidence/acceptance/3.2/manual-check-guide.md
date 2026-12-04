# 故事3.2本人检查指南（待独立评审后使用）

当前是开发准备，不是本人结果。须先完成新聊天独立评审；源码修复后重新核对/准备新副本。每次只发一批最多三项，收到A实际反馈再推进；下列是全部批次索引，不要求一次做完。

统一项目目录：`D:\UserData\Documents\ChatGPT\软件工程项目`。使用同一PowerShell窗口执行本故事工具；浏览器由工具打开独立Edge配置：head=主管、member=甲、viewer=长资料。相同浏览器配置的多个标签共享Cookie，不能当不同人。仅本次新虚构副本，不操作旧3.1人工库、个人库或AutoDL。

原始前置：主管唯一head；甲/长资料/另一候选为有效普通成员，乙待审核；甲已有原未结束、本人self结束和server_disabled关闭记录。任命和降级均留给实际页面操作。工具生成的密码只在本机虚构副本private-login.json查看，不发入聊天或截图。说明不符时，停止当前编号，反馈窗口角色、页面文字、停在哪一步；不要自行重新准备、重放提交或换库。

## 第一批：M01—M03，环境和真实任命

1. **M01，PowerShell环境准备。** 从项目根运行以下完整命令。核对status给出的workspace属于`.analysis/review-isolated-administration-demotion-manual-*`，版本匹配，地址为本次8032；open-login只打开虚构口令文件。不要复用8031或个人服务。预期主管ID1、甲ID2、原三类登记前置和本次源码一致。

```powershell
Set-Location 'D:\UserData\Documents\ChatGPT\软件工程项目'
.\.venv\Scripts\python.exe scripts/administration_demotion_manual.py status
.\.venv\Scripts\python.exe scripts/administration_demotion_manual.py start
.\.venv\Scripts\python.exe scripts/administration_demotion_manual.py open-login
.\.venv\Scripts\python.exe scripts/administration_demotion_manual.py open-browser --profile head
.\.venv\Scripts\python.exe scripts/administration_demotion_manual.py open-browser --profile member
```

2. **M02，甲窗口先登录。** 用虚构甲登录，查看服务器列表和原服务器本人未结束登记，核对无“管理”入口；保持此窗口登录。主管窗口用虚构主管登录，管理→角色与交接，选择甲，核对其有效普通成员及完整平台关联。预期此时尚未任命，两个窗口身份不同。
3. **M03，主管真实任命；甲用原会话管理。** 主管确认任命甲。甲切回原窗口，进入管理→服务器管理，可新增一条明确虚构名称（例如“本人3.2管理正向”）。预期甲沿原登录取得admin，不重新输入密码；主管仍唯一head。记录甲原登记ID，不把全局ID顺序当归属。

## 第二批：M04—M06，降级确认与取消

1. **M04，主管核对甲。** P12点击核对当前成员和原账号状态，再选择甲，点击“降级为普通成员”。预期完整原账号/关联、普通管理员→普通成员、立即收权但资格/原登录/资料/密码/登记保留明确可见，不输入账号或勾选证明。
2. **M05，键盘取消。** 在窗口Tab到确认、再Tab回取消；Escape关闭，随后再打开并点击取消。预期焦点回安全的降级按钮；甲仍admin，原登记不变。可用主管核对状态确认，不重复确认保存。
3. **M06，主管确认降级甲。** 再次核对目标后确认一次。预期准确显示降为普通成员、管理权收回及保留影响，焦点可定位反馈；刷新仍为member，重复旧请求由技术证据验证，不要求手工伪造。

## 第三批：M07—M09，旧页收权及免密码继续

1. **M07，甲切回旧管理页。** 回甲原窗口，切回触发身份核实。预期管理内容/导航先清除，转登录页身份变化小窗口，明确仅收管理权；成员资格/原登录/资料/登记保留，不显示资格撤销或密码重置。
2. **M08，甲免密码继续。** 点击“以普通成员身份继续”。预期直接进入服务器列表，无须重新输入密码；能打开原服务器、查看他人许可计划和联系资料。旧管理URL显示拒绝或重新核实，不提供管理内容。
3. **M09，甲核对本人登记。** 原服务器本人区核对M03原ID和内容仍在；更新成合法未来预计并保存，再检查共享显示当前值。预期只能改本人，他人无编辑控件，管理降级没有自动结束登记。

## 第四批：M10—M12，成员能力和角色周期

1. **M10，甲本人收尾/再登记。** 阅读结束窗口的现实释放说明；本环境不实际操作AutoDL，按虚构场景确认结束本人当前登记，然后按原条件新建一条。预期原条保持self、新条使用新ID，同人同台不出现两条未结束；页面不声称真实任务已停止或服务器空闲。
2. **M11，主管再任命与再降级。** 主管重新读取甲当前状态后任命；甲切回核实应恢复admin管理入口，不因历史降级误报当前member。主管再次核对并降级；甲应再次看到新降级提醒。两次都是明确新决定，不能点旧弹窗代替核对。
3. **M12，甲关闭提醒。** 关闭本次提醒，预期留在安全登录入口，不返回旧管理页；点导航“服务器列表”仍可免密码继续。再次切回不重复已确认事件；精确旧ack与晚响应竞争由实际DOM技术证据覆盖。

## 第五批：M13—M15，边界/窗口/重启

1. **M13，主管本人保护和长目标。** P12选择主管本人，不应出现可执行降级。选择长资料目标，先真实任命再打开降级窗口；在1280×720/100%、1440及窄电脑窗核对长账号/影响可完整查看，Tab/取消可用，不溢出主要操作；取消即可。
2. **M14，甲旧管理与成员对照。** 甲地址栏分别进入`/management/members`、`/management/servers`和`/management/administrators`，核对无法管理且不泄露内容；再返回`/servers`、`/account`、`/membership`，预期成员共享和本人事务仍可用。直接请求与七类业务零写入由后端证据覆盖。
3. **M15，同库重启。** 关闭操作中的确认窗口，按下面命令仅停止本故事已核对PID，随后start。甲以原密码重新登录，主管核对当前角色；预期甲member、主管仍唯一head、M10新登记和原终态保持。结束后stop，保留数据库，不删除或重建副本。

```powershell
.\.venv\Scripts\python.exe scripts/administration_demotion_manual.py stop
.\.venv\Scripts\python.exe scripts/administration_demotion_manual.py start
# 完成本批检查后：
.\.venv\Scripts\python.exe scripts/administration_demotion_manual.py stop
```

## 范围与交接

本指南检查可见操作，不代替真实独立连接竞争/故障回滚、角色与资格周期、Mock邮箱/密码维护、NFR-1/2、精确在途与焦点矩阵。技术证据和本人反馈分别记录；不把机器准备或截图记为本人通过，不自动接受故事或开始3.3。发现问题先回本开发聊天；需要独立复验时按review请求回原评审聊天。

Git六项/D22-01、O26-01根因未知、R1—R3及未来交接/全系统义务继续；实验A观察至北京时间2026-12-07 19:56:03，不提前结算。人工结果与最终接受目前留空。

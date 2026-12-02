# 故事2.3本人检查指南（待执行）

本指南不代表已执行或接受。先完成新聊天独立评审，再返回原开发聊天，每次只发一批最多3项；请勿一次做完全部批次。后续若评审修复，只补受影响项，并说明变化原因及可复用的同版本证据。

全部PowerShell命令在`D:\UserData\Documents\ChatGPT\软件工程项目`运行；浏览器只访问本故事虚构隔离地址`http://127.0.0.1:8023`。账号/口令来自新隔离副本，不使用个人账号，不发送真实邮件。所有窗口用独立Edge配置，不用共享Cookie的不同标签页代替不同成员。

## 开始前准备（AI负责核对，A尚未执行）

核对当前源码/构建与delivery/manifest一致、8023空闲、工具status显示进程已停止、隔离库无登记。若修复后指纹不同，不复用旧副本，保留旧库后运行prepare。精确自检记录见manual-preflight.json；不能把该机器预检计为A检查。

首次启动及查看本机工具口令：

```powershell
Set-Location 'D:\UserData\Documents\ChatGPT\软件工程项目'
uv run --frozen python scripts/shared_server_plans_manual.py start
uv run --frozen python scripts/shared_server_plans_manual.py open-login
```

`open-login`只在本机记事本显示本次虚构工具口令；不要把口令、验证码或流程能力贴到聊天/截图。若还没有有效副本，先运行`uv run --frozen python scripts/shared_server_plans_manual.py prepare`，再start；不要对已操作副本无故prepare。

打开四个独立角色窗口：

```powershell
uv run --frozen python scripts/shared_server_plans_manual.py open-browser --profile head
uv run --frozen python scripts/shared_server_plans_manual.py open-browser --profile owner
uv run --frozen python scripts/shared_server_plans_manual.py open-browser --profile other
uv run --frozen python scripts/shared_server_plans_manual.py open-browser --profile viewer
```

对应登录名分别是`Review_主管`、`Review_甲`、`Review_乙`、`Review_长资料`，初始共用本机虚构工具口令。各窗口先看左侧当前登录名，避免串窗口。准备工具已通过真实注册/申请/审核/CLI建立角色并新增4台虚构服务器；本人的两个登记将亲自创建，尚未计结果。

## 第一批：真实多人创建与第三人读取（M01—M03）

| 项 | 窗口、动作 | 预期与反馈 |
| --- | --- | --- |
| M01 | 按上方完整命令启动并打开4窗口，分别登录；按Ctrl+0恢复100%缩放。 | 每个窗口左侧身份与角色对应，甲/乙/长资料可进服务器列表，主管另有管理入口。启动/角色不符先停，反馈命令退出信息或窗口当前登录名，不发口令。 |
| M02 | 甲从“服务器列表”进入以“虚构共享完整服务器”开头的长名称目标，选“无法预计”，点“保存本人使用登记”。乙在自己的窗口进入同一完整目标，选择具体预计，填完整日期和未来北京时间（建议至少10分钟以后），保存。 | 两人均有本人已保存登记、编号和更新时间；不同成员同台允许。分别记下甲/乙编号和更新时间，勿填写过去时间。任一失败停在该窗口，反馈提示和是否存在本人已保存区。 |
| M03 | 长资料窗口从列表按完整名称进入同台，保持本人不登记，查看“各成员未结束计划”；点“返回服务器列表”再进入。 | 表内甲/乙两条，分别`ReviewPlatform_A/B`、虚构课题组甲/乙和`review-fictional-1/2@example.org`；甲无法预计、乙为刚填时刻。第三人本人区为空，仍可看表。反馈两条是否对应、第三人是否被要求先登记。 |

每批反馈格式：`M01符合/不符；M02符合/不符（甲ID…、乙ID…）；M03符合/不符`。如不符，注明哪一步、当前窗口身份和提示，先不做下一批。

## 第二批：归属、目标和可操作性（M04—M06）

| 项 | 窗口、动作 | 预期与反馈 |
| --- | --- | --- |
| M04 | 甲/乙各在原目标点“核对已保存结果”，查看表中的“我”；长资料点左侧“账号查找”，输入`ReviewPlatform_A`、点“查询联系信息”，再查`ReviewPlatform_B`。 | 我标记仅落本人账号；他人行没有编辑/结束控件。P08课题组/邮箱与M03同人一致。反馈我标记和P07/P08是否一致。 |
| M05 | 甲在“虚构共享另一目标”创建无法预计登记；长资料依次查看另一目标、原长名称目标、“虚构共享真实空目标”。 | 另一目标只见甲的新条，原目标仍是原两条；空目标只显示“暂无未结束登记”，不声称空闲。第三人本人区始终无登记。反馈三处记录数量/是否串目标。 |
| M06 | 长资料在原目标，以Tab定位返回链接、核对按钮、表格滚动区；Enter返回列表再进入。将Edge窗缩窄，再恢复；长名称/账号/邮箱应完整换行或局部滚动查看。 | 本人区在表格前，焦点可见，完整身份不会被省略而误认联系人；主要操作仍可定位。精确1280/1440/窄窗及非北京浏览器已由同版本自动证据承担，人工本项不冒称精确像素实测。 |

## 第三批：到时和撤销遗留（M07—M09）

| 项 | 窗口、动作 | 预期与反馈 |
| --- | --- | --- |
| M07 | 甲在“虚构共享预计到时目标”填完整日期和约2分钟后的北京时间，保存并记下编号/更新时间；长资料进入同台，分别看未到和到时后的表，再点核对。 | 未到无到时提示；到时显示“已过预计时间，待本人更新”，原登记仍未结束、更新时间不刷新。原目标甲的无法预计不因时间经过标过期。若输入/保存时已经过期，反馈并按当前未来时刻重填，不记成有效到时验收。 |
| M08 | 主管：管理→成员管理，滚至“成员资格维护”，在`Review_乙`行点“选择成员”，核对目标后点“撤销普通成员资格”→“确认撤销资格”。长资料回原长名目标点核对；乙切回旧目标页。 | 长资料仍见乙原条/邮箱并有“成员已停用，实际使用情况未确认”；乙旧页清共享并显示撤销提醒，不能再读共享。甲/其他服务器不受影响，不表示真实任务结束。 |
| M09 | 乙按提醒“查看成员资格”，用原账号重申，平台账号仍填`ReviewPlatform_B`，课题组填`虚构重新核对组23`；主管先审核未通过并填`虚构补正核对`，乙补正重提，主管再审核通过；长资料每阶段核对原目标。 | pending/未通过阶段乙仍无共享权，长资料仍可看旧已核对联系；获批后乙恢复普通成员，原ID/预计/时间不变、遗留提示消失。主管在“待审核申请”对应乙点“核对申请”，选结果后点“保存审核结果”；不把重申草稿提前当已核对资料。 |

## 第四批：当前联系资料和原账号（M10—M12）

以下工具动作只对已核对虚构副本调用既有真实API/MockSMTP，不向生产增加测试接口，不计真实收信或A手动使用验证码页面。

| 项 | 窗口、动作 | 预期与反馈 |
| --- | --- | --- |
| M10 | 长资料先看甲原行；PowerShell运行`uv run --frozen python scripts/shared_server_plans_manual.py mutate --change profile`，再在长资料原目标点核对。 | 甲变为以`SharedCurrent23 <script>`开头的长完整平台账号和虚构当前课题组；文字原样显示不执行脚本。原登记编号/预计/更新时间不变；甲核对后仍标我。 |
| M11 | 运行`uv run --frozen python scripts/shared_server_plans_manual.py mutate --change email-start`，长资料核对；再运行同命令将`email-start`换成`email-complete`，再次核对。 | 验证前仍旧邮箱，完成后为`shared-current-contact23@example.org`。从表内复制甲完整平台账号到P08查找，当前课题组/邮箱一致；登记及我标记不变。两条命令各执行一次，不把重复消费报错计产品失败。 |
| M12 | 运行`uv run --frozen python scripts/shared_server_plans_manual.py mutate --change reset-owner`；甲切回旧详情，点“使用当前密码登录”后等弹窗关闭和表单可用，再用新邮箱和本故事虚构新密码`虚构共享重置_23`登录。 | 旧共享内容清除、提示用新密码登录；新登录回原目标仍为M02原ID/计划/更新时间，当前邮箱与资料保持。此固定新密码只适用于这个明确虚构测试副本，不是产品默认密码。 |

## 第五批：恢复、拒绝和持久化（M13—M15）

| 项 | 窗口、动作 | 预期与反馈 |
| --- | --- | --- |
| M13 | 长资料保持原目标；PowerShell运行`uv run --frozen python scripts/shared_server_plans_manual.py stop`，再在该页点核对；运行`uv run --frozen python scripts/shared_server_plans_manual.py start`，在该页点“核对当前登录状态”或页面给出的重试按钮。 | 停服时清除未经核实的共享表并报核实/读取失败，有重试，不冒称撤销、无人登记或已结束；恢复后可读原两条和当前联系。 |
| M14 | 用`uv run --frozen python scripts/shared_server_plans_manual.py open-browser --profile restricted`打开独立窗口，以`Shared_未申`及初始工具口令登录，直接打开`http://127.0.0.1:8023/servers`、原目标地址和`http://127.0.0.1:8023/platform-accounts`。 | 只允许本人事务，三个共享入口均无他人计划/课题组/邮箱。本项只记页面操作；8身份×完整页面/API的96项NFR-1矩阵有自动证据，人工不需伪造或重复报成直请求全覆盖。 |
| M15 | 长资料再次核对M02原ID对应共享内容及M11新邮箱；运行完整stop→start后重新读取，最后stop。 | 原计划、当前联系和资格提示持久，更新时间不因读取/重启刷新；最后只停止本副本进程。反馈本批结果即可，正式接受在独立最终汇总后另行明确，本指南不代填接受。 |

## 停止、异常及效果记录

可靠停止：`uv run --frozen python scripts/shared_server_plans_manual.py stop`；进程/业务状态：`uv run --frozen python scripts/shared_server_plans_manual.py status`。不广泛终止Python，不依赖Ctrl+C一定能停子进程，不修改PowerShell执行策略。

任一不符停在当前项，反馈项号、窗口角色、点击/命令、预期与实际文字。指导或环境失配导致的真实澄清/重做沿原批次记录，不预填0次。R1—R3效果仍待A反馈，2.4闭环/第二轮回顾再检查；本指南未授权开始2.4。

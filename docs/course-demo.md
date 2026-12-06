# 评审机器上的虚构课程演示

## 2026-12-06当前接续：实验A已结算，视频后移

A本次明确要求先结算、视频以后再交。D-224以 **2026-12-06 17:05:02北京时间**为X/Y共同实际截止，[最终报告](../evidence/experiment-a/run-01/settlement-2026-12-06/report.md)及机器结果已形成。原7天方案保留，本次是开始观察后提前截断，未完成7天；返工计数因完整覆盖不足保持缺测/null，会话及投入缺测，不计算规划净收益。原首评X1/1、Y0/1和失败/修复历史不改。

[文稿内容](../evidence/recording-preparation/2026-12-06-content-final/storyboard-content-final.md)已据真实结算定稿，正式视频/音频、字幕成片校时和Git上传未完成；视频不再是实验结算前置。下方旧“继续观察/待确认截止”等是本次决定前的记录，以本段和最终报告接续，不回改旧审计。O26仍open/root-cause-unknown。


本入口面向Windows PowerShell，路径由当前源码目录与参数解析，不依赖原作者盘符、旧.analysis、个人数据库或SMTP授权码。原评审第二轮已确认RCD-01/RCD-02均closed/verified、新增待修0；首轮需修改和失败保留。当前进行必要本人操作/短试录准备，规格仍in-review，不自动视为本人接受或教师机器通过。本工具不改变业务、数据库迁移和依赖版本。

## 1. 取得全新源码并安装依赖

将包含本工具的课程源码检出/解压到一个**全新普通本机目录**，在该目录打开PowerShell。若通过Git获取，Windows长路径使用单次选项`-c core.longpaths=true`，字节策略使用`-c core.autocrlf=false`，不修改全局配置。未提交候选尚未上传，单独检出旧基线5f9d499并不会自动取得本工具；本轮验证采用真实完整检出加明确列出的候选文件覆盖，详见开发报告。

环境种子：Python3.14.5、uv0.13.9、Node24.16.0/npm11.13.0、稳定Edge。Python要求由pyproject锁定，不需要BMAD。首次安装需能访问依赖源；当前不承诺离线安装。所有命令从新源码根目录运行：

```powershell
uv --no-config sync --frozen --group dev
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
```

分别检查退出码：失败就停在该步，保留非秘密错误，不删除旧环境、改锁或改业务来绕过。不要从个人旧工作目录执行初始化。前端构建不入Git，必须在这份源码内重新生成。

`npm.cmd --prefix frontend run build`现在经`scripts/build_frontend.mjs`调用已锁定Vite，比较构建前后输入，成功且输入保持才写入`frontend/dist/course-build.json`。输入包括frontend/src、存在时的public、index.html、vite.config.js、package.json/package-lock.json及构建脚本；记录同时绑定实际输出。源码/配置/入口或产物变化、缺少有效记录时，prepare与serve都会在准备写入或监听前拒绝，不能沿用旧页面。请重新执行上述build，再另选**全新演示目录**prepare；旧目录保留。直接调用Vite不能替代本入口来源校验。

## 2. 初始化和准备虚构数据

演示目录须在源码仓库之外，父目录已存在，目标目录尚不存在。以下创建与源码并列的`course-demo-01`；已有同名目录时换新名字，保留旧目录。

```powershell
.\.venv\Scripts\python.exe -B scripts\course_demo.py prepare --directory ..\course-demo-01
```

该命令只复制backend应用/迁移/manage及构建文件，生成新配置和两个独立随机密钥，调用原configure-local/init-db完成0001—0008迁移；经原注册API、MockSMTP模拟验证、本人申请、原bootstrap-head CLI建立唯一主管理员，再走原审批/任命/清单/登记API。CSRF正常启用，没有直接业务SQL fixture，也没有默认万能生产管理员。

| 虚构登录名 | 初始身份 | 用途 |
| --- | --- | --- |
| Demo_Head | 唯一主管理员、有效成员 | 成员审批、角色及清单演示 |
| Demo_Admin | 普通管理员、有效成员 | 普通管理与本人能力 |
| Demo_Member | 有效普通成员 | 共享计划及本人登记 |
| Demo_Pending | 已验证账号，成员申请待审 | 审核示例；未取得共享权限 |

全部邮箱均为保留的`example.org`虚构地址；平台账号/课题组及服务器文字均明确虚构。两台服务器为“虚构演示服务器甲/乙”，甲上有Head与Member各一条无法预计的未结束计划，乙初始无登记。它们不对应现实资源，不连接AutoDL。

本次4次验证通过**只发生在准备进程的MockSMTP内存中，真实邮件0**。正常demo启动仍显示邮件未配置，网页注册/找回等需要发信的操作不能因此宣称已能真实收信。历史故事真实QQ邮件接受证据另见原验收记录，不由本工具替代。

查看随机生成的**虚构**口令：

```powershell
.\.venv\Scripts\python.exe -B scripts\course_demo.py credentials --directory ..\course-demo-01
```

四个虚构账号本次共用随机演示口令，每次全新prepare重新生成。仅在本机查看，不把该命令输出收入公开日志/录屏。整个演示目录含虚构库和配置秘密，**不作为提交附件**；可交付的是脚本、指南和脱敏开发报告。课程聊天证据只交关键摘录，不交完整本机JSONL。

## 3. 启动、访问、停止

```powershell
.\.venv\Scripts\python.exe -B scripts\course_demo.py serve --directory ..\course-demo-01 --port 8000
```

等终端显示就绪地址后打开 **http://127.0.0.1:8000/login**，用上述虚构账号及本机查看的随机口令登录。Vue构建由Waitress同源提供，不需要另开Vite，也没有实时资源监控。该终端保持运行；在**启动它的终端按Ctrl+C**停止当前服务，等提示/进程退出后再关闭终端。重新运行同一serve命令可读回原虚构数据，**不要重新prepare原目录**。

端口占用时命令明确拒绝，不会结束现有进程。换一个空闲端口即可，例如：

```powershell
.\.venv\Scripts\python.exe -B scripts\course_demo.py serve --directory ..\course-demo-01 --port 8001
```

此时网址为 **http://127.0.0.1:8001/login**。若仍占用，按同样方式选择其他1024—65535端口；不要随意杀进程。启动失败、准备中断、链接/联接/网络路径、配置/源码/构建指纹变化均应保留现场；需要重建时另选全新目录。移动源码或演示目录后按同一目录关系传参，路径不是写死的原机器位置；源码内容变化须另建新副本。

无效密钥或配置格式、损坏数据库/结构校验失败、错误JSON元数据会给出“课程演示拒绝”的非秘密提示。停止操作，保留该目录全部文件；不要删库、修改旧库版本或覆盖旧配置。根据提示回到源码目录，必要时重新build，再用另一个全新目录prepare；本工具不自动修复或重置旧数据。需要保留的演示操作结果仍留在原目录，重新prepare不会迁移这些结果。

## 4. 演示范围与证据

本工具仅提供课程演示和复现前置，不重做20条故事验收。原[开发自检](../evidence/course-reproduction/run-01/report.md)、[首轮需修改](../evidence/reviews/course-demo/round-01/report.md)、[两项修复](../evidence/course-reproduction/fix-01/report.md)及[第二轮独立关闭](../evidence/reviews/course-demo/round-02/report.md)分开保留。原业务/NFR证据复用，当前只接续必要本人操作与短试录准备；实验截止经A确认并真实结算、更新稿件后才正式录制。

O26仍open/root-cause-unknown；D-222仅接受当前版本的课程剩余风险。身份核实异常可能中断操作并清理未保存草稿，恢复先核对身份与原ID已保存结果，再手动重填，不自动重放。详见[已知限制](../KNOWN-LIMITATIONS.md)。不声称生产适用或全系统无保留通过。实验A继续观察，按[最新截止澄清](../evidence/experiment-a/run-01/observation-cutoff-clarification-2026-12-05.md)在剩余工作/录屏准备就绪后由A明确确认共同实际截止及结算；不因原日期等待，也不提前自动结算。本流程不重做X/Y。

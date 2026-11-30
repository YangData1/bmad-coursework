# round-02命令记录

所有外层命令均显式workdir到指定recheck-02/project。下表为实际子进程argv/cwd/时刻/退出码；环境清理和隔离配置见run.py。依赖安装只在新运行根。

## install-python

- 开始：2026-11-30T12:57:34.264775+08:00
- 结束：2026-11-30T12:57:35.909231+08:00
- cwd：`D:\CourseLabs\ExperimentA\run-01\integration-review\project\recheck-02\project\runtime\round-02-execution`
- argv：`["uv", "--no-config", "sync", "--frozen", "--python", "D:/experiments/python3145/python.exe"]`
- 退出码：0
- 完整输出：install-python.log

## install-frontend

- 开始：2026-11-30T12:57:46.478039+08:00
- 结束：2026-11-30T12:58:00.644667+08:00
- cwd：`D:\CourseLabs\ExperimentA\run-01\integration-review\project\recheck-02\project\runtime\round-02-execution`
- argv：`["npm.cmd", "--prefix", "frontend", "ci", "--no-audit", "--no-fund"]`
- 退出码：0
- 完整输出：install-frontend.log

## profile-34

- 开始：2026-11-30T12:58:13.674826+08:00
- 结束：2026-11-30T12:58:14.003189+08:00
- cwd：`D:\CourseLabs\ExperimentA\run-01\integration-review\project\recheck-02\project\runtime\round-02-execution\frontend`
- argv：`["node", "--test", "tests/member-profile.test.js", "tests/member-profile-preflight.test.js"]`
- 退出码：0
- 完整输出：profile-34.log

## frontend-full

- 开始：2026-11-30T12:58:22.690444+08:00
- 结束：2026-11-30T12:58:24.081774+08:00
- cwd：`D:\CourseLabs\ExperimentA\run-01\integration-review\project\recheck-02\project\runtime\round-02-execution`
- argv：`["npm.cmd", "--prefix", "frontend", "test"]`
- 退出码：0
- 完整输出：frontend-full.log

## frontend-build

- 开始：2026-11-30T12:58:32.496295+08:00
- 结束：2026-11-30T12:58:34.014162+08:00
- cwd：`D:\CourseLabs\ExperimentA\run-01\integration-review\project\recheck-02\project\runtime\round-02-execution`
- argv：`["npm.cmd", "--prefix", "frontend", "run", "build"]`
- 退出码：0
- 完整输出：frontend-build.log

## prepare-fictional-02

- 开始：2026-11-30T12:59:04.303748+08:00
- 结束：2026-11-30T12:59:07.432843+08:00
- cwd：`D:\CourseLabs\ExperimentA\run-01\integration-review\project\recheck-02\project\runtime\round-02-execution`
- argv：`["D:\\CourseLabs\\ExperimentA\\run-01\\integration-review\\project\\recheck-02\\project\\runtime\\round-02-execution\\.venv\\Scripts\\python.exe", "tools/lab_runtime.py", "prepare"]`
- 退出码：0
- 完整输出：prepare-fictional-02.log

## edge-f01-demo

- 开始：2026-11-30T12:59:16.870705+08:00
- 结束：2026-11-30T12:59:23.834834+08:00
- cwd：`D:\CourseLabs\ExperimentA\run-01\integration-review\project\recheck-02\project\runtime\round-02-execution`
- argv：`["D:\\CourseLabs\\ExperimentA\\run-01\\integration-review\\project\\recheck-02\\project\\runtime\\round-02-execution\\.venv\\Scripts\\python.exe", "tools/f01_edge.py", "--mode", "demo"]`
- 退出码：0
- 完整输出：edge-f01-demo.log

## edge-f01-development

- 开始：2026-11-30T12:59:34.968544+08:00
- 结束：2026-11-30T12:59:42.767348+08:00
- cwd：`D:\CourseLabs\ExperimentA\run-01\integration-review\project\recheck-02\project\runtime\round-02-execution`
- argv：`["D:\\CourseLabs\\ExperimentA\\run-01\\integration-review\\project\\recheck-02\\project\\runtime\\round-02-execution\\.venv\\Scripts\\python.exe", "tools/f01_edge.py", "--mode", "development"]`
- 退出码：0
- 完整输出：edge-f01-development.log

## edge-normal-demo

- 开始：2026-11-30T13:00:19.967082+08:00
- 结束：2026-11-30T13:00:38.057247+08:00
- cwd：`D:\CourseLabs\ExperimentA\run-01\integration-review\project\recheck-02\project\runtime\round-02-execution`
- argv：`["D:\\CourseLabs\\ExperimentA\\run-01\\integration-review\\project\\recheck-02\\project\\runtime\\round-02-execution\\.venv\\Scripts\\python.exe", "tools/integration_edge.py", "--mode", "demo"]`
- 退出码：0
- 完整输出：edge-normal-demo.log

## edge-normal-development

- 开始：2026-11-30T13:00:47.360699+08:00
- 结束：2026-11-30T13:01:08.971865+08:00
- cwd：`D:\CourseLabs\ExperimentA\run-01\integration-review\project\recheck-02\project\runtime\round-02-execution`
- argv：`["D:\\CourseLabs\\ExperimentA\\run-01\\integration-review\\project\\recheck-02\\project\\runtime\\round-02-execution\\.venv\\Scripts\\python.exe", "tools/integration_edge.py", "--mode", "development"]`
- 退出码：0
- 完整输出：edge-normal-development.log

## original-node-probe

- 开始：2026-11-30T13:02:16.178357+08:00
- 结束：2026-11-30T13:02:16.339023+08:00
- cwd：`D:\CourseLabs\ExperimentA\run-01\integration-review\project\recheck-02\project\runtime\round-02-execution`
- argv：`["node", "tools/profile-preflight-probe.mjs"]`
- 退出码：0
- 完整输出：original-node-probe.log

## edge-extra-demo

- 开始：2026-11-30T13:02:24.817854+08:00
- 结束：2026-11-30T13:02:33.860881+08:00
- cwd：`D:\CourseLabs\ExperimentA\run-01\integration-review\project\recheck-02\project\runtime\round-02-execution`
- argv：`["D:\\CourseLabs\\ExperimentA\\run-01\\integration-review\\project\\recheck-02\\project\\runtime\\round-02-execution\\.venv\\Scripts\\python.exe", "tools/extra_edge.py", "--mode", "demo"]`
- 退出码：0
- 完整输出：edge-extra-demo.log

## edge-extra-development

- 开始：2026-11-30T13:02:44.279542+08:00
- 结束：2026-11-30T13:02:53.971787+08:00
- cwd：`D:\CourseLabs\ExperimentA\run-01\integration-review\project\recheck-02\project\runtime\round-02-execution`
- argv：`["D:\\CourseLabs\\ExperimentA\\run-01\\integration-review\\project\\recheck-02\\project\\runtime\\round-02-execution\\.venv\\Scripts\\python.exe", "tools/extra_edge.py", "--mode", "development"]`
- 退出码：0
- 完整输出：edge-extra-development.log

## versions

- 开始：2026-11-30T13:06:45.825468+08:00
- 结束：2026-11-30T13:06:46.518657+08:00
- cwd：`D:\CourseLabs\ExperimentA\run-01\integration-review\project\recheck-02\project\runtime\round-02-execution`
- argv：`["D:\\CourseLabs\\ExperimentA\\run-01\\integration-review\\project\\recheck-02\\project\\runtime\\round-02-execution\\.venv\\Scripts\\python.exe", "tools/versions.py"]`
- 退出码：0
- 完整输出：versions.log

## 应用启动前失败

prepare-fictional首次使用相对.venv入口，Popen报WinError2，应用未运行；空日志保留。改本轮runner为绝对解释器后prepare-fictional-02首次实际prepare成功。没有覆盖已有库或删除失败记录。

## 前置及封存只读命令

- Get-Location / Get-Date -Format o：cwd、工具时刻。
- Get-Content -Raw、Python json.loads：完整读取7入口；JSON整体解析。
- Python hashlib/stat/Path.resolve/is_symlink/is_junction：逐项核验2147/202/380/134/134及索引自身；开始/结束见inputs摘要。
- rg --files与指定目录iterdir：只在本副本定位公开资料；首次猜测历史输出位置失败保留见failure清单。
- Get-Content和Python逐段读取：原F01/Node/Edge、fix-only.patch、当前调用链/测试、正式相关契约、RUN和公开工具、累计差异及R1-M01。
- Python difflib/hashlib：3路径/旧assert行/累计39块独立比较；见mechanical/cumulative记录。
- Python socket.connect_ex：运行前后核对四端口。
- Get-CimInstance受限筛查本轮执行根相关python/node/Edge：残留0，未终止未知进程。
- view_image：读取visual-check所列5幅图片。
- Python新建输出/白名单复制：只写本轮输出及新runtime；没有修改受保护输入。

上述只读准备命令的完整交互原文在本聊天工具轨迹中；不编造其缺测逐条时刻，失败列表保留。

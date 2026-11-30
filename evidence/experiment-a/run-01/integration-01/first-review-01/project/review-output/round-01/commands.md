# 命令与读取审计

每条执行工具命令显式workdir为本project；唯一子工作目录为新建runtime/v5-source，其cwd在commands.jsonl对应记录中。顺序执行，无子agent。原始工具调用记录还保留在本聊天，精确聊天ID缺测。

- 首次工具：Get-Location、Get-Date -Format o、完整读取AGENTS.md、_bmad-output/project-context.md、REVIEW-STATUS.md，时刻2026-11-30T11:53:04.2413097+08:00。
- 三个JSON整体解析，独立重算全部受保护路径/字节/SHA-256，核对路径界内、无链接和重复；写inputs-start.json。REVIEW-INPUTS自身另与指定摘要比较。
- rg只用于本project明确来源/工具/差异定位；audit.py read/range记录本地契约、代码和独立差异实际读取范围。未沿历史绝对路径访问外部材料。
- 自编audit.py、反例/长文本脚本及本轮报告由Python写入review-output/round-01；没有改产品。日志中命令-start/end记录实跑argv、cwd、时刻和退出码。初始探查、脚本写入、文件索引/差异生成/截图查看及最终报告生成属于本聊天工具记录，并非全部由audit.py包装，缺少单独时刻不补估。
- 依赖命令：uv --no-config sync --frozen --python D:/experiments/python3145/python.exe；npm.cmd --prefix frontend ci --no-audit --no-fund。后端解释器为既有工具，不从该目录补项目材料；Edge仅调用标准安装位置的可执行工具。
- 新建runtime内uv/npm缓存及空npm用户/全局配置，UV_NO_CONFIG；应用/SMTP/PYTHONPATH/PYTHONHOME环境清除；TEMP/TMP设runtime/review-temp。未打开个人配置/凭据/数据库。依赖下载限原锁安装用途，没有外网检索。
- 后端保留指定ignore/deselect，显式basetemp和cache_dir在runtime；完整命令与JUnit见backend-tests.log、commands.jsonl。另4项并发取证是已通过用例的重复留证，不加到541。
- 前端测试/构建及prepare/smoke/profile-runtime/v5准备升级、Edge demo/development、反例和长文本验证均分别留日志。
- 原lab_runtime guard-probe含外部路径探针，未执行；不将开发guard JSON当本轮实跑。测试自带隔离验证只在本轮runtime新虚构副本运行，按其正文审阅后执行。
- Get-NetTCPConnection仅核对指定端口；专用进程清理来自工具owned清单，未终止未知进程。residual-owned-processes.json为本project路径筛选快照，不等于操作系统强隔离证明。
- 最终重算与开始比较全部880/202/877及REVIEW-INPUTS自身；新安装/构建/虚构运行输出单列new-artifact-inventory.json。公共输出封存排除runtime新秘密/库/浏览器配置及依赖环境。

没有执行Git暂存/提交/推送或读取Git历史，没有调用外部材料技能，没有修复/应用产品或接受故事。失败/截断/路径错误/截图补验和产品反例见failure-retest-unexecuted.json。

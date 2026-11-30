# 工具读写路径与命令证据

所有仓库命令均显式`workdir=D:\CourseLabs\ExperimentA\run-01\X\project`。本聊天原始exec/apply_patch/view_image调用保留精确命令、路径、stdout和退出码；应用自检和运行命令另由本组辅助器保存原始log及JSON。工具执行会话编号仅用于定位原调用，不是聊天ID。

## 读取集合与例外

- 根规则：AGENTS.md、_bmad-output/project-context.md（预检完整读取，上下文保留）；四份BASELINE/RUN声明。
- X本地技能：.agents/skills/bmad-build/SKILL.md；唯一一次指定render命令输出的workflow/step-01/compile-epic-context/step-02/spec-template/step-03/sync-sprint-status。未执行step-04独立评审阶段或其他项目/全局同名技能。
- 批准规划：本X下PRD、三份生效amendment、ARCHITECTURE-SPINE、technical-contract、verification-plan、local-runbook、DESIGN、EXPERIENCE、epics正式完整1.7及相关追溯；decision-log指定D-012/023/037/058/059/074/075/081/085/096/116。历史1.7 proposal仅识别其historical-review-copy状态，不代替主文。
- 第一次技能规定的规划/实施文件清单递归列举包含历史规划reviews路径，随后暂停，用户明确属于准备输入；命令、五个路径、停止和澄清见SESSION。后续只按明确路径读取，不默认读取历史reviews正文。
- 唯一用户另行精确指定的外部继续提示词单文件读取见SESSION原命令；未沿该父目录搜索，不读取其他开发/评审/协调材料。其全文已由操作者主动交接，当前开发仍只用X材料与批准契约。
- 代码调查/自检：backend/app、backend/tests、backend/migrations、frontend/src、frontend/tests、tools小范围路径，以及明确根锁/依赖/跟踪文件；不会进入node_modules、个人instance或凭据目录调查业务。变更前复制的121项路径在before-sha256.csv精确列出。
- 运行消费：共同lab_runtime在X/runtime读取虚构baseline.sqlite3、虚构private-config/private-login及副本；这些只用于既有隔离演示，不读取个人库/现实凭据，也不将其内容复制入交付。pytest临时目录在X/runtime/story17-temp。Python应用审计拒绝个人配置/库和真实SMTP；实际阻断记录为空。
- 实际Edge：明确安装位置的系统Edge可执行文件作为工具启动（非项目外材料输入）；独立用户配置/截图/日志全部在本X/runtime/story17-edge-*，本机CDP 9241。没有读取操作者既有浏览器配置。Node/Python及系统运行库作为运行依赖使用。

## 写入集合

- 源码/测试/工具：code-before-after.csv逐路径列出新增与修改；完整内容差异complete-diff.patch含新增源码。
- 本X实施规格、epic上下文及sprint-status中1.7状态；不写主项目或其他条件。
- 本组evidence/implementation/1.7/development-01：原始命令、变更前快照、需求问答、逐AC报告、人工指南、哈希/差异和脱敏运行结果/截图；不递归包装历史证据。
- frontend/dist：按锁构建产物，build-sha256.csv记录。
- runtime：虚构副本、Edge独立profile/截图/日志、测试临时文件和本组工具缓存。没有prepare覆盖，检查通过真实API推进了虚构基线中的关联/申请版本；不回退或重置掩盖事实。
- 本地技能渲染生成的工作流快照已从首次成功结果沿用，没有重跑渲染器。

没有执行Git、网络检索、远程项目操作、子agent、真实发信、AutoDL或独立首评。没有新增或升级应用依赖。Full access沿操作者核实记录；这些是调用及应用审计证据，不声称存在操作系统强沙箱或对所有原生进程底层文件访问完成全面审计。

## 保留失败与修复

原始stdout见commands及聊天：变更前清单漏manage.py、GBK回显异常、前端暂态绑定失败/中断、Unicode空白红绿、Edge握手判断失败/复跑键前置失败均保留。第一轮前端中断没有完整JSON收口，不补造总结果；另外附interrupted-frontend.json说明。所有成功重测是另一个带时刻文件，不覆盖失败。

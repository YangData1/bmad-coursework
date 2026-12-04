# 故事3.3：新空白聊天独立评审请求

在Codex切到下方项目目录，**新建空白聊天**，用途为独立评审；本开发聊天已参与实现，不能替代独立结论。粘贴下方完整提示。无需创建实验A的X/Y目录，不使用已操作的人工副本。

```text
请使用已安装的 bmad-code-review，独立评审故事3.3“向现有有效管理员移交唯一主管理员职责”。中文逐步辅导，每批最多三个问题，顺序执行，不启动子agent。

项目目录：D:\UserData\Documents\ChatGPT\软件工程项目

先完整读取根AGENTS.md及_bmad-output/project-context.md，再按来源读取正式epics故事3.3全部17项AC、D-112/113、PRD/技术/验证/运行及UX原始契约；读取第二轮计划与R1—R3、3.2正式接受及R31-01/R32-01修复接续，不依赖本请求的摘要代替契约。

真实基线HEAD：f67f00e97d501a09cc03d481ede99f36df998a75
分支：main
标题：feat: demote administrators while retaining member access
3.3全部为未提交工作区。先独立核对HEAD、分支、索引、完整跟踪/未跟踪差异和新增源码；不信任开发报告替代源码追踪。

主要入口：
_bmad-output/implementation-artifacts/spec-3-3-transfer-head.md
evidence/acceptance/3.3/report.md
evidence/acceptance/3.3/before-state.json
evidence/acceptance/3.3/delivery/manifest.json
evidence/acceptance/3.3/delivery/source.patch
evidence/acceptance/3.3/delivery/documents.patch
evidence/acceptance/3.3/delivery/evidence-manifest.json
evidence/acceptance/3.3/verification-summary.json
evidence/acceptance/3.3/failure-history.json
evidence/acceptance/3.3/system-verification-checklist.md
evidence/acceptance/3.3/manual-preflight-01/results.json
evidence/acceptance/3.3/manual-check-guide.md

必须检查：
1. 仅当前head可交接；D-112目标两个既有序号/资格/角色、head归属版本及当前登录在锁后原子核验；只UPDATE固定slot1及version+1，双方仍admin、原账号/资格/凭据/资料/三类登记保持；失败H留任、共同回滚、数据库与启动保护不留零head或多head。
2. 真实任命/降级/撤销/交接与归属往返、目标角色/资格周期、等待改密、任免/降级两序及普通管理七类/本人三类×双方×两序。旧请求不能跨后续周期生效，不能用改库fixture冒充完整业务联动。
3. P12普通确认/取消、双方原会话、原H去许可P09/仍admin、新B取得P12；未知先本人context、失head不得继续读候选、不倒推超时经过、不自动重放。悬挂/晚响应/旧finally/目标切换/旧ack与实际后退/共享晚回包不回填、不阻塞新操作、不夺焦点。
4. 特别独立复核开发自检修过的导航边界：P12→P09导航身份核实悬挂时，原H再被真实降级/撤销，必须进入最新P01提醒；检查App导航finally接续是否可靠。修前bundle复现及修后最终两模式证据均保留。许可P09的焦点交接还须尊重后续用户活动/生命周期，不能让旧确认抢新焦点。
5. 最终相关后端390实际通过（含新增100及NFR-2三类30轮）；全后端1099仅收集，709本轮未重跑，Git原六项未执行，不冒称全量。前端619/最终构建、新交接两模式各19组/各自重启、back/shared各4组、原角色焦点34总组、旧ack各9组、降级各16组/重启及改密两模式/重启分别按真实日志/代码状态核对。不要把旧98、609或复用证据重复相加。
6. 逐项AC、FR/NFR/E1-R1—R4/完整F7当期联动和后续全系统清单；单故事技术结果不能替代全系统/本人接受/外部价值。

以下既有本地项继续保留、排除于交付，无需重复询问：
evidence/acceptance/2.7/backend-target-01.log
evidence/reviews/2.4/round-01/empty-npm-config/cache/
evidence/reviews/2.6/round-01/empty-npm-config/cache/
evidence/reviews/2.6/round-02/empty-npm-config/cache/
其他非本次变动另行说明，不覆盖原件。

只在新建且标明虚构的隔离环境/MockSMTP验证，不读取个人库、个人配置或个人凭据、不发真实邮件、不操作AutoDL；不操作原人工副本。保留原失败/修复/重测历史，验证输出用新的评审目录和标签，不覆盖开发材料。

当前授权仅独立评审和记录，不修复产品，不更改规格/规则/原接受记录，不标done，不暂存、提交或推送Git，不自动关闭史诗/冲刺/项目或执行全系统收尾。用户要求优先于技能默认并行、自动修复或自动状态更新。Git六项及D22-01继续medium/defer/open，不运行含git add/checkout-index的test_git_checkout.py；O26-01仍open/root-cause-unknown；R1—R3 in-progress；实验A继续观察至北京时间2026-12-07 19:56:03，不提前结算。

请给出有代码/契约/执行证据的问题，区分本次、既有及未验证项；没有问题就如实报告，不为凑数编造发现。将报告/问题清单和实际执行范围保存到evidence/reviews/3.3/round-01/，提供简短交接文字。独立评审与A人工接受分开，人工0/18及接受空、累计19条149点保持。
```

完成后把评审结论、报告/问题清单路径和交接文字带回**本故事原开发聊天**。有问题时由本开发聊天按实际编号修复自检，再回原评审聊天独立复验；通过后本聊天按R2重新核对版本/虚构副本，再开始人工第一批M01—M03。没有问题也不自动标done或替A接受。

# 全系统验证第二批：机器与本人恢复补核完成，O26保留

日期2026-12-05，北京时间。用户已带回D22独立关闭并授权继续本批。全过程顺序执行，无子agent；未读取个人配置/凭据或个人库，未真实邮件/AutoDL，未暂存提交推送主项目，未关闭史诗/冲刺/项目或提前结算实验A。

## 版本与目录

- 主项目：D:\UserData\Documents\ChatGPT\软件工程项目，main，HEAD为bb6ef6a6c1e20128467847f933f063ac08599a96。
- 代码候选：该HEAD加已独立评审D22两文件补丁，SHA-256为6839b852db1318261c0bdd86149a9cb5aa8566b7e3119ad5bdc1440a2291c6d6；无新提交。当前新台账/报告另附交付，不冒充已进入HEAD。
- 独立虚构根：D:\UserData\Documents\ChatGPT\_codex-isolated-validation\system-20261205-02。
- 恢复源码副本：该根下restore-source，322份当前源码/构建文件（319源码/配置/测试＋3构建）。原库在restore-source/instance/app.sqlite3，完整备份为restore-source-full-backup.sqlite3，另路径恢复为restore-source-restored.sqlite3。配置和新生成内部口令留该虚构目录，不进入证据交付。
- 真实完整检出：该根下delivery-checkout；全新.venv/node_modules，未复制主项目依赖。实际干净检出HEAD，再git apply已评审补丁。候选Git状态预期仅修改Git测试和新增隔离测试；不能称为“有新修复的干净提交”。

[版本记录](candidate-version.json)、[当前输入指纹](candidate-source-manifest.json)、[检出后干净基线](checkout-clean-baseline.json)、[叠补丁核对](checkout-candidate.json)及[完整冷运行结果](clean-delivery-results.json)分开记录。

## 本批实际结果

| 事项 | 结果/证据 |
| --- | --- |
| D22状态同步 | 独立closed/verified、新增待修0、原六项6/6；[依据和报告指纹](issue-status.json)。当前ledger/维护规格/问题CSV同步，旧报告/失败不改 |
| 完整虚构库 | 新真实注册6账号、CLI初始head、审批、self/管理关闭/未结束、三次交接、任免/撤销/重申拒绝补正重审、Mock换邮箱/改密；最新head为ID2/version4，原H仅active/member |
| 备份恢复 | [restore-full.json](restore-full.json)：10表全部有数据；完整schema/各表摘要、外键/完整性、唯一head及部分唯一索引核对；源文件字节保持，SQLite backup到独立文件后再恢复到另一文件，未覆盖源库 |
| 恢复正常运行/重启 | [restore-runtime-results.json](restore-runtime-results.json)：Waitress＋真实Edge首次及新PID同库重启，B仍head、H仍member、S两条当前计划，全部表摘要保持；已有head再次bootstrap预期拒绝 |
| 真正完整检出 | 首次Windows长路径失败保留；单次core.longpaths=true重试成功，干净基线status为空；随后真实git apply并逐项核对319源码，包含D22新增全文 |
| 冷依赖与构建 | 实际uv --no-config sync --frozen --group dev及npm ci；空用户/全局npm配置、独立缓存；全新.venv/node_modules。未升级依赖；冷构建3份产物与已接受版本逐字节相同 |
| 冷候选必要测试 | [cold-test-facilities.xml](cold-test-facilities.xml)：普通入口23/23，含Git原六项6/6、新子进程5、迁移9、公共隔离3；不是1099业务全量重跑 |
| 从零初始化/引导 | configure-local/init-db真实执行，初始accounts/head均0；无head正常启动预期拒绝；真实Mock注册/申请后CLI引导，再经业务API形成最新角色周期 |
| 冷两模式与重启 | [cold-runtime-results.json](cold-runtime-results.json)：demo构建同源、development真实Vite代理分别运行并各自新PID重启；真实Edge及前后数据库全表相等，所有专用上下文已停止 |
| FR/NFR/跨故事 | [合并矩阵](system-verification-matrix.md)、[264项AC逐行索引](ac-index.md)、[NFR原始逐项提取](nfr-evidence.json)、[复用谱系](reuse-lineage.json)。保留原轮实际1099/619/30轮，不跨轮相加 |

上述原恢复/冷运行均为机器证据，其中human_acceptance=null保留原时点。既有同版本20条故事本人接受不重做；A现已对本批M1—M3回复“都符合预期”，见[当前本人结果](manual-results.json)、[原步骤](manual-check-guide.md)及[反馈后只读核对](manual-confirmation-01/feedback-and-readonly-verification.json)。实际服务记录包含同端口62851的PID270864→290580及各自停止，恢复库全表/最新head/角色与核对前一致；端口无监听另留证。本批操作确认不当成全系统无保留接受或O26风险接受。

## 实际执行入口和复现边界

全部同名-command.json记录实际命令、目录、起止及退出码。运行后不要原目录重复调用init/clone覆盖；本批工具拒绝同轮覆盖，失败修正另有轮次。run_restore.py顺序执行新库/真实API/CLI/完整恢复；runtime_checks.py验证服务/浏览器/重启；clean_delivery.py完成完整检出/补丁/锁安装/冷运行；merge_evidence.py只合并真实记录。工具由本项目.venv作记录器，冷应用/测试实际使用新候选.venv。

Windows完整检出需在单次Git命令中使用core.longpaths=true，当前原字节策略使用core.autocrlf=false。第一次长路径失败是实际发现的运行边界，不是D22或产品SQL回归。不得通过全局设置、删除历史证据或数据库规避。完整过程见[failure-history.json](failure-history.json)与checkout-failure-preserved.json。

本次已用独立空配置运行包管理器，npm升级notice未执行；测试及浏览器无真实邮件。任意将来真实SMTP/个人库迁移均不在本次范围。数据库/口令/配置仅本轮虚构根，不纳入final-manifest。

## 尚未关闭

O26-01保持open/root-cause-unknown，保留未量化间歇身份核实失败/草稿丢失可用性风险；受控恢复及未复现不能销项，不代填风险接受。M1—M3本人补核已确认完成，不据此关闭O26。现实管理员/外部使用价值/教师门禁仍未验证；当前不宣称全系统无保留通过或课程验收通过。

R1—R3效果留第二轮回顾；实验A仍到2026-12-07 19:56:03北京时间。20条故事done/162点及史诗/冲刺/项目状态保持。机器交付时点的final-manifest.json保持原件；本次本人反馈状态变动另存manual-confirmation-01/before和该目录manifest，保护核对另记，不覆盖旧指纹或冒称重跑套件。


## A最终限定风险决定（D-222）

A已选择B，限定当前已验证候选与本次课程交付作有保留接受。O26仍open/root-cause-unknown，根因/频率/其他页面或环境范围未知；未保存名称/识别说明草稿可能丢失，恢复先核实身份与原ID保存结果，再手动填写，不自动重放。决定原话见risk-decision-01/decision.json，当前最终记录见final-qualified-acceptance-summary.md，根KNOWN-LIMITATIONS.md披露完整限制。原待决记录和独立评审保留；当前接续Git准备，不执行暂存/提交/推送，不关闭上层状态或提前结算实验A。

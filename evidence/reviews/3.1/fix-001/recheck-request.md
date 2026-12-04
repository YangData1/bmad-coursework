# 发给原3.1首评聊天的复验请求

继续使用产生`evidence/reviews/3.1/round-01/report.md`的**原独立评审聊天**，目录仍为`D:\UserData\Documents\ChatGPT\软件工程项目`。不要新建评审聊天或切到实验X/Y目录；本开发聊天保留，供复验后返回。将下面整段发回原评审聊天即可，本轮无需本人操作应用。

```text
请独立复验故事3.1首评P2 R31-01，中文、顺序执行、不启动子agent。原首评“需修改”及其全部材料保持原字节；请依据实际复验决定是否关闭R31-01，不采用开发自检替代。

项目：D:\UserData\Documents\ChatGPT\软件工程项目。
先完整读取AGENTS.md与_bmad-output/project-context.md，再接续正式AC-3.1-13/14/15、UX生命周期/焦点及技术契约。真实HEAD/基线仍158e915b3b7ca58f1384b9f9aef3e52a13867cf2/main；当前修复为未提交工作区，不暂存、提交或推送，不开始3.2，不修改规则。

修复入口：evidence/reviews/3.1/fix-001/report.md、before-state.json、delivery/manifest.json。通读完整故事source.patch/documents.patch及修前工作区fix-only.patch/fix-documents.patch，核对磁盘原字节、冻结块、原开发/原首评/既有排除项和Git索引保护。

产品只变更administration.js、ManagementAdministratorsView.vue并新增action-focus.js：模型既有operation/epoch闭包核对当前操作/账号/目标/权限与已核实epoch；页面焦点收尾另核对生命周期、后续键盘/指针活动及当前DOM焦点。当前结果false仍能定位错误，身份恢复准备阶段避免自动加载竞争；后续活动仅抑制焦点，不取消许可读取或重放写入。

修前before-focus-01用你原来的focus_probe.mjs两模式复现4项focus_stolen=true，外层反例断言退出1，保留原失败。修后原探针4项通过属于中间版本；最终focus-matrix-05两模式34项实际DOM检查覆盖原分支、旧GET/POST晚成功/失败、focus及pagehide/pageshow后的新context/目标核对、新读取仍忙碌、后续键盘活动和正常选择/任命/取消/错误恢复。focus-matrix-01/02工具失败、03身份恢复焦点中间失败、04通过32项均保留。最终前端frontend-03实际555通过（原540+15新测试），build-03通过，runtime-regression-01最终两模式原完整矩阵及各自重启通过。

重点确认不能仅因模型select/confirm返回false就跳过所有当前错误反馈；不能只断言目标数据。请复验实际document.activeElement、旧回调不抢焦点、当前正常/取消/错误恢复仍定位、新忙碌/目标/权限和POST计数不退化。脚本入口scripts/verify_administration_focus_runtime.py，默认scripts/verify_administration_focus_edge.mjs；也可只读复用你原focus_probe.mjs，输出使用全新目录，别覆盖原失败/首评。开发runner为scripts/run_administration_focus_check.py，使用新label输出在fix-001；独立评审请保存你自己的新round-02材料及日志，实际范围由你按影响选择。

本轮后端产品/迁移/原测试未变，没有执行后端pytest全套，也没有再收集935。原935仅历史收集/分批去重口径，不能写成本次全量通过；此前开发932+3、最终90及独立90仍按其原时点保留。Git六项仍不执行，D22-01 medium/defer/open、O26-01 root-cause-unknown及未来正式降级/交接/E1-R4/最终全系统义务保持。实验A继续至北京时间2026-12-07 19:56:03，不提前结算。

只使用新虚构隔离库/MockSMTP，不读写个人库/个人凭据，不真实邮件或AutoDL；不要操作旧人工副本（它仍旧构建，未进行人工检查）。保持review/in-review，人工0/15、接受空、17条128点，不标done、不关闭史诗/冲刺。复验后给出真实结论、R31-01逐项状态/证据及新增问题（若有），将摘要和报告路径交回原开发聊天；本开发自检没有自行关闭问题。
```

返回当前开发聊天时，只需转贴原评审的结论、问题状态和报告路径。需修改则继续修复/原聊天复验；通过后再安排新版人工副本，不把技术通过代填为本人接受。

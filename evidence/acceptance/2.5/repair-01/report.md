# R25-01修复开发自检（待原评审独立复验）

故事保持原生`review` / 规格`in-review`。R25-01仍由原评审聊天决定关闭，本开发聊天不自行关闭。A人工验收/接受均空，首轮“需修改”、原未勾选Review Findings、D22-01及所有失败原件保持。

## 问题、依据及修复

A明确委托按独立首评复现和修复。已完整读取根AGENTS.md、项目规则主文、首评report.md/findings.json、已批准2.5规格、正式2.5及技术/UX契约，沿本聊天已加载的bmad-build补丁接续顺序实施，不重复执行技能入口、不启动子agent。没有新增需求选择或规则变更。

真实HEAD/基线`a0b9dfd65b29c27b0bc6f30f90e53d8ab1331c0a`，分支`main`；修复前源码/构建与原交付manifest完全一致，评审聊天只新增评审/发现记录，均为可解释变动。[修前核对](preflight.json)。产品仍是该基线上的未提交故事2.5工作区，不能把HEAD冒称当前源码。

根因是更新模型在换目标时清掉context/base，却保留组件共用的busy；旧PATCH/原ID GET的finally无操作归属检查，只能等旧Promise结束才恢复当前目标。现在`createUpdateRegistration`为每次保存、原ID核对和刷新分配操作代次：

- 切换目标或明确失权使原操作失效，并立即释放原操作对当前界面的忙碌占用。新目标取得当前合法身份和数据后可正常创建、更新、取消/确认结束和核对。
- success、catch、reload和finally均核对操作归属；旧响应/旧失败/旧收尾不得修改后来新目标的context、result、feedback、busy或触发原目标重读。当前新请求悬挂时，旧finally不能错误解锁。
- 切换不表示服务端请求取消。已发起且尚未确认的原登记ID、账号/服务器和nonce只在当前详情组件内存保存；返回原服务器仍显示未确认提示及原ID核对入口，不能用当前N或新保存值反推某次请求结果，不自动重放。核对完成后基于最新值手动修改。
- 内存记录不保存草稿/共享资料，不写URL、浏览器持久存储或历史表；明确失权/换账号/退出及卸载清除。整个详情组件卸载或整页刷新后仍沿已有加载当前状态路径，不新增跨页面历史追踪功能，不承诺网络请求取消。

产品修复只改`frontend/src/usage-registrations.js`的更新模型；`ServerDetailView.vue`、创建/结束模型语义、api客户端和全部后端保持修前原字节。原服务端当前资格/本人归属、CSRF、expected_version先验、说明/严格未来和已结束保护保持；未改迁移、依赖或项目规则。

## 修前真实失败

| 检查 | 结果 |
| --- | --- |
| 原评审模型，原脚本未改 | [original-model-before.log](original-model-before.log)：0通过、4失败；PATCH/GET×新目标已有/空，均在旧响应仍悬挂时检查失败。 |
| 原评审Edge复现，新虚构库 | [edge-before/results.json](edge-before/results.json)：demo/development各4场景复现阻塞，8/8。运行退出0仅代表复现完成；每模式`productMeetsTargetIndependence=false`。首评原件不覆盖。 |
| 新增有效行为回归作用于修前产品 | [new-model-before.log](new-model-before.log)：14项全部失败、0跳过/取消。包括新目标立即可操作、旧finally不能解锁新PATCH、切回原R的新GET重叠和失权清理；修前模型原字节另存before并核对首交付摘要。 |

以上红测是产品缺陷证据，不排除为工具错误。[failure-history.json](failure-history.json)另记修复过程中实际发生的测试前置/脚本问题，不混淆两类结论。

## 修后验证

所有操作顺序进行，项目根目录、已有锁定`.venv`；每条实际命令/退出码及起止观测见同名`-command.json`。npm使用新空用户/全局配置和独立缓存。全部临时文件库、真实迁移/外键/CSRF、MockSMTP，不读取个人配置凭据，不真实发信或操作AutoDL。

| 检查 | 实际结果与证据 |
| --- | --- |
| 原独立模型探针 | [original-model-after.log](original-model-after.log)：原4项全部通过，脚本未改。 |
| 新增悬挂/重叠回归 | [new-model-after-01.log](new-model-after-01.log)：14项通过；计入下方437，不重复相加。 |
| 全部前端 | [frontend-after-03.log](frontend-after-03.log)：437通过，0失败/跳过/取消。保留原创建/共享/结束、R24-01、版本/失权/未知和晚响应保护。 |
| 构建 | [build-after-01.log](build-after-01.log)：成功，最终产品源码和构建指纹一致。 |
| 新Edge悬挂矩阵 | [pending-edge-after-03/results.json](pending-edge-after-03/results.json)：两模式各12场景。旧PATCH/GET保持未返回时，已有/空目标可核对、创建和实际self结束/重新创建，再让新T PATCH悬挂；释放旧成功/失败不改新busy。返回S后原R的核对GET悬挂时，旧finally同样不解锁；self原R和新N逐字段保持。 |
| 常规2.5闭环/重启 | [main-runtime-after/results.json](main-runtime-after/results.json)：两模式四种说明/版本先验/共享读回/真实更新结束/未知及各自同库重启通过；当前原ID核对能力保持。 |
| 原晚响应矩阵 | [late-runtime-after/results.json](late-runtime-after/results.json)：两模式各20场景通过，PATCH/GET晚成功/失败、参数路由、历史后退、卸载、切走停留和当前未知；返回原目标现在先原ID核对，不以丢弃context冒充请求取消。 |
| 原创建/共享/结束专项 | [related-runtime-after/results.json](related-runtime-after/results.json)：原2.2/2.3/2.4浏览器脚本各两模式及各自重启通过，新环境/新证据，未复制旧结果。 |
| 相关后端 | [backend-related.log](backend-related.log)：131项通过，定向复测更新/原ID结束/共享的授权、版本、真实竞争、故障和身份保持；确切数量以该日志为准。未重跑全730，原独立首评730项作为后端同字节证据接续。 |
| 本人环境机器预检 | [manual-preflight.json](manual-preflight.json)：修后源码/构建一致的新虚构副本、启动/停止/重启/角色页面只读核对；最终停止。A本人操作及接受仍空。 |

独立会话Edge为稳定版158.0.4370.45，1280×720/100%，常规主流程含1440/900/640；相关图像和JSON与日志同目录。新矩阵截图记录新请求busy与原ID返回核对；截图不替代业务请求/第三连接。

## 回归更新与限制

既有4个“target-return”模型用例原先要求切回时context=null，和本次明确要求保留原请求核对信息不同。已增强为切回保留R、旧结果不回填、随后只读核对R再按N恢复合法操作；第一次修后433/437通过的失败保留。第二轮435/437通过的2个失败来自模拟新GET重复使用旧reject Promise，已修正为新的GET响应；第三轮437通过。没有删除原失权/异常/版本/新旧ID断言。

晚响应Edge脚本相应在同组件返回原服务器时核对R，而其他目标/卸载后仍不得回填孤立未知；新增14项和原独立4项在原字节上的失败证明产品修复有效。新Edge第一轮脚本访问身份核实期间已隐藏的控件触发TypeError，另轮使用“busy持续且写控件未启用”同时检查隐藏/禁用；旧请求未返回时新目标控件实际可操作仍有独立断言和真实操作。原失败全部保留。

本次只读内存恢复不提供网络取消/无限等待解决承诺，也不新增后台事件或跨卸载原ID追踪；旧请求在服务端仍按原ID/版本/授权处理。返回原目标需先核对当前保存状态，不能将此核对说成原请求历史已确定。

## 交付与剩余事项

- [完整源码差异、修复增量及指纹](delivery/manifest.json)：`source.patch`从真实HEAD包含整故事全部改动/新增全文；`source-increment.patch`从首交付/修前字节只包含本次产品、测试及脚本增量。`documents.patch`与`documents-increment.patch`分开。摘要为原字节，文本diff为LF；不递归ZIP或复制旧故事大封存。
- 首交付delivery和首评round-01全部原字节由preflight记录并最终复核，原“需修改”、R25-01 open/未勾选状态不改。原默认Git检查/旧修复失败历史也不覆盖。修复自检不等于独立关闭、人工接受或教师验收。
- Git原六项仍未执行、D22-01继续medium/defer且未关闭。后端/迁移/锁/规则及Git索引保持；不以摘要一致替代真实git add/checkout-index。未来真实服务器停用/启用/管理关闭、角色/E1-R4、全系统最终合并NFR/完整恢复仍对应故事。
- 当前13条94点已接受、剩7条68点保持；R1—R3继续in-progress，补查范围/原因/同版本复用在本报告列明。实验A仍观察至北京时间2026-12-07 19:56:03，不提前结算或将本次done前修正当done后返工。

下一步使用[原评审复验请求](recheck-request.md)回到原首评聊天顺序独立复验R25-01，结论带回本开发聊天后再安排每批最多三项的必要人工检查。当前不启动2.6、不暂存/提交/推送Git。

## 最终核对接续

已读完修复增量410行，产品改动仅更新模型；五个源码增量文件为模型、原/新测试、原/新Edge脚本。首交付同字节部分沿原报告，首评730/423不改成本轮结果。新矩阵第三连接补核见[pending-third-connection-audit.json](pending-third-connection-audit.json)，原/新ID及计划/终态符合实际清理顺序；这是已执行快照补核，不冒称新跑并发。原临时完整故事diff与manifest同时交付，修前和首评指纹最终再次核对。

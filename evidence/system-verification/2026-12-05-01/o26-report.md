# O26-01隔离取证：继续open/root-cause-unknown

本轮未修复产品代码，也没有证据解释历史runtime-04/development的context核实失败根因。受控注入能产生同类错误页面，但不证明历史异常由注入的网络/HTTP/解析任何一种原因造成；无故障注入观察通过也不等于已解决。

## 原始证据

原evidence/acceptance/2.6/runtime-04/development/edge.log、edge/failure.json、normal.log、vite.log及edge/second/failure.png保留。原失败发生在focus后等待草稿保留，页面显示未能核实身份/重试并清管理内容。没有失败context状态/解析/request_id及完整生命周期，无法回溯补造。原R26-01焦点修复已独立关闭，不与本观察混同。

## 本轮新执行

最终成功轮为[o26-capture-03/results.json](o26-capture-03/results.json)。Windows稳定Edge Edg/158.0.4370.45，原生headless/CDP，demo与development顺序运行；各用新.analysis/review-isolated-o26-*虚构副本、MockSMTP及真实API/CLI前置，不使用原人工库/个人材料或AutoDL。

| 场景 | 每模式实际范围 | 结果与边界 |
| --- | --- | --- |
| 原生标签切回 | 1次Target激活往返 | 采集到trusted blur/visibilitychange/focus及真实context请求，草稿保持；不是A本人操作 |
| 无故障注入focus | 10轮脚本触发focus | 草稿保持；这些是受控生命周期事件，不冒称10次自然用户切窗 |
| 保存响应跨focus | 1次真实PATCH，回包人为挂起 | focus核实后释放回包；原ID读回正确，数据库仅一次保存，无自动重放 |
| 网络失败 | 1次fetch受控拒绝 | 关闭管理内容，无错误身份弹窗，显式重试后清单恢复、手动选原ID |
| HTTP失败 | 1次合成503 | 同上；标明fake request_id，不能当真实服务503 |
| JSON解析失败 | 1次合成200无效JSON | 同上；记录解析错误类型，无草稿假恢复或自动保存 |

各模式12项无网络故障注入观察（1原生＋10脚本focus＋1回包挂起）及3类受控故障均通过；不能相加成30个独立需求/两项NFR。demo轨迹153条，development154条；各42次context-response，其中40次非注入响应均有真实request_id，其余2次为明确标注的合成HTTP/解析响应。网络注入没有HTTP响应。trace记录URL路径、方法、采集序号、performance时间、可见性/敏感遮罩、HTTP状态、content-type/no-store、request_id、解析结果及错误类型，不保存Cookie/CSRF/密码/重置能力或完整响应体。

采集序号不是应用内部identityGeneration。当前未直接导出内部代次，不能声称已经还原内部身份代次时间线；API层丢弃旧代响应的源码及既有回归可另核对。本轮采集包装fetch/Response.json会增加观察开销，有限观察窗口不能推断间歇失败概率为零。

第三连接核对每模式账号摘要、profile、head及全部登记保持；服务器仅明确一次资料保存带来的description/version/updated_at合法变化，其他字段/目标不变。没有使用角色fixture伪造正式角色流程。本轮并不验证新head备份恢复或完整业务生命周期。全部服务/浏览器由各自上下文停止；隔离库/内部口令仅留忽略目录，不进入交付。

## 工具失败与修正

- o26-capture-01：新采集脚本相对导入多上溯一层，浏览器脚本未启动；修正引用后另轮执行，原日志不改。
- o26-capture-02：采集器创建前台空标签后仍尝试填写已因真实hidden事件暂时卸载的输入，工具前置错误；失败轨迹显示trusted生命周期及200 context，不能作为O26原根因复现。改为切出前填草稿、后台建标签并等待身份/DOM恢复后另跑03；未改产品绕过核实。
- 汇总读取trace时一次未显式UTF-8，Windows默认GBK解码失败；改显式UTF-8后读取原件核对，不重跑或覆盖已通过浏览器轮次。

## 明确处置

O26-01继续open/root-cause-unknown。已有证据支持失败时关闭敏感内容、显式恢复及不自动重放；本轮没有发现越权、错误目标写入或重复PATCH，但仍有未量化的间歇核实失败和草稿丢失可用性风险。未要求A风险接受，也没有代填接受。

如再次自然出现，保留同一会话采集轨迹/截图/对应request_id与具体操作时序，先区分网络无响应、HTTP拒绝、JSON解析和旧代响应；有证据才定位最小修复并走修前失败/重测/独立评审。若仍无法复现，如实维持本状态，不强行销项。

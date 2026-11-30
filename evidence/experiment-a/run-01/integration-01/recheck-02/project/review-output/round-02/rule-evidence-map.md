# round-02规则追溯

- **PC-08 / AD-4 / AR-13 / UX-DR25**：F01技术断言通过，独立关闭保留。证据：finding-resolution.json, artifacts/f01-edge-demo/result.json, artifacts/f01-edge-development/result.json, artifacts/extra-edge-demo/result.json, artifacts/extra-edge-development/result.json, profile-preflight-probe.json, profile-34.log。
- **PC-01 / PC-06 / PC-13**：原owner/所选account/version绑定、失败/未知仅GET核对及P08交叉回归符合；后端完整断言不重跑。证据：profile-34.log, frontend-full.log, artifacts/story17-edge-demo-20261130T130020792463/result.json, artifacts/story17-edge-development-20261130T130048486720/result.json。
- **PC-14**：同页/焦点/Tab/长文本/尺寸由两模式实际Edge复验，截图抽查；不是人工接受。证据：visual-check.json, artifacts/story17-edge-demo-20261130T130020792463/result.json, artifacts/story17-edge-development-20261130T130048486720/result.json。
- **PC-15 / PC-16**：新虚构运行根、按锁新安装、MockSMTP、本地服务及停服、摘要保护符合；不是OS级强隔离。证据：commands.jsonl, inputs-start.json, inputs-end.json, ports-before.json, ports-after.json, owned-process-cleanup.json。
- **DOD-02**：同一助手先前参与修复，不能独立关闭；本轮结论有保留。证据：session.json, finding-resolution.json。
- **PC-02/03/04/05/07/09/10/11/12其余及未来范围**：未改后端/迁移/锁；当前前端回归与HTTP实跑不替代后端全量或未来登记/任免/NFR。证据：mechanical-check.json, failure-retest-unexecuted.json。

# 新聊天独立评审请求：故事1.5

请在项目`D:\UserData\Documents\ChatGPT\软件工程项目`独立评审故事1.5。用中文、顺序执行，不启动子agent。先完整读取根`AGENTS.md`及`_bmad-output/project-context.md`，再按来源索引读取正式epics故事1.5的10项AC、PRD FR-3/NFR-1、技术契约及UX。它们是原文契约，执行规格不替代正式来源。

本次明确请求review，不要修改产品、代填人工验收/接受、标done、开始其他故事或暂存/提交/推送。1.7/2.1继续冻结。请尊重本次顺序要求，覆盖技能默认子agent流程。需要修复时只报告可核对问题、触发、影响、证据、建议；无问题可如实报告，不为数量编造。

## 基线与完整差异

真实基线/当前HEAD为`1b308e229b64fdb455021b406a01905947ecf6f4`、main，最初干净。该提交包含已接受1.4；1.5全部是未提交工作区。

- [完整源码差异](delivery-01/source.patch)：含所有跟踪修改和未跟踪新增的后端、前端、测试、浏览器脚本及人工助手；已从真实基线在临时目录实际重放。
- [全部修改/新增文件](delivery-01/files.txt)、[逐文件SHA-256/大小/状态及source_paths](delivery-01/manifest.json)：先核对每个输入原字节；manifest不哈希自身。报告/指纹与当前不一致时说明差异，不默用旧轮。
- [执行规格](../../../_bmad-output/implementation-artifacts/spec-1-5-platform-account-lookup.md)、[开发逐AC报告](../../acceptance/1.5/report.md)、[失败及重测](../../acceptance/1.5/failure-history.json)、[人工待填记录](../../acceptance/1.5/manual-acceptance.md)。旧故事材料仅按原路径引用，不递归复制。

新增主要源码：`backend/app/{api,services,data}/platform_lookup.py`、`backend/tests/test_platform_lookup.py`、`frontend/src/platform-lookup.js`、`frontend/src/views/PlatformLookupView.vue`、`frontend/tests/platform-lookup.test.js`、`scripts/{verify_lookup_runtime.py,verify_lookup_edge.mjs,lookup-edge-probe.mjs,lookup_manual.py,capture_lookup_delivery.py}`。现有工厂、App/router/styles只作必要接入。

## 重点核对

1. 服务端查询者当前资格/登录版本/head核验与取数同一只读快照；profile精确键、当前accounts邮箱、白名单与no-store；未获资格矩阵有真实正向对照，不能把被查者撤销当联系信息不可见。
2. 前端身份临时清空、核实失败/恢复、查询A/B逆序、编辑、退出/失权/卸载晚响应；共用代次与页面序号真实有效。Unicode trim按既有后端平台键，不另猜大小写/别名，不泄露草稿/原因或执行HTML。
3. 正式P08独立导航/同页状态、键盘/长资料/三窗口；原审核/本人申请/登录context回归。正常前置必须走已交付注册/申请/CLI/审核，不用fixture冒充完整流程；受控撤销只覆盖当前防线，不关闭未来1.6义务。

## 可复验命令

```powershell
uv run --frozen python -m pytest -v -s
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
uv run --frozen python scripts/verify_lookup_runtime.py --output .analysis/lookup-independent-new
```

输出用新目录保留历史。后端最终全量329项通过（本故事28项）；早轮326/专项28原件保留。前端最终136项、构建及runtime-06两模式通过；原审核及context两路径另通过。请自行验证关键结论，开发自检不是独立评审。

所有验证使用新隔离库、虚构资料、MockSMTP，不读个人instance/配置或既有凭据、不真实发信。工具随机口令仅内部临时文件/环境，不输出聊天、日志或Git。无表/迁移/锁/项目规则变化。独立结论记录在本故事新round目录；review保持，A本人检查及接受仍空，累计31点。

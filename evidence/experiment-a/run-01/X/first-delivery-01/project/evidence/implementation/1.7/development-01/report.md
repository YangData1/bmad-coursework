# X · 故事1.7首交付（开发自检）

本次交付在原P10成员管理页加入平台账号/课题组关联维护，管理者核对后修改原profile；P08继续从同一当前profile读源查找。取短写事务后核验当前管理权限、资料版本和平台键独立唯一，只保存profile字段与核对元数据，账号、申请、资格、角色及head保持。没有新增迁移或登记/任免业务。

当前状态为**开发自检完成、送首评前**：规格in-review，X内原生故事review；独立首评未执行，A人工操作和明确接受均留空，累计接受仍58点。等待协调聊天封存，本聊天不继续首评或其他故事。

## 时间、环境与输入

- 开始观测：2026-11-29 17:31:32 +08:00；个人投入/等待分钟及聊天ID缺测留空，未从墙钟差换算。
- cwd固定为`D:\CourseLabs\ExperimentA\run-01\X\project`，所有仓库读写在本X内。原始授权、暂停/澄清及规格确认见[SESSION](SESSION.md)与[需求问答](requirements-and-qa.md)。用户唯一另行指定的外部继续提示词单文件读取已逐项记录，不沿它访问其他目录。
- 基线文件声明`7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5`。未执行Git、未读取实际HEAD；独立重算111项，全部匹配CSV的`sha256`。其中7项与历史`worktree_sha256`不同，均为CSV原标注line-endings-only项目，见[比较](baseline-hash-comparison-final.csv)。不能把此结论扩大为独立验证完整提交树。
- 操作者界面核实：6.1sol / High / Full access；同一电脑、同一Codex宿主。其他不可核实设置留空。没有子agent或独立评审阶段。
- 实测Python3.14.5、SQLite3.50.4、Node24.16.0、npm11.13.0、uv0.13.9；框架/依赖实际元数据见`runtime-results/story17-runtime-20261129T181107240965/result.json`，锁文件原字节保持。未安装或升级依赖。
- 实际Edge：**158.0.4370.45**，Windows已安装Edge，独立X/runtime用户目录、自动化headless模式；1280×720、1440×900、900×720 CSS像素，devicePixelRatio=1。此为真实Edge自动检查，不等于操作者亲手验收、其他浏览器兼容认证或完整无障碍审计。
- 规划按权威索引逐一读取：PRD及三生效修订、架构AD-1—AD-7、technical-contract、verification-plan、local-runbook、DESIGN/EXPERIENCE、epics正式完整1.7、相关D决定。AGENTS/project-context等规则原字节保持，历史冻结状态不回改。

## 实际变更

新增`/api/management/members/profiles`及`/:account_id`管理列表/详情和原资料POST保存；读写均使用当前管理授权、白名单结果、no-store，POST保护CSRF并拒绝额外字段。更新条件绑定原account_id及expected_version，独立唯一冲突或中段故障回滚全部profile数据。

P10新增同页组件，显示目标账号、当前邮箱/资格/角色、保存值、资料版本及核对时刻。平台和课题组可单独或共同修改，普通保存直接提交并就近反馈；取消/离开不保存。草稿绑定操作者、目标与profile版本，未知结果先读取，不自动重放；切换目标/失权/晚响应受序号及身份代次约束。复用P08既有Python空白集合，避免JS trim误判。长页面桌面导航保持可见，按钮及字段沿正式tokens。

新增36项后端和26项前端场景，以及本组命令留证、运行链与Edge辅助器。完整改动及新增文件见`complete-diff.patch`、`code-before-after.csv`；新增二进制截图和原始日志独立保存并列入附件清单，不嵌入文本补丁，也没有递归打包历史证据。

## 已执行验证

| 项目 | 实际结果与边界 |
|---|---|
| 后端约定回归 | 491 passed，1 deselected；整份test_git_checkout.py按约定ignore。保存代码与依赖已记录，不能称全量通过 |
| 后端最终1.7集 | 36 passed，含真实前序、并发独立连接/第三连接、锁后重验、审批交错、故障/忙碌、身份保留；后两项管理对象测试在回归后补入，仅针对性重测，未声称再次跑完整493项 |
| 前端最终集 | 228 passed、0 fail、0 skipped，含本故事26项；最终两处CSS细调后另做构建及两模式实际Edge，未机械重复单元集 |
| 交付构建 | 通过；当前dist含`index-DpyPqPqU.css`及`index-CrKT1N6v.js`，哈希清单随附 |
| demo与development业务链 | 两个runtime新副本分别真实注册→登录→申请→审核→只改组/共同修改→P08→实际撤销→维护不恢复资格→重申重审；工厂重启读回一致，原虚构基线在该轮副本检查中未改 |
| 最终demo Edge | `story17-edge-demo-20261129T182122928385`，10个检查组通过；实际服务停服重启、原Cookie、深链接及资料版本保持 |
| 最终development Edge | `story17-edge-development-20261129T182205876334`，同样10组通过，Vite代理与Waitress后端均实际重启 |
| 停服 | 每轮停止本组明确PID树；最终8041/5041/5141/9241释放，具体命令/PID/退出结果在两份Edge报告和最终核对中 |

原始命令、cwd、起止观测、退出码、临时环境覆盖及原始stdout/stderr在[commands](commands)。Python测试临时目录在X/runtime；普通测试入口隔离个人配置/库及真实网络，最终后端隔离记录的阻断尝试为[]。运行沿共同lab_runtime，使用虚构私密配置与登录资料只在内存消费，不将其内容复制入交付；真实SMTP构造已由该辅助器禁止。后期命令还显式把uv/npm配置与缓存重定向到X/runtime。未把Full access宣称为操作系统强隔离，也不把工具stdout记录冒充所有底层文件访问的完整审计。

实际Edge检查操作了准备好的X/runtime虚构基线；未再次prepare。长特殊测试值最后通过真实API清理为短虚构关联，Lab_乙真实撤销后经原账号重申/重审恢复active。该库的资料版本、申请版本已因检查推进，**不声称最终虚构库字节等同初始基线**。未操作个人库、现实账号、真实邮件或AutoDL。

## 逐AC开发自检证据

权威编号对应epics正式1.7；以下是当前实体/入口可执行的断言，不替代原完整AC，不计人工接受。

| AC | 具体前置、预期与实际 | 主要证据 |
|---|---|---|
| 01 | 真实前序建立profile；一项/两项保存均更新原目标及版本/核对元数据，他人资料及其他表不变 | 后端`test_real_original_profile_save_lookup_and_identity`三分支；runtime双模式；Edge组1/3 |
| 02 | 未保存/取消/离开、pending/rejected草稿不生效；只维护profile不审批申请 | 后端`test_revoked_real_reapplication_drafts_not_shared_and_profile_change_does_not_approve`；前端取消/切目标；Edge组2 |
| 03 | 必填/精确键/原键保留/他人键冲突；长特殊字符不截断，前后端空白集合一致 | 后端invalid/input_exact_key，前端3项Unicode红绿及必填；Edge组3/4/7 |
| 04 | 新键查到原身份的当前邮箱与新组，旧键真实空；单改组不改变平台键 | 后端normal三分支，runtime双模式，Edge组3/6 |
| 05 | 匿名/未获资格/普通成员/撤销/旧登录/伪造字段拒绝，CSRF拒绝无写；锁内重验 | 后端authorization、non_operation、waiting_write；Edge组8；真实角色变更业务仍E1-R4 |
| 06 | 两独立请求连接争同目标旧版或同平台键，均一胜一409；第三连接核对完整胜者元数据；真实重审与维护遵同一版本 | 后端independent_overlapping及real_reapproval两序；最终feature日志中的连接ID/状态；Edge组5另验证真实两会话旧页 |
| 07 | active/revoked/admin/head身份、账号、资格、角色及head保留；撤销后的维护不恢复资格 | 后端normal、revoked、ordinary_admin两分支；runtime双模式。当前无servers/registrations，不预建，不把登记断言记通过 |
| 08 | 数据更新后故障/约束注入完整回滚并重测，锁忙503无写；只读不改时刻；响应丢失后GET核对且仅一次POST | 后端mid_write/busy/authorization；前端unknown/conflict/prelist；Edge组6（明确标注受控丢弃fetch响应，服务实际保存） |
| 09 | 实际Edge三个尺寸、Tab顺序、焦点2px、控件44px以上、长值完整DOM及局部查看、无脚本执行/整页横溢；无权请求无共享内容、no-store、storage为空、真实撤销旧页清内容 | 两份最终Edge报告组7/8/9及PNG；后端参数化/授权；前端身份变化/晚响应；截图已人工由助手读图核查，无A本人结果 |
| 10 | 真实API/CLI既有head及真实注册/申请/审核→更新→查询、真实撤销重申重审、两模式实际服务重启/原Cookie保持；有确实存在资料的有效正向对照 | runtime报告及两份最终Edge报告全部步骤、第三连接记录、命令原日志。现实联系/核对和真实跨组采用未发生 |

## 失败、修复及重测（原件全部保留）

1. 变更前清单首轮漏选`backend/manage.py`，命令退出1，补入明确路径后111项比较完成。第一比较针对历史worktree字段的7处差异已按CSV canonical字段独立核清；原记录不删，不计产品缺陷。
2. 后端首轮34项实际已通过，但命令辅助器中文回显触发GBK编码异常。原字节日志保留，按GB18030解码核对；后续统一UTF-8并保存元数据。产品测试成功与回显失败分别报告。
3. 前端首轮操作前context清空账号的暂态被当成换账号，丢失原目标绑定；多项失败且等待用例未结束，助手中断该轮。加非空身份判断，先22项通过；原部分输出和中断事实保留，不伪造完整首轮计数。
4. 自检补测确认JS trim与Python strip对NEL、控制空白、BOM行为不一致，3项修前均失败。导出复用P08既有platformKey并用于字段非空判断；修后前端最终228项通过。
5. 实际Edge的CDP状态描述不是固定“Switching Protocols”，第一次辅助器握手判断失败，端口已释放；改按HTTP101及accept摘要核验后通过。后来复跑旧/新平台键相同使“旧键应空”前置不成立，改每轮唯一虚构键，原失败保留。这两项是工具/前置问题。
6. 读图发现长页面导航离开视野，按正式桌面导航契约补sticky及完整视口背景，并为保存/取消保留12px间隔；最终构建后两模式完整Edge重跑通过，图片另存。

这些是开发自检及工具记录，不是独立首评问题统计；读取边界暂停仅按已澄清事实记录，不新增泄露、PC/ADR违规或用户否决计数。

## 未执行项与交接

未执行独立首评、A本人实际检查/接受、真实系统外联系或现实人员核对、真实邮件、AutoDL、真实跨组采用与外部价值验证。全系统NFR-1、NFR-2及其他浏览器/完整无障碍没有因此宣告通过。实际任命/降级/交接留E1-R4和史诗3；登记实体/三类终态及当前资料展示/归属保留按E1-R2在2.2/2.3及后续终态故事接续。当前角色变化测试为明确fixture，不能冒充真实史诗3操作。

后续先协调聊天封存，再在新聊天按相同输入与标准独立首评。本聊天不读取其他条件结果，不预填首评结论或人工接受。通过首评后，可按[人工步骤](manual-check-guide.md)逐批指导，每批最多三项。

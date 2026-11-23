# 故事1.2开发交付与逐项证据

实现就绪送review，未做新聊天独立评审，A人工检查及接受尚未执行。基线`ff10927b0a1a5063864b91fe88a4106eacad82e3`；当前为其上的未提交工作区，准确输入以[送审manifest](../../reviews/1.2/delivery-01/manifest.json)为准，不能把HEAD当成已提交实现。

## 前置、范围和实际结果

工作目录`D:\UserData\Documents\ChatGPT\软件工程项目`。完整读取根AGENTS及项目规则，按来源索引核对故事1.2全部范围/11项AC、PRD身份权限与FR-13、A/T/V/R、正式UD/UE、当前冲刺/准备/原生状态、README、1.1收口和代码、metrics协议。实际T-01已接受、1.1 done，1.2原backlog；T-02未开始，不是本故事硬前置。技能入口`.agents/skills/bmad-build/SKILL.md`，渲染一次后按当前快照执行；用户明确授权覆盖其额外审批、子agent、自审冒充独立评审、自动done/提交步骤。顺序无子agent。

新增POST`/api/auth/login`、GET`/api/auth/context`与`/api/me/account`、POST`/api/auth/logout`。标识复用注册规范键；密码按原值scrypt验证，锁外哈希/锁内重读hash及auth_version。登录清旧session；Cookie只含ID、版本、已见计数及之后取得的CSRF。只读摘要从当前数据库白名单构造，身份/资格/角色分开。退出只清当前浏览器，不改库或使所有设备失效。

P01与P05沿深蓝/蓝紫、完整文字导航与共用组件。路由、刷新、pageshow、focus/切回及操作过程核实身份；pagehide同步隐藏旧摘要，内存身份代次和操作序号防旧响应回填。结果不明核对context，无自动重放密码；普通标识保留、提交后清密码。无持久敏感浏览器存储。

无迁移/依赖变更。0001/0002、原摘要、SQL LF属性、锁文件、AGENTS/规则/批准规划不改；没有删除或操作个人数据库，没有真实SMTP。无head仍bootstrap本人范围。申请/审核/找回/换邮箱/三类后续原因提醒/T-02/1.7/2.1均未实现；共享和管理产品入口没有提前生成。

## 测试与逐AC映射

环境：Python3.14.5、SQLite3.50.4、已锁Flask/Werkzeug/Flask-WTF/Waitress/Vue/Vite/Router，稳定Edge **158.0.4370.33**。锁指纹在runtime-results及manifest。所有账号为虚构，注册使用真实API/迁移/CSRF与MockSMTP；不宣称真实收信。每项预期继承epics原文，不降低标准。

| AC | 前置、操作、预期及实际 | 直接证据 | 本轮结论/边界 |
| --- | --- | --- | --- |
| 01 双入口同一身份 | 两个经1.1 API注册的账号，分别邮箱/登录名登录；context同一ID，前后accounts整行相同，none/member未提权 | `test_dual_identifier_stable_identity_independent_sessions_and_logout`；runtime-04页面 | 适用断言通过 |
| 02 输入键/密码 | 大小写/首尾空白、域IDNA四分隔符、本地部分保留；错误空格/大小写密码拒绝；空/非法/伪造字段422 | `test_email_domain_only_normalized`、`test_login_preserves_idna_separator_fix`、`test_password_never_trimmed_or_case_folded`、`test_invalid_inputs` | 通过；保留原IDNA回归 |
| 03 错误凭据 | 未完成flow、不存在标识、错误密码、空输入均拒绝；无认证/账号创建/无权数据 | `test_unfinished_flow_unknown_identifier_and_extra_fields`及错误凭据测试，Edge错误页 | 通过 |
| 04 会话/CSRF | 旧session附测试标记，成功清除；白名单Cookie、非永久属性、新token；缺/错/旧token拒绝且会话保持 | `test_csrf_rotation_minimal_cookie_and_rejections_preserve_session` | 通过；测试未禁CSRF |
| 05 当前摘要/授权 | 篡改Cookie、错误版本、伪造role无效；本人白名单；受控none/revoked/active/admin/head当前解析及bootstrap共享/管理拒绝 | `test_cookie_tamper_version_and_forged_role`、`test_old_version_new_request_and_current_roles_from_database`、`test_scope_head_parse_and_bootstrap_boundary_using_labelled_fixture` | 当期通过；active/admin/head仅标注测试前置，非真实审核/初始化/任命 |
| 06 版本竞争 | 哈希验证后暂停；另一真实连接提交hash、version或二者推进，旧请求均LOGIN_CHANGED，新凭据可用，旧版本新请求SESSION_RESET | `test_login_password_version_race_real_independent_connection`三用例及旧版本测试；日志含具体结果 | 当期通过；非真实找回，1.9须接续联合回归 |
| 07 退出/旧响应 | 显式退出、context晚到、刷新/深链接/实际历史回退；清内容，后续401；账号不变、另一会话仍在 | 后端双入口/退出测试，前端退出晚响应测试；runtime-04真实Cookie/历史及晚响应 | 通过；不宣称撤销复制出去的签名Cookie或退出所有设备，无会话表 |
| 08 身份重核/失败 | 刷新/pageshow/切回/route先清内容；网络/数据库失败显示重试，不冒称撤销，恢复后重读 | `test_context_database_failure_not_empty_or_revoked`；前端重新核实测试；runtime-04网络失败/切回/历史 | 通过；无实时推送/关闭浏览器必清承诺 |
| 09 处理中/未知 | 防重复、密码清理、普通输入保留；登录/退出响应被模拟丢给应用后读取context；核对失败仍显示核对按钮，无自动POST | 前端6组结果不明矩阵及防重复测试；runtime-04记录各一次POST | 通过；故障为明确模拟，不冒充实际断网或代理事故 |
| 10 视觉/秘密 | Edge精确1280×720/100%、1440参考、640窄窗；登录及摘要截图、键盘、完整长邮箱、44px、导航/no-store/storage | runtime-04/waitress-edge的results及PNG；IDNA与注册回归；源代码和机械检查 | 开发自检通过；A本人操作尚未执行 |
| 11 独立会话/证据 | 两独立Flask客户端和两个独立Edge配置只见本人；一人退出另一人保持；请求拒绝/版本竞争/旧响应/环境分别留证 | 后端29项专项、前端35项、runtime-04两个独立配置，完整manifest | 开发证据通过；新评审/A接受另办 |

技术日志入口：

- [后端全量重测179 passed](development-01/backend-full-retest-01.log)：含29项登录专项及既有150项回归，无跳过。
- [前端最终35 passed](development-01/frontend-retest-02.log)：含IDNA和结果不明/身份代次矩阵，无跳过。
- [最终构建与两运行路径](runtime-04/runtime-results.json)、[Waitress Edge](runtime-04/waitress-edge/results.json)、[Vite Edge](runtime-04/vite-edge/results.json)：构建与真实进程均通过。
- [既有注册完整运行回归](registration-regression-02/runtime-results.json)：两步/错误/前导零/丢失结果核对/重启/独立读取保持，新增“发码响应在途时切回核实”也通过。其旧脚本结果中的“故事1.1未提交工作区”是原复用字段，本次真实HEAD及1.2未提交状态以本报告/manifest为准，不倒改原脚本旧结果。

## 失败、修正与保留轮次

1. `development-01/backend-auth-first.log`：28通过/1失败，测试fixture在第一次请求后注册路由，Flask拒绝；把测试路由注册移到首次请求前，`backend-auth-retest-01.log`29通过。仅夹具问题，不是网站真实故障。
2. `development-01/backend-full-first.log`：178通过/1失败，新测试误预期GET登录405；既有API兜底按原合同返回JSON404。恢复既有拒绝约定并保留POST登录成功测试，全量重测179通过；没有改生产路由迎合新测试。
3. 一次apply_patch把同一路径写成删除+新增，被工具原子拒绝且未改文件；随后改用Update成功。原命令结果保留在本聊天，属于编辑工具调用错误，不计产品缺陷或独立评审问题。

runtime-01/02/03/04及registration-regression-01/02分别保留，前三轮成功后因身份核实/界面/历史覆盖扩展而产生新轮次，不覆盖旧证据。最初两个后端专项日志的中文print受主机输出编码影响，测试名/结果可读；全量重测指定PYTHONIOENCODING=utf-8，原日志不重写。

## 未执行和后续义务

新聊天独立评审、A逐项人工操作/明确接受未执行，因此保持原生review，规格in-review，不计5点完成。请按[人工指南](manual-check-guide.md)操作并如实反馈；[新评审请求](../../reviews/1.2/new-review-request.md)可直接复制。

1.9真实找回与登录竞争/旧版本联合回归、1.8换邮箱双入口、1.6撤销、3.x真实角色/归属变化与D-056提醒、未来共享入口E1-R1—R4和完整NFR-1均待对应故事接续；NFR-2不适用本故事。未实现未来接口不能记为其权限测试通过。没有新真实发信，1.1已有真实收信证据保持，未要求重复注册。T-02及1.7/2.1仍未开始/冻结。

# 故事1.3开发交付报告

故事1.3已实现并开发自检，送`review`；规格为`in-review`。尚无本故事新聊天独立评审、A人工检查或接受，不标done、不计5点完成。T-01/1.1/1.2已接受，累计仍为18点。

实际目录 `D:\UserData\Documents\ChatGPT\软件工程项目`，main；真实基线/HEAD为 `49c0d668d1ad6ad13bc99ae3f665d8616e708598`。实现未提交。技能入口为 `.agents/skills/bmad-build/SKILL.md`；按安装技能恰好执行一次render入口，随后读取生成的原生步骤。用户要求顺序内联、无子agent及新聊天评审，未运行多agent评审层。根AGENTS和规则主文及正式故事/原契约已读，不修改规则文件。

## 修改与边界

新增0003申请/最小已核对profile结构和本人申请API。请求只写本人的唯一当前申请；身份、当前资格、版本和已核对关联在BEGIN IMMEDIATE后核验；补正/重申更新版本及提交时刻、清旧审核字段。只读GET不写业务数据。P04同页提供表单、pending、原因/补正、当前有效资格及revoked重申，P05和本人导航相接。没有自批准、审核、撤销、T-02或管理/共享功能。

复用账号当前已验证邮箱；拒绝请求体ID、邮箱、审核人、资格、角色等额外字段。平台键去首尾空白，内部字符/大小写保留；独立检查他人已核对占用，自己原关联允许，两份pending草稿不预占关联。申请不改accounts或profile，不建立服务器/登记/head对象，不发送通知邮件。

0001/0002、SQL LF属性、依赖/锁、IDNA及1.2身份核实核心保持。既有基础测试的“下一迁移探针”顺延0004、非法编号缺口顺延0005；当前schema和本人路由断言随真实交付扩展，原摘要/回滚/唯一/隔离要求保留。实际修改文件（含未跟踪新代码）和完整源码差异见[交付清单](../../reviews/1.3/delivery-01/files.txt)、[source.patch](../../reviews/1.3/delivery-01/source.patch)及[manifest](../../reviews/1.3/delivery-01/manifest.json)。

## 实际验证

| 检查 | 实际结果及证据 |
| --- | --- |
| 后端当期测试 | 42项首次通过；[原日志](development-01/backend-membership-first.log)保留，首轮输出编码不正确的中文不作额外结论；完整日志另轮UTF-8留证。 |
| 后端完整回归/干净复现 | [全套首次](development-01/backend-full-first.log)221通过；[干净目录](clean-reproduction-01/clean-pytest.log)221通过、0跳过，含真实0002升级/备份、原SQL摘要、外键/唯一/保护、CSRF、并发和故障。 |
| 前端 | [首次](development-01/frontend-first.log)63通过；自检补充恢复/换账号断言后[重测](development-01/frontend-retest-01.log)64通过、0跳过；[干净目录](clean-reproduction-01/clean-frontend-tests.log)64通过。构建成功。 |
| 1.3实际Edge | [runtime-04](runtime-04/runtime-results.json)：Waitress同源完整路径及Vite代理首次提交；Edge158.0.4370.33，1280×720/100%、1440×900及640×720；键盘、字段焦点、长文本转义/滚动、本人隐私、未知提交手动GET核对、读取失败与旧响应均通过。合法结果fixture不算实际审核/撤销。 |
| 已验收登录修复 | [auth-context-regression-02](auth-context-regression-02/waitress/result.json)及同目录vite/result.json，两路径各5个准确POST后context在途场景通过；GET重新核实、POST一次、失败可键盘恢复、密码不重放。原auth.js/api.js和原回归逻辑保持。 |
| 已验收注册 | [registration-regression-02](registration-regression-02/runtime-results.json)：真实Mock注册两账号、两步键盘/窗口/丢响应核对、Vite和重启持久/第三连接通过；IDNA单元/请求回归仍在221/64中。 |
| 干净目录安装与运行 | [clean-reproduction-01](clean-reproduction-01/runtime-results.json)：锁定uv/npm安装、221/64、构建、bootstrap开发/Waitress、重启持久、无head正常模式拒绝通过。工具当前表清单由真实SQLite读取。 |

最终基础运行补验见foundation-final-02/runtime-results.json，工具显式屏蔽本机SMTP配置并显式关闭新增只读连接；真实SMTP仍为0次。当前并发的可读原始输出另见development-01/concurrency-final.log（双首次、双补正、三类等待锁后变化共5项通过），不把其余36项筛除说成全套跳过。

Python3.14.5、SQLite3.50.4及依赖锁指纹见运行JSON/preflight；Vue/Vite/Flask等沿锁无升级。截图和测量原始值在runtime-04/waitress-edge。助手实际查看了1280px pending/补正和640px窄窗截图，长原因换行、44px输入、焦点与整页无横向溢出符合本次检查。自动Edge不冒充A亲自操作。

## 逐项AC证据及限制

| 原AC | 当期开发自检/证据 | 未执行或后续 |
| --- | --- | --- |
| 01 首次及持久 | test_first_submission_persistent_read_relogin_whitelist_and_no_grant；Edge真实首次→刷新/退出重登，保存pending/原ID/none/member/当前邮箱，profile空。 | A本人操作待执行。 |
| 02 输入及现实核对 | test_invalid_independent_backend_validation_no_write、test_long_text_case_internal_characters_and_parameterized_sql；前端validateApplication，实际空字段焦点/长文本/完整提示。 | 现实加入/归属核对不由本系统提交完成。 |
| 03 状态与资格分开 | test_legal_current_state_read_only_not_derived_from_approved的7组合；Edgeactive/revoked历史approved/none/pending/rejected；P05一致，加载失败不当未申请。 | fixture是合法隔离前置，非真实审核结果。 |
| 04 原因/补正 | test_correction_and_reapplication_preserve_stable_identity_profile_and_clear_review；真实补正POST版本3→4/清原因审核字段；故障回滚保留旧原因。 | 真实管理员拒绝→本人补正→再次审核在1.4接续。 |
| 05 原账号重申 | revoked+approved/rejected/无申请夹具，原账号/profile保持且不建登记；Edgerevoked→pending仍revoked/member。 | 1.6真实撤销→1.3重申→1.4重审；登记出现后E1-R1，不能提前通过。 |
| 06 独立平台唯一 | test_uniqueness_against_verified_profile_self_allowed_pending_not_reserved；他人已核对占用拒绝且无邮箱/组/原因；自己允许、同键两草稿允许、大小写精确。 | 1.4审核锁内重新查重必须接续，当前不批准关联。 |
| 07 本人隐私/越权 | test_privacy_other_applicant_active_member_and_csrf_old_cookie、test_forged_fields_rejected_without_write；CSRF/旧版本Cookie/他人ID路径、参数/自授拒绝，bootstrap无共享管理。Edge独立窗口正向本人原因对照。 | 管理员读取在1.4；完整NFR-1共享数据矩阵随后续入口。 |
| 08 重复/并发/旧版 | test_real_overlapping_independent_requests_only_one_current_winner两场景，真实独立客户端/连接+屏障和第三连接核对；等待BEGIN时实际TimeoutError证明未完成、随后active/admin、auth版本或profile变化导致拒绝。pending不覆盖。 | fixture状态推进不是真实审核；真实审核/补正竞争在1.4。NFR-2不适用。 |
| 09 原子/失败/不明 | 三类after-save故障注入共同回滚后重测，busy503与409分开；GET前后值保持；Edge补正已落库后模拟丢响应→按钮GET核对，POST一次。 | 注入故障不是现实故障发生，A手工异常待另指导。 |
| 10 同页/可操作性 | runtime-04三窗口测量/截图、Tab/Enter/焦点/控件、长文本转义、none导航、no-store/空持久存储、加载失败重试、退出后旧响应不回填；前端64项。 | A真实窗口/键盘操作未执行，不能替写通过。 |
| 11 独立当前验收 | 两真实Mock注册账号及更多合法fixture；临时文件库、真实迁移/CSRF/参数化SQL、请求/第三连接/浏览器/锁指纹具备。不依赖1.4/T-02即可提交读取。 | “可独立验收”不等于已经独立评审或A接受；这些均待执行。 |

完整NFR-1仍须真实共享资料及全身份/入口正向对照；本故事只验本人隐私和不获权。NFR-2不是申请竞争测试。E1-R1从2.2 AC-11、2.3 AC-05、2.4/2.5 AC-12接续，2.6—2.8补各状态/启用保持；E1-R2资料/邮箱/密码及E1-R3每个共享/登记新入口按epics指定AC，E1-R4任命/降级/交接在3.1—3.3。上述尚未引入部分单列未执行，无提前计分。

## 失败、修复与记录

1. runtime-01在工具自设“原因长度>400”的检查失败：fixture只生成约360字符。补足长原因，保留failure.json/截图/日志，runtime-02通过。此后修正当前时间前置及revocation_seq合法值，后续另轮runtime-03/04通过；没有放宽产品或测试断言。
2. registration-regression-01在旧工具写死schema=2的断言失败；当期真实schema=3。工具改为核对当前连续迁移链，registration-regression-02通过，原日志和已完成浏览器证据保留。
3. 源码自检发现读取恢复后会残留旧错误文字、以及提交核实期间切换账号后可能留下空卡片。当前load恢复清错误、换账号收口只读取新本人；新增/加强前端断言通过，之后runtime-03/04通过。没有声称这些是新聊天评审发现，也没有伪造修复前自动失败结果。
4. 派生context probe含基线虚构测试口令，仅留被忽略的.analysis本机原字节，证据保留来源/指纹/实际结果。后续工具将派生helper直接写.analysis；随机1.3口令从未写入聊天/证据/Git。个人投入/等待/准确消息数未测，分钟留空，不按墙钟推算。

当前会话ID见preflight及work-sessions.csv，同一聊天不按轮次重复计数。重要授权/普通实现与归档选择见D-141/142；没有实质业务/架构/规则修改或否决。本故事不启动下一项，不执行Git写入。

人工启动、仅本机随机登录资料及每批最多三项步骤见[manual-check-guide.md](manual-check-guide.md)，人工结果保持[未执行](manual-acceptance.md)。新聊天评审可直接复制[完整请求](../../reviews/1.3/new-review-request.md)。当期证据大小和指纹见[清单](../../reviews/1.3/delivery-01/evidence-index.md)；未创建ZIP或源码快照包，历史证据原样保留，不递归封存。

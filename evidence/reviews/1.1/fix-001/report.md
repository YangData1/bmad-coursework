# S11-REVIEW-001修复与开发复测交接

日期：2026-11-23，Asia/Shanghai。**开发修复和自检已完成，等待新评审复验；问题尚未由评审关闭。首轮始终为“需修改”，故事保持review，规格保持in-review。** 无最终人工接受、提交、推送或下一故事。

真实基线/当前HEAD：`8c3177de7754025502783871d8eae2a6eae4944c`。修复对象是该基线上的已送评审未提交工作区。修改前核对与首轮评审应用输入一致，并保存[preflight.json](preflight.json)及[修改前源码](before-sources)。首轮全部31个文件、规则/迁移/锁、无关误生成文件和本机配置/数据库仅核对不透明指纹，原内容不修改、不复制到交付。

## 已核实的边界及最小修复

来源：[首轮报告](../round-01/report.md)及其原IDNA探针、AC-1.1-04和technical-contract §2。前端预校验原来要求域内ASCII点号，导致后端已经接受的`Test@例子。中国`、`Test@例子．中国`、`Test@例子｡中国`在调用start前被错误拒绝。后端固定email-validator既有解析支持这三种IDNA等价域分隔符，域键统一为`xn--fsqu00a.xn--fiqs8s`；本地部分、大小写、点号、加号等原样保留。

**生产代码只修改一处**：`frontend/src/registration.js`的域分隔符由ASCII点号扩展为`[.\u3002\uff0e\uff61]`，加一行说明。没有改写用户邮箱或整个输入，没有将本地部分的符号转换成点号；原始地址继续交给后端统一解析。保留必填、明显结构错误、空白与CR/LF拒绝。

后端解析器、注册服务、邮件适配器和所有迁移/依赖均未修改，没有收窄支持范围、关闭校验或降低AC。前端仅预校验；非法域标签仍由后端独立返回422，不能因前端大致像邮箱而成功发码。

## 修改文件与覆盖

| 文件 | 实际变更 |
| --- | --- |
| `frontend/src/registration.js` | 一处域分隔符识别修复及注释 |
| `frontend/tests/registration.test.js` | 新增4种分隔符/原输入不变、11项明显非法输入的回归；原7项继续保留 |
| `backend/tests/test_registration_idna.py` | 新增20项：4种分隔符、本地部分原样/完整消费、等价域共用冷却和唯一性、15项非法输入直接API拒绝且无挑战/邮件 |
| 本目录verify_idna.py/mjs、run_backend.py | 仅开发验证入口；test临时库/MockSMTP/SMTP构造阻断及浏览器/第三连接证据，不向正式应用加测试API |
| 故事规格、README、报告/交接和度量CSV | 接续首轮问题、修复/重测及待复验事实；原生review状态未改，原评审和失败不覆盖 |

## 真实执行结果

| 验证 | 实际结果 | 证据 |
| --- | --- | --- |
| 修复前新增前端回归 | **3失败、19通过**；失败恰为U+3002/U+FF0E/U+FF61，原ASCII点号及非法输入对照通过 | [frontend-before-fix.log](frontend-before-fix.log)及JSON |
| 修复后前端全量 | **22通过**，0跳过 | [frontend-after-fix.log](frontend-after-fix.log) |
| 新增后端针对回归 | **20通过**；真实CSRF/临时库、未修改后端；意外真实SMTP尝试0 | [backend-idna.log](backend-idna.log) |
| 完整后端回归 | **150通过**；SMTP构造阻断，意外真实SMTP尝试0 | [backend.log](backend.log)、[backend-result.json](backend-result.json) |
| Vite构建 | 通过；依赖锁未变 | [build.log](build.log)及[runtime/build.log](runtime/build.log) |
| IDNA实际页面/API | 合法5项均原样发start、HTTP200并到第2步；其中`Test@例子。中国`继续使用模拟码注册成功；明显错误3项无start，非法标签1项发到后端后HTTP422、邮箱字段错误且未进第2步 | [idna-retest-01/idna-browser.json](idna-retest-01/idna-browser.json)、对应PNG/日志 |
| IDNA第三连接 | test模式，CSRF启用、MockSMTP、真实SMTP尝试0；5个预期flow及挑战、只消费并创建1个none/member账号，目标邮箱原样、域键IDNA统一、本地部分原样 | [idna-retest-01/result.json](idna-retest-01/result.json) |
| 既有真实进程/页面回归 | 通过：普通注册、错误码/前导零、密码清空、冷却、响应丢失后手动核对、Vite代理、Waitress同源/404/深链接、重启后2账号/2消费/2关闭保持 | [runtime/runtime-results.json](runtime/runtime-results.json)、[Edge结果](runtime/edge-results.json) |

环境：Python3.14.5、SQLite3.50.4、Node24.16.0、固定Vite8.3.8等原锁；本次未增依赖或重新安装全栈。实际Edge158.0.4370.33，无界面独立配置；IDNA页面1280×720 CSS/设备比例1，原运行回归另含1440×900及640×720。已读取IDNA第2步和后端拒绝截图，图片、网络请求和第三连接证据分别保留，截图不替代请求/落库。

本轮没有真实发信、没有查询或更改真实账号。本机配置及真实数据库仅在修复前后核对字节指纹；未输出真实字段、密码、授权码、MAC或能力。A先前真实收信/人工结果保留，本次MockSMTP不冒充新的真实IDNA投递或A人工验收。

## 验证脚本失败与重测

IDNA页面脚本第一轮已证明`Test@例子。中国`可进入第2步并注册，但后一个对照复用了刚创建的登录名`IDNA_User`，触发正常409唯一冲突而等待超时。该失败是本轮验证前置构造错误，不是再发现一个生产缺陷，也没有修改账号唯一性绕过。

失败目录[idna-after](idna-after)原样保留，含failure.json、截图/日志及[失败脚本版本](idna-after/verify-idna-failed-version.mjs)。仅改验证脚本为每例独立虚构登录名后，新目录[idna-retest-01](idna-retest-01)全部通过；不重写第一次失败，不重用其目录。

## 修复复验输入与未完成事项

- [fix-only.patch](fix-only.patch)：仅上述3个应用/测试文件相对本次修改前快照的增量；不是新的Git提交。
- [delivery/complete.patch](delivery/complete.patch)：相对真实Git基线的完整故事差异，含全部未跟踪源码/测试/证据。
- [delivery/files.txt](delivery/files.txt)、[delivery/manifest.json](delivery/manifest.json)、[delivery/review-input.zip](delivery/review-input.zip)：完整文件清单、输入指纹及封存。派生封存不循环自包含，原始评审和失败材料均在输入中。
- [finding-resolution.json](finding-resolution.json)：开发自检结果与等待新评审复验状态分开；不改首轮open记录或把开发自检当评审关闭。

接下来在新的评审复验轮核对S11-REVIEW-001及相关回归。本聊天不运行新的独立评审、不自行关闭首轮问题。保留首轮需修改、两个已发生聊天的真实会话口径；未新增PC违反/ADR冲突或done后返工，不编造个人投入/等待分钟。

原首轮列出的A精确CSS基线、第2步完整键盘/窄窗和其他未做异常人工体验仍按实际补验；本次仅修复邮箱一致性，没有代填这些结果。最终人工接受另办，故事保持review，不进入1.2/T-02，1.7/2.1继续冻结。

重跑时使用新的输出目录；本次证据不覆盖：

```powershell
npm.cmd --prefix frontend test
uv run --frozen python -m pytest backend/tests/test_registration_idna.py -v
npm.cmd --prefix frontend run build
uv run --frozen python evidence/reviews/1.1/fix-001/verify_idna.py --output .analysis/idna-recheck-new
uv run --frozen python scripts/verify_registration_runtime.py --output .analysis/registration-recheck-new
```

完整后端阻断入口run_backend.py当前输出独占backend.log，后续执行须复制到新证据目录并保留其root定位，或按入口逻辑在独立新目录运行。不能覆盖本轮日志来冒充新复验。

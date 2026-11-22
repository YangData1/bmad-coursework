# T01-REVIEW-001修复与开发复验

本次仅修复首轮P2问题。**原首轮结论仍为“需修改、首轮不通过”；本次是开发修复/复验，等待新评审和A人工验收。** 首轮report/findings/全部41个证据文件保持原样，不改其历史open/changes_requested结果；当前进展在本目录接续。T-01未验收完成，没有进入1.1/T-02/1.7/2.1或提交推送。

实际修复开始：**2026-11-22 19:57:32 +08:00**，不改原D1/开工日期。目录`D:/UserData/Documents/ChatGPT/软件工程项目`，main，Git基线/HEAD仍为`45a61b4e83479b87593f5ac55a09a184e71625b2`。源码是该基线上的未提交工作区，完整差异包含未跟踪文件。

## 核实来源与原因

完整读取根AGENTS和现行project-context、原T-01、运行/技术/验证契约、度量口径，以及首轮report、probe_review.py、targeted-results、findings和artifact-manifest。沿用本聊天已成功渲染的实际安装bmad-build及顺序流程，遵守本轮无子agent/无自动done或提交的授权边界；未另启评审工作流或修改原技能。生效规则、架构及SQL摘要约定均不变，不需要新的规则批准。

原迁移器`read_bytes()`→SHA-256→与schema_migrations严格比较本身是完整性保护。根因是仓库缺失SQL换行属性，`core.autocrlf=true`在检出时改变文件字节。重新执行的真实Git回归在修复前产生同一差异：LF摘要`fc28bbd44dded621be394b718b1003d31692d46f5bcfc387059cc77140b2c115`，CRLF摘要`65e6e90909134a66c37c05e04c9f45d8ca781d78c5f0570a08680e7b5a44867e`；只是换行就不能校验旧库。

## 最小修复与兼容边界

新增根`.gitattributes`，生效内容仅一行：

```gitattributes
/backend/migrations/*.sql text eol=lf
```

它固定编号SQL的入库规范化及工作区检出为LF，覆盖后续同目录SQL。迁移器、当前0001的所有字节、原始字节摘要算法、已保存数据库摘要和依赖锁均不变；没有新增兼容摘要分支、忽略空白/注释、更新旧摘要或删除数据库。

| 场景 | 实际处理与限制 |
| --- | --- |
| 当前已有LF SQL/数据库 | 当前0001本来是LF，本机库保存相同摘要。无需转换现有文件或库；属性加入后原摘要保持 |
| 后续正常Git add/checkout | 真正执行Git clean及checkout-index，autocrlf=true/input/false均检出相同LF字节；CRLF输入经Git入库后也是LF。属性需随源码交付 |
| 已存在的CRLF工作区 | 单纯新增属性不会即时重写它。先保存本地改动、核对原始文件与库摘要，再处理对应文件检出；本轮不批量转换、不改主项目索引 |
| 历史blob已存CRLF | 属性也不会改写旧blob；隔离实验验证需要有针对性的规范化记录才形成LF blob。当前0001尚未提交且已是LF，没有这种历史blob要改；未运行主仓库renormalize |
| 历史上用CRLF摘要初始化的库 | 单靠属性不能保证兼容这种库；本轮实际本机库及原始T-01证据使用LF，没有发现该类库，不猜测并自动改库。若后来发现，应保存原始源码/数据库后单独评估 |
| SQL真实内容变化 | 仍严格拒绝，包括追加注释；不会靠格式规范关闭或放宽完整性检查 |

边界实验见[attribute-boundaries.json](attribute-boundaries.json)。所有临时Git命令只使用隔离目录、隔离空配置或进程级`-c`，不修改本机全局Git配置，也不暂存/提交主项目。

## 实际修改清单

- `.gitattributes`：限定编号SQL为text/eol=lf，唯一运行行为修复。
- `backend/tests/test_git_checkout.py`：6项真实Git回归（含3个autocrlf参数），从真实索引检出SQL，使用原有文件库检验/启动/升级及故意改动拒绝；不用手写替换换行来冒充检出。
- `scripts/verify_runtime.py`：干净复制材料新增`.gitattributes`，使新回归在干净目录读取同一项目属性。
- `scripts/capture_review.py`：完整差异纳入`.gitattributes`；本轮没有运行其默认覆盖旧快照的入口，修复快照另存。
- README：说明属性的适用范围/历史边界与复验命令。
- T-01规格/准备跟踪、decision-log D-129、issues/work-sessions/worklog及handoff：记录本次修复与待新评审状态，保持原首轮结果和准备任务口径。
- 本目录：新建修复前/后日志、原库与属性实验结果、输入指纹、修复增量/完整差异及保护核对；原round-01和原验收证据未覆盖。

## 失败、修复与重测结果

| 步骤 | 实际结果 | 新证据 |
| --- | --- | --- |
| 修复前新增真实Git回归 | **2 failed / 3 passed，pytest退出1**；autocrlf=true检出CRLF，和原库LF摘要冲突。这是保留的失败，不计作通过 | [before-fix-regression.log](before-fix-regression.log) |
| 添加SQL属性后，Git/迁移相关集 | **15 passed，退出0**；包括旧库跨检出、未保护负向对照、CRLF输入、后续0002探针升级/备份以及原迁移回滚/校验 | [after-fix-migration-regression.log](after-fix-migration-regression.log) |
| 后端完整相关回归 | **38 passed，退出0**，原32项及新增6项；CSRF/隔离/正常模式保护均仍通过 | [backend-regression.log](backend-regression.log) |
| 新干净目录安装/构建/测试/进程 | 锁定uv/npm安装、Vue构建、**38后端/4前端**，Flask/Vite Cookie/CSRF代理、Waitress页面/资源/错误/重启验证均通过；脚本退出0 | [clean-runtime结果](clean-runtime/runtime-results.json)、同目录安装/build/pytest/前端/进程日志 |
| 原有本机数据库实际启动 | 原库init-db退出0、本次迁移0；Waitress bootstrap真实页面/API 200；用真实Git检出SQL的应用工厂访问同一个原库也退出0 | [existing-database-results.json](existing-database-results.json)及相邻命令日志 |
| 原库面对真实SQL修改 | 只修改隔离检出目录SQL；应用启动退出1，validate和upgrade都拒绝；本机数据库文件字节保持不变 | [existing-db-tamper-results.json](existing-db-tamper-results.json)、[拒绝日志](existing-db-tampered-script-startup.log) |

原有本机数据库修复前/后SHA-256均为`f1e90bf07b077c5388594cc9e421ed076e1c10bfcf8a9cec5d6d909065f275d4`。原schema_migrations行、applied_at和user_version=1保持。没有删除数据库或写入摘要；原0001摘要仍为上面的LF值。

本轮未重新做Edge视觉/人工操作（没有前端UI变化），未以原Edge结果冒称本次运行；新的干净复现仍实际构建和运行了Vue/Waitress。真实SMTP仍未配置/未发信，test继续MockSMTP。无head正常模式拒绝保持，不为本轮核验创建管理员。

## 复验入口与下次评审范围

在项目根执行以下命令，保持现有个人配置/数据库；测试只使用临时Git仓库和数据库：

```powershell
uv run --frozen python -m pytest backend/tests/test_git_checkout.py backend/tests/test_migrations.py -v -s
uv run --frozen python -m pytest -v
git check-attr text eol -- backend/migrations/0001_schema_metadata.sql
```

原库本机操作：`uv run --frozen python backend/manage.py serve --mode bootstrap`，打开http://127.0.0.1:8000/；本轮验证进程已经停止。仍应看到运行准备/应用已连接/初始化模式/邮件未配置。正常demo无head拒绝是保留的合同。

需要新干净复现时使用**新的输出目录**：

```powershell
uv run --frozen python scripts/verify_runtime.py --clean --output .analysis/t01-fix-next-check
```

新评审首先从根AGENTS加载完整现行规则，读取原T-01/架构和**原round-01报告+本次fix-001**；基线完整SHA如上。`fix-only.patch`仅本次修复相对开工工作区的增量；完整T-01未提交差异在项目`.analysis/t01-fix-001-review/complete.patch`，其文件指纹/排除范围见本目录`delivery-manifest.json`。包含全部新文件，不能只读普通git diff或把旧HEAD当当前实现。

修复前已读取原交付manifest并另存before-manifest/before-complete；10个修复前文本已在before-sources保存并逐字节匹配preflight指纹，其中4个在新证据目录按本轮改动反向重建、6个直接复制，方法见before-sources-verification.json，不冒称全部为改动前原始归档。首轮41文件、旧验收证据、无关误生成日志、规则/故事源文件、主仓库索引与SQL/本机库保护检查另见final-checks.json。

本次问题只沿同一ID T01-REVIEW-001记录；不重复增加规则事件、不计作人工否决或done后返工，不增加故事点。新评审是否关闭本项、A实际操作及是否接受均待真实发生，本轮不填通过或done。

# INT-R1-F01 修复与开发自检交付

**外部integration/project修复已完成，开发自检通过；待另行独立复验。** 原整合首评“需修改”和INT-R1-F01 open原件不改。本聊天参与了修复，不能把随后自检称为独立复验或独立关闭。

## 授权与实际工作区

A于本聊天明确授权“继续按已准备方案修复INT-R1-F01，仅修改外部integration/project并自检，暂不应用主项目”。实际目标为 `D:\CourseLabs\ExperimentA\run-01\integration\project`，首次该目标工具时钟观测 `2026-11-30T12:28:06.1077216+08:00`。方案依据为本聊天已形成的F01修复建议及当前授权；没有另从外部寻找方案/材料。根AGENTS和规则主文已完整读取，并核对故事1.7、PC-08、技术契约§3.2及旧页/失败/版本边界；原202标准保持。

所有修改都在本外部project。首评目录 `integration-review/project` 仅作为既有只读发现/原反例及冻结指纹来源，没有写入。没有访问主项目、coordinator、原外部X/Y或已披露错误baseline/code目录；没有读取旧runtime的数据库/登录/配置/收件箱或复用旧环境。

## 产品修改

1. `frontend/src/member-profile.js:72`：选择目标先保存原操作者和所选ID，置busy后调用auth.check。共用auth清除旧身份时立即触发既有敏感内容清理；网络失败、密码重置、资格/角色失权、换账号或新的挂起打断时，不进入资料GET。核实成功后重新读取已核对列表，再读取原所选账号的当前profile并绑定版本，保留目标序列/晚响应防护。
2. `frontend/tests/member-profile-preflight.test.js`：新增8项行为回归，覆盖context先行/等待隐藏、网络失败、重置、撤销、降级、换账号、挂起以及同款页面watcher不产生重复资料读取。没有新增产品接口或身份规则。
3. `frontend/tests/member-profile.test.js`：原晚成功/晚失败、身份变化/换账号/销毁用例增加“目标GET确已在途”的同步等待；原全部终态/不回填断言保持，没有用等待时长或削弱断言掩盖问题。

产品及测试共 **3个路径变化**，其中新增1个测试文件。没有改后端、CSRF、共用auth/API、路由、样式、迁移、锁或批准标准。`INTEGRATION-STATUS.md`另追加准确的修复阶段接续，旧时点内容保持；不改故事review、接受或点数。

完整修复差异见fix-only.patch、changed-files.json。完整修后134项源码/测试/必要配置见product-snapshot/及product-manifest.json；全部与实际测试运行根逐字节一致。该134项集合是原133项产品加1项测试，不是原送审清单的悄悄改写。

## 修前失败和修后实际验证

| 项目 | 结果与证据 |
| --- | --- |
| 修前反例 | 新8项全部失败，真实观察到先发资料GET而非context；regression-red.log完整保留 |
| 修后相关测试 | 34 passed，含8项新回归和原26项资料前端回归；regression-green.log |
| 修后前端完整集合 | **292 passed，0 failed/skip**；最终LF文件状态重跑结果为frontend-tests-final.log；较早同样292通过日志保留 |
| 原锁环境与构建 | 只在新runtime/int-r1-f01-selfcheck-01按原锁安装37项npm包及19项Python包，新.venv/缓存/空npm配置；Vite8.3.8构建通过，3项产物摘要见build-manifest.json |
| demo实际Edge专项 | Edg/158.0.4370.45、1280×720/100%，6项专项通过；真实等待context期间管理内容隐藏且没有资料GET、正常核实后列表/目标正确、网络失败不误报撤销且可重试、独立会话真实Mock找回后旧页只发context401并回P01提醒 |
| development实际Edge专项 | 相同6项通过，经Waitress5041+Vite5141；原触发场景中context拒绝等待期间旧列表/目标均已清，没有资料GET |
| 两模式正常回归 | 每模式12个资料/整合步骤及清单24项、重启4项检查通过：原保存/查找、取消/离开、唯一/旧版、未知响应只GET核对不重放、长文本/Tab/焦点/尺寸、隐私矩阵、真实撤销/重申重审、资料和清单进程重启保持 |
| 最终清理 | 本轮服务和专用Edge均由owned清单停止；8041/5041/5141/9241全空闲，未结束未知进程 |

新虚构运行根只按133项产品白名单、1项新测试及已审阅纯运行工具装配，未递归复制任何旧环境/库。原prepare没有重跑或覆盖；新prepare只执行一次，后续专项从本轮新虚构基线另建demo/development数据库，MockSMTP全部使用example.org。随机秘密/验证码/新登录资料留新runtime，不归档公共证据。

专项context延迟由当前测试页面的fetch包装受控持有真实200/401响应；网络失败为受控TypeError；真实密码重置使用另一隔离浏览器上下文及原找回API/新Mock收件箱完成。正常路径实际请求顺序为context→已核对列表→所选目标GET，资料列表/目标各一次；失效后路由守卫可能再次核实context，但始终没有资料GET。不是伪造开发JSON结果。专项新结果见runtime-public/f01-edge-demo/result.json和f01-edge-development/result.json；人工读图检查了核实等待及核实失败截图。

## 结果范围和剩余工作

本次只改前端，**没有重跑完整后端541项或迁移矩阵**；后端、迁移与锁原字节相同，不把首评541通过冒称本轮结果，也不把本轮前端292与重复34项相加。实际后端仍在两模式Edge/API链中运行。真实SMTP/AutoDL、现实参与、个人配置/凭据/库、其他故事、Git暂存提交推送均未执行。

保护结束核对：本外部202标准和原delivery-01共374项原字节不变；首评候选880项和REVIEW-INPUTS自身摘要不变；首轮封存的137项输出逐项复核不变。记录见protected-before.json、protected-after.json。两故事仍review/未人工接受/58点、7天观察未开始；原X/Y各轮历史/累计PC2保持，不重复新增同根因产品事件，不更新原发现为closed，不应用主项目。

Full access不是强隔离；本轮通过显式cwd/路径白名单、独立新运行根、收集配置清理、MockSMTP、专用Edge与进程清理约束操作，不宣称操作系统级隔离。系统Python和Edge仅作为已安装执行工具使用。精确聊天ID、个人投入和等待分钟缺测留空，不按工具时钟推算。

## 交接

- report.md、validation-summary.json、failure-and-retest.json：本轮实际结果及未执行边界。
- fix-only.patch、changed-files/、changed-files.json：3路径修复；before/保留原2文件。
- product-snapshot/、product-manifest.json：完整134项修后候选，标准仍使用原202项。
- commands.jsonl、run.py、各.log、f01_edge.py/f01_server.py与runtime-public/：可复现工具和本轮新脱敏证据。
- protected-before/after.json、session.json、build-manifest.json及output-manifest.json/sha256：输入保护、来源、版本及输出封存。
- recheck-request.md：交给未参与本轮修复的独立复验上下文使用；本轮不自行开新聊天或执行独立复验。

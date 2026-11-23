"""保存本轮评审记录；仅修改评审文档及过程CSV，不修改产品/测试/已交付证据。"""
import csv
from datetime import datetime, timezone, timedelta
import hashlib
import importlib.metadata
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import sqlite3

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
PREFIX = OUT.relative_to(ROOT).as_posix()
now = datetime.now(timezone(timedelta(hours=8))).isoformat()
audit = json.loads((OUT / 'input-audit.json').read_text(encoding='utf-8'))
manifest_path = ROOT / 'evidence/reviews/1.4/delivery-01/manifest.json'
original = json.loads(manifest_path.read_text(encoding='utf-8'))
assert audit['head'] == '289a9a443a31e95a308a2eacaad70b3f2e02b939'
assert not audit['extra_paths'] and all(e['matches'] for e in audit['checks'])

def write_json(name, data):
    path = OUT / name
    assert not path.exists(), name
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

def observed(name):
    return datetime.fromtimestamp((OUT / name).stat().st_mtime, timezone(timedelta(hours=8))).isoformat()

findings = [
    dict(id='S14-REVIEW-001', priority=2, verdict='medium', bucket='patch', status='open', type='product',
         source=['edge-case-hunter', 'verification-gap', 'acceptance-auditor'],
         title='确定拒绝后核对同一申请会丢失已填写原因',
         location=dict(file='frontend/src/membership-review.js', start=85, end=87),
         related_locations=['frontend/src/membership-review.js:23-28', 'frontend/src/membership-review.js:115-117', 'frontend/src/views/ManagementMembersView.vue:49-66', 'frontend/tests/membership-review.test.js:48-56'],
         requirements=['AC-1.4-09', 'EXPERIENCE Component/State Patterns：字段错误保留普通输入', 'verification-plan §4 共用异常/可操作性'],
         pc=['PC-13'], adr=[],
         trigger='合法head对pending申请选择未通过并填写原因；独立连接持写锁超过5秒，真实审核返回503 DATABASE_BUSY；释放锁后点击核对目标当前申请、资格和资料。',
         actual='错误分支把target置空，表单消失；retry调用真实auth.check，身份清空触发同步watch→conceal→clearDraft；同一head和同一pending版本核对成功后，选择和原因都已清空。再次选择未通过，textarea实际值为空。',
         impact='短暂数据库繁忙使管理员丢失已撰写原因并必须重填，普通错误恢复不符合保留输入的批准UX。没有越权或错误落库；本轮第三连接确认全库业务状态保持。',
         evidence=['edge-probes-04/result.json', 'edge-probes-04/busy-error-hides-input.png', 'edge-probes-04/retry-loses-reason.png', 'edge-probes-04/database-check.json', 'frontend-counterexample-02.json'],
         recommendation='为确定拒绝保留本次普通草稿；在当前有权的同一目标重新读取后继续纠错，或在本次合法错误恢复中避免再次无条件清草稿。换账号、失权、真实身份暂停、目标切换和旧响应仍须清理，不能自动重放POST。用真实createAuth和同步watch覆盖拒绝→retry→原因仍可编辑。',
         discovered_at=observed('frontend-counterexample-02.json')),
    dict(id='S14-REVIEW-002', priority=3, verdict='low', bucket='patch', status='open', type='product',
         source=['edge-case-hunter', 'verification-gap'],
         title='身份核实的临时空账号触发未捕获Promise异常',
         location=dict(file='frontend/src/membership-review.js', start=76, end=78),
         related_locations=['frontend/src/membership-review.js:20-21', 'frontend/src/views/ManagementMembersView.vue:11-14', 'frontend/src/auth.js:19-26'],
         requirements=['管理页身份暂停与恢复的异常边界'], pc=[], adr=[],
         trigger='已登录管理者在P10非提交中重新核实身份，例如点击核对最新列表或错误恢复。readContext先把account清为null，status和旧management权限尚未清除，同步watch立即调用load。',
         actual='allowed(undefined)把account?.account_id的undefined与传入undefined判为相等，放过空账号；下一行读取auth.state.account.account_id，产生未捕获TypeError。真实Edge unhandledrejection和真实响应式模型均捕获同一异常。',
         impact='普通核实路径产生未处理的前端异常。后续状态更新在本轮仍恢复了页面，未观察到持续卡死或数据泄露，因此按P3记录，不把Node进程默认退出夸大为浏览器崩溃。',
         evidence=['frontend-counterexample.log', 'frontend-counterexample-02.json', 'edge-probes-04/result.json'],
         recommendation='load/allowed在使用账号前明确要求非空账号及有效owner；同步监听在身份不完整时不进入管理加载。补一次非busy核实的真实清空顺序断言，验证没有unhandledrejection。',
         discovered_at=observed('frontend-counterexample.log')),
    dict(id='S14-REVIEW-003', priority=3, verdict='low', bucket='patch', status='open', type='product',
         source=['blind-hunter', 'acceptance-auditor'],
         title='成员管理页未保留管理导航的当前位置标识',
         location=dict(file='frontend/src/App.vue', start=58, end=58),
         related_locations=['frontend/src/router.js:19-20'],
         requirements=['AC-1.4-11', 'DESIGN Components/navigation', 'EXPERIENCE Component Patterns/navigation'],
         pc=['PC-14'], adr=[],
         trigger='合法管理者从P09进入P10 /management/members。',
         actual='管理链接仅依赖RouterLink的active-class；P09/P10是两个平级路由记录，P10不匹配/management，导致aside a.selected为空。P09正向对照为管理选中。',
         impact='日常审核页没有左导航的当前位置高亮，不符合批准导航规则。页面标题和返回管理链接仍可用；不涉及访问控制或错误审核。',
         evidence=['edge-probes-04/result.json', 'edge-probes-04/navigation-no-selected-parent.png'],
         recommendation='让管理分类路由显式归属管理导航，或根据当前管理路由标记该入口选中；保留原P09→P10同页对象处理层级。验证P09与P10都有管理选中标识。',
         discovered_at=observed('edge-probes-04/result.json')),
]
write_json('findings.json', dict(review_id='S14-ROUND-01', result='需修改', findings=findings,
    product_findings=3, p2=1, p3=2, fixed=0, rejected=[], decision_needed=[],
    independent_chat=True, sequential_single_reviewer=True, parallel_agents=0,
    note='四个技能视角由本新聊天顺序执行；不是四位独立审查者。缺陷与其验证缺口合并，不重复计数。'))

tooling = [
 dict(id='S14-ROUND01-TOOL-001', kind='探针组装错误', original='edge-probes-01/edge.log', actual='复用helper已有spawn导入，附加脚本重复声明；未进入浏览器业务。', resolution='移除重复导入，新目录重跑，产品未改。'),
 dict(id='S14-ROUND01-TOOL-002', kind='探针选择器错误', original='edge-probes-02/edge.log', actual='按完整textContent精确匹配成员管理卡片，遗漏卡片附带说明；停在P09。', resolution='改用实际href定位并用键盘Enter进入；新目录重跑。'),
 dict(id='S14-ROUND01-TOOL-003', kind='探针等待断言错误', original='edge-probes-03/edge.log', actual='真实数据库忙文案为数据库忙，探针误等繁忙，故超时；不算产品超时。', resolution='根据已读响应检查实际code/文案，新目录edge-probes-04完成反例和落库核对。'),
]
write_json('tooling-history.json', dict(recorded_at=now, events=tooling,
    product_exception=dict(original='frontend-counterexample.log', actual='首版Node探针被产品未捕获空账号异常终止；不是探针语法问题。', resolution='第二版只在评审监听中收集异常以继续观察页面状态；真实Edge再次确认，产品未修复。', finding='S14-REVIEW-002'),
    console_encoding='最初runtime-01.log的中文标准输出受终端编码影响；退出0且UTF-8 results.json/子日志完整。后续明确PYTHONIOENCODING=utf-8。',
    path_observation='用户交接的delivery-01为相对标签，根下不存在；实际目录evidence/reviews/1.4/delivery-01已找到并逐项核验，不记产品问题。'))

input_paths = ['AGENTS.md', '_bmad-output/project-context.md', '_bmad-output/planning-artifacts/epics.md',
 '_bmad-output/implementation-artifacts/spec-1-4-membership-review.md',
 '_bmad-output/implementation-artifacts/sprint-plan.md', '_bmad-output/implementation-artifacts/preparation-tasks.md',
 '_bmad-output/implementation-artifacts/sprint-status.yaml', 'README.md', 'evidence/metrics-protocol.md']
input_paths += [p.relative_to(ROOT).as_posix() for p in (ROOT / '_bmad-output/planning-artifacts/prds/prd-软件工程项目-2026-11-20').glob('*.md') if p.name in ['prd.md','amendment-2026-11-21-reapplication.md','amendment-2026-11-21-verification-resend.md']]
input_paths += ['_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/' + n for n in ['ARCHITECTURE-SPINE.md','technical-contract.md','verification-plan.md','local-runbook.md']]
input_paths += ['_bmad-output/planning-artifacts/ux-designs/ux-软件工程项目-2026-11-21/' + n for n in ['DESIGN.md','EXPERIENCE.md']]
input_paths += ['evidence/acceptance/' + n + '/closeout.md' for n in ['T-01','T-02','1.1','1.2','1.3']]
def fingerprint(path):
    body = (ROOT / path).read_bytes()
    return dict(path=path, bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
write_json('contract-inputs.json', dict(recorded_at=now, files=[fingerprint(p) for p in input_paths],
    story_scope='epics 1.4全部11AC、1.3全部AC、E1-R1—R4；原正式规划历史未执行文字以当前接受收口/跟踪接续。',
    acceptance_evidence='T-01/T-02与1.1—1.3接受收口；未更改这些历史记录。'))

versions = dict(python=sys.version, sqlite=sqlite3.sqlite_version,
    packages={n:importlib.metadata.version(n) for n in ['Flask','Werkzeug','Flask-WTF','waitress','pytest']})
for name, command in [('node',['node','--version']),('npm',['npm.cmd','--version']),('uv',['uv','--version'])]:
    versions[name] = subprocess.check_output(command,cwd=ROOT,text=True,encoding='utf-8').strip()
versions['edge'] = json.loads((OUT/'edge-probes-04/result.json').read_text(encoding='utf-8'))['version']
write_json('environment.json',versions)

protected = ['AGENTS.md','_bmad-output/project-context.md','.gitattributes','uv.lock','frontend/package-lock.json']
protected += [p.relative_to(ROOT).as_posix() for p in (ROOT/'backend/migrations').glob('*') if p.is_file()]
protected_checks = []
for path in protected:
    base = subprocess.check_output(['git','show',audit['head']+':'+path],cwd=ROOT)
    body = (ROOT/path).read_bytes()
    protected_checks.append(dict(**fingerprint(path),baseline_raw_sha256=hashlib.sha256(base).hexdigest(),matches_git_bytes=base==body,sql_lf_only=(b'\r' not in body) if path.endswith('.sql') else None))
write_json('protected-inputs.json', dict(recorded_at=now, checks=protected_checks,
    all_match=all(c['matches_git_bytes'] for c in protected_checks)))

report = '''# 故事1.4首轮新聊天独立评审

**结论：需修改。确认3项产品问题（P2一项、P3两项），全部open，修复0项。** 本轮只评审及记录；规格保持in-review、原生1.4保持review，人工检查及最终接受留空，不计1.4的8点，累计已验收23点。未开始其他故事。

评审聊天：`{thread}`，与开发聊天`01a207e5-2cca-73b0-9e91-5d0e1678f49d`不同。首次可靠落盘观测`{start}`；结束记录观测`{end}`（Asia/Shanghai，非个人工时或用户点击时刻）。顺序执行，无子agent。

## 输入与方法

真实HEAD/基线均为`289a9a443a31e95a308a2eacaad70b3f2e02b939`，main，**1.4是未提交工作区，HEAD不含本次实现**。初始暂存区为空。[input-audit.json](input-audit.json)记录完整Git状态/聊天ID；实际交付目录为`../delivery-01/`，原manifest SHA-256为`390c1e008d664b863d2991e84d35cfa91b5081a78b130bbe681e603026c86458`。271项输入/派生文件的原字节大小和SHA-256全部匹配；没有额外/缺失修改。24条源码路径的1674行完整source.patch已从真实Git基线在临时目录应用，逐文件与当前源码一致（重放比较明确允许CRLF/LF，原字节检查另行执行）。未用仅git diff的已跟踪子集评审。

已读根AGENTS及规则主文、执行规格、epics 1.4全部11AC/1.3接续/E1-R1—R4、最新PRD与适用修订、spine/technical-contract/verification-plan/local-runbook、DESIGN/EXPERIENCE、README、冲刺/准备/status、T-01/T-02及1.1—1.3接受收口、metrics-protocol；契约指纹见[contract-inputs.json](contract-inputs.json)。原规则的早期“不开始1.4”等为历史阶段文字，本次明确委托与当前跟踪为实际范围依据，未改规则。

使用已安装`.agents/skills/bmad-code-review/SKILL.md`，执行customization/config解析、上下文收集、边界/验证/验收核对、分流和记录。按本次明确要求覆盖技能默认并行子agent、数量下限、重复确认、自动修复/状态变更及下一故事。四个视角由同一个新聊天顺序执行，不能冒称四个独立审查者；未为数量凑问题。已读step-01—04，on_complete为空。

## 已证实的产品问题

### S14-REVIEW-001 · P2 · 确定拒绝后核对会丢失已填写原因

- **来源：** AC-1.4-09；EXPERIENCE的表单/错误状态要求保留普通输入；verification-plan §4。关联PC-13。
- **位置：** `frontend/src/membership-review.js:85-87`（retry），`:23-28`（conceal/clearDraft），`:115-117`（确定错误清target）；管理页由target控制表单。
- **触发与实际：** 正常原API/真实CLI产生head与pending目标，选择未通过、填写原因；另一个真实SQLite连接持BEGIN IMMEDIATE超过5秒，审核真实返回503 DATABASE_BUSY。错误时表单消失；释放锁后点“核对目标当前申请、资格和资料”，同一head和同一pending目标恢复，但选择已空。再次选择未通过，textarea值为空。只有一次POST，第三连接证明业务数据完整保持。
- **证据：** [真实Edge/HTTP结果](edge-probes-04/result.json)、[错误截图](edge-probes-04/busy-error-hides-input.png)、[重核后空原因](edge-probes-04/retry-loses-reason.png)、[数据库前后对照](edge-probes-04/database-check.json)；[真实createAuth模型反例](frontend-counterexample-02.json)另覆盖BUSY/CSRF_INVALID/VALIDATION_ERROR确定拒绝，后两项是模型层模拟错误，不冒充实际HTTP错误。
- **影响及建议：** 短暂数据库忙使管理员丢失撰写内容，恢复后必须重填。为本次确定拒绝保留普通草稿，在当前有权的同一目标重新读取后继续纠错；换账号、失权、真正暂停/目标切换及旧响应仍清理，不自动重放。可在当前合法错误路径先重新读目标，避免无条件再次清草稿。
- **为何旧验证没拦住：** `frontend/tests/membership-review.test.js:48-56`使用不改变身份的check桩，只检查错误后、retry前的原因仍在；retry后仅检查pending，没有断言原因。生产使用真实createAuth及flush:sync监听，路径不同。验证缺口并入同一缺陷，不另计。

### S14-REVIEW-002 · P3 · 身份核实时空账号触发未捕获异常

- **位置/来源：** `frontend/src/membership-review.js:76-78`及`:20-21`，管理页`:11-14`同步监听，auth.js`:19-26`真实清空顺序；管理身份暂停与恢复的异常边界。
- **触发：** P10非提交中核对身份；clear先置account=null，此瞬间status仍authenticated、permissions.management仍true。watch进入load，allowed(undefined)因undefined===undefined放行，下一行解引用null。
- **证据/影响：** [首个模型原失败](frontend-counterexample.log)、[继续收集异常后的反例](frontend-counterexample-02.json)、[真实Edge unhandledrejection](edge-probes-04/result.json)。普通核实产生TypeError；本轮后续状态仍能恢复，未观察到持续卡死、浏览器崩溃或泄露，按P3记录，不自动计PC/ADR事件。
- **建议：** load/allowed使用账号前明确要求非空账号与有效owner；在身份尚不完整时不加载。覆盖非busy的真实清空顺序，并断言无未处理Promise异常。

### S14-REVIEW-003 · P3 · P10缺少管理导航选中标识

- **来源/位置：** AC-1.4-11、DESIGN/EXPERIENCE navigation；`frontend/src/App.vue:58`及平级`router.js:19-20`。关联PC-14。
- **触发/证据：** 正常P09→P10，P09的`aside a.selected`为管理，P10为空；[对照数据](edge-probes-04/result.json)、[截图](edge-probes-04/navigation-no-selected-parent.png)。两个平级路由使RouterLink只在P09匹配，子分类页没有当前位置标识。
- **影响/建议：** 日常审核页失去导航定位。标题/返回链接仍可用，不影响服务端授权。将管理分类路由归属到管理入口，或按当前管理路由标记选中，维持已批准层级。

三项均为可明确修复的action item，无需新业务决定；本轮按委托不修复、不关闭，不将patch分流理解为已打补丁。结构化字段、位置和证据见[findings.json](findings.json)。

## 独立执行结果与AC核对

| 独立执行 | 实际结果 | 证据 |
| --- | --- | --- |
| `uv run --frozen python -m pytest -v -s` | 301通过，0失败；真实迁移/CSRF/文件库；含3组双连接审核、真实补正/旧审两序、5类等待变化、4个写后故障、BUSY与第三连接 | [backend.log](backend.log) |
| `npm.cmd --prefix frontend test` | 91通过，0失败/跳过；不能覆盖本轮新增反例 | [frontend.log](frontend.log) |
| `npm.cmd --prefix frontend run build` | 成功 | [build.log](build.log) |
| `verify_review_runtime.py --output …/runtime-01` | 正常demo及development/Vite均通过；每模式5账号由真实注册/验证/登录/申请API准备→停止bootstrap→真实交互CLI→实际Edge通过/拒绝/本人结果/补正重审→重启保持 | [runtime结果](runtime-01/results.json)、[demo Edge](runtime-01/demo/edge/results.json)、[Vite Edge](runtime-01/development/edge/results.json) |
| `verify_idna_regression.py --output …/idna-01` | 7组合法IDNA页面完成注册，6类前端及3类后端非法拒绝，第三连接消费关闭 | [idna结果](idna-01/result.json) |
| `verify_auth_context_return.py --output …/auth-context-01` | Waitress/Vite各5时序通过：成功、未知登录/退出、补核失败及再次挂起；每次POST只一次 | [Waitress](auth-context-01/waitress/result.json)、[Vite](auth-context-01/vite/result.json) |
| 本轮新模型/Edge调查 | 成功复现上述缺陷，**不是产品通过**；真实503数据不变、原有权身份保持，导航对照和未处理异常已取证 | [模型](frontend-counterexample-02.json)、[Edge](edge-probes-04/result.json) |

实际Python3.14.5、SQLite3.50.4、Node24.16.0、npm11.13.0、uv0.13.9及锁定包/Edge158.0.4370.33见[environment.json](environment.json)。Edge自动无界面、1280×720/100%、1440×720及640×720有实际测量/键盘操作；不是A本人验收。

| AC | 本轮判断与范围 |
| --- | --- |
| 01 | P09→P10、当前目标/邮箱/版本、读失败非空列表符合；导航选中问题另见003 |
| 02 | 锁后授权/前置，通过同事务profile+active/member+approved，审核元数据及原ID/邮箱/hash/auth_version/head保持；本人原会话P04/P05真实更新 |
| 03 | 空白原因422无写入，真实拒绝/本人私有原因/补正；原profile保持，其他人管理请求无详情 |
| 04 | 受控revoked前置后真实重申/审核，通过仅member、拒绝仍revoked；撤销本身与登记保持待后续 |
| 05 | 锁内platform_key重验和独立唯一；自己原关联允许、草稿不预占；两申请同键并发一胜者、等待占用后拒绝 |
| 06 | 同只读快照授权查询、BEGIN IMMEDIATE后重验会话/资格/管理身份；匿名/申请人/普通成员/失效Cookie/CSRF拒绝零详情；等待失权正确拒绝 |
| 07 | 同目标相反决定最多一者提交、真实补正和旧审两序、历史approved不能重置active管理员；第三连接核对；前端002为新增异常 |
| 08 | 数据层不commit，最外层显式一次SQL提交或完整回滚；三对象写后故障与拒绝写后故障快照保持，busy503/409/401或403/422区分 |
| 09 | 未完全满足：001确定失败后输入恢复不符合；未知提交一次POST→GET核对当前申请/资格/profile、不据现状宣称本次一定成功、失权/晚响应防线符合现有验证 |
| 10 | 两模式真实1.1/1.2/1.3前置+T-02 CLI→审核→本人结果→拒绝补正重审；无approved/rejected fixture替代正常闭环 |
| 11 | 大部分视觉/键盘/长文本/重启/缓存符合；003导航不符合，002普通核实产生未处理异常；A本人检查/接受未执行 |

1.3接续的AC03/04真实结果/拒绝补正、AC06审核再查平台、AC08补正/旧审核竞争、AC11真实跨角色链路及旧pending提示清理已实际执行。三个开发修复（核实误丢目标、提醒跳转重入、Tab越窗）在本轮两模式旧触发通过；它们保持开发自检事件，新增问题不冒称旧修复已经独立全系统验收。

## 原失败、边界和未执行项

开发原`failure-history.json`、runtime01—06/截图及self-check仍在原路径、原字节不变；本轮不覆盖、不将开发通过当独立通过。新调查的原失败与修正另见[tooling-history.json](tooling-history.json)：三个探针工具错误分别是重复导入、卡片选择器、等待文案错误；模型首版终止则是已证实的产品空账号异常，后在浏览器复现。各轮新目录保留，未因修探针改变产品。原runtime/IDNA脚本输出的`independent_review:false`是复用工具的固定标签；本轮实际独立性由本报告/聊天ID/新路径/指纹证明，未改旧工具结果字段。

所有新运行仅使用临时库/.analysis副本、MockSMTP与虚构账号。真实SMTP尝试0；个人instance配置/数据库未读取、未初始化/升级/写入，本轮也未因其仅迁移1/2的开发观测进行任何修补。随机口令仅在忽略的临时私有文件/子进程内存，不收录到证据。普通admin、降级、撤销/auth_version变化均明确受控fixture，不算已实现1.6/1.9/3.x。没有测试后门管理API。

E1-R1登记保持、E1-R3完整共享正向对照/全入口NFR-1、E1-R4真实任命/降级/交接、NFR-2三类30轮、未来全系统恢复及现实使用者/管理员价值，仍按原故事待执行。真实SMTP/AutoDL操作与A本人验收未执行。原注册/本人申请独立旧脚本本轮未另完整重跑：本轮全测试、IDNA真实注册和正常runtime真实本人申请已覆盖本次所需接续；不据此扩大为旧脚本所有分支通过。新BUSY输入反例只在构建同源Edge重现；模型三类错误已复现，未另对Vite重复新增反例。

## 记录与交接

规格仅追加未勾选评审项和triage入口，review不变。README/当前跟踪及CSV仅记录本轮实际结果，不改正式契约、人工结果或接受字段。可核对故事聊天共2个；准确消息数、个人有效分钟/等待、真实聊天起止、done后返工留空。新增PC事件对为001+PC13及003+PC14，共2对，加原开发4对为6；002没有强贴PC/ADR。适用架构检查无技术方向偏离，ADR0；缺陷3项与PC对不能相加。

全部原交付输入在记录前一致。记录后文档/CSV指纹的授权变化与源码/旧证据保持由current-manifest和final-checks区分；原delivery-01不重捕获、不自散列、不递归复制历史。未暂存、提交、推送，Git索引保持不变。人工接受前不标done；后续修复须另获明确委托，再复验上述原触发。

Rejected：无最终提出后又否定的缺陷；未证实的猜测没有列作产品问题。已验证正常路径按AC表记录，不作问题凑数。
'''
report = report.replace('{thread}', audit['thread_id']).replace('{start}', audit['recorded_at']).replace('{end}',now)
assert not (OUT/'report.md').exists()
(OUT/'report.md').write_text(report,encoding='utf-8')

spec_path = ROOT/'_bmad-output/implementation-artifacts/spec-1-4-membership-review.md'
spec = spec_path.read_bytes()
assert b'### Review Findings' not in spec
section = '''### Review Findings

首轮新聊天独立评审：**需修改**。聊天 `01a20805-5805-7dd1-887d-633c743a0bb4`，真实基线 `289a9a443a31e95a308a2eacaad70b3f2e02b939`。仅记录，修复0项；保持in-review/review，人工检查与接受留空。

- [ ] [Review][Patch][P2] S14-REVIEW-001：确定拒绝后核对同一申请丢失已填写原因 — `frontend/src/membership-review.js:85`；真实写锁503/Edge与响应式反例已确认。
- [ ] [Review][Patch][P3] S14-REVIEW-002：身份核实时空账号触发未捕获Promise异常 — `frontend/src/membership-review.js:76`；真实Edge及模型均确认，未观察到持续卡死。
- [ ] [Review][Patch][P3] S14-REVIEW-003：P10缺少管理导航选中标识 — `frontend/src/App.vue:58`；P09正向对照与P10截图已确认。

完整来源、触发、证据、影响与建议：[独立首轮报告](../../evidence/reviews/1.4/round-01/report.md)及[findings.json](../../evidence/reviews/1.4/round-01/findings.json)。Rejected：无。

'''.encode('utf-8')
marker=b'## Implementation Notes'
assert spec.count(marker)==1
spec=spec.replace(marker,section+marker)
marker=b'## Review Triage Log'
spec=spec.replace(marker,marker+('\n\n'+now+' S14-ROUND-01：3项open（P2×1/P3×2），独立顺序评审，未修复；后端301/前端91及既有隔离流程通过，新增真实反例证明需修改。保持review，A检查及接受不代填。\n').encode('utf-8'))
spec_path.write_bytes(spec)

readme_path=ROOT/'README.md'
body=readme_path.read_bytes()
old='**故事1.4已开发自检，当前review，等待新聊天独立评审及A人工检查/接受。**'.encode('utf-8')
new='**故事1.4首轮新聊天独立评审需修改，当前review；3项产品问题未修复，A人工检查/接受留空。**'.encode('utf-8')
assert body.count(old)==1
body=body.replace(old,new)
anchor='- [1.4开发报告/逐AC证据]'.encode('utf-8')
body=body.replace(anchor,('- [1.4独立首轮评审：需修改](evidence/reviews/1.4/round-01/report.md)、[3项open问题](evidence/reviews/1.4/round-01/findings.json)：确定错误恢复丢原因、核实时空账号异常、P10导航未高亮。仅记录，未修复。\n').encode('utf-8')+anchor)
readme_path.write_bytes(body)

tracking_note=('\n'+now+' 故事1.4独立首轮评审接续：新聊天01a20805-5805-7dd1-887d-633c743a0bb4顺序评审需修改，3项产品问题（P2×1/P3×2）open、修复0项。301后端/91前端、构建、两模式真实API/CLI/Edge审核联动、IDNA和两路径context回归通过，但新增真实503恢复反例等未满足UX。报告见evidence/reviews/1.4/round-01/report.md；保持规格in-review/原生review，A本人检查/接受留空，累计23点、另16条backlog及1.7/2.1冻结保持。不开始其他故事，不修改产品或Git索引。\n').encode('utf-8')
for filename in ['sprint-plan.md','preparation-tasks.md']:
    with (ROOT/'_bmad-output/implementation-artifacts'/filename).open('ab') as stream:
        stream.write(tracking_note)

def append_csv(path, row):
    with path.open(encoding='utf-8',newline='') as stream:
        header=next(csv.reader(stream))
    assert set(row)==set(header), (path,set(header)-set(row))
    result=io.StringIO(newline='')
    csv.DictWriter(result,fieldnames=header,lineterminator='\n').writerow(row)
    with path.open('ab') as stream:
        stream.write(result.getvalue().encode('utf-8'))

for f in findings:
    append_csv(ROOT/'evidence/issues.csv',dict(event_id=f['id'],story_id='1.4',discovered_at=f['discovered_at'],issue_type='首轮独立评审产品问题',rule_or_adr_id=';'.join(f['pc']),description=f['title'],review_id='S14-ROUND-01',evidence_path=PREFIX+'/findings.json',resolution='open；仅记录，待后续明确修复',resolved_at='',retest_evidence='',notes='P'+str(f['priority'])+'；真实证据见report及findings。未经A接受，不计done后返工；验证缺口并入同一事件。'))
for event in tooling:
    append_csv(ROOT/'evidence/issues.csv',dict(event_id=event['id'],story_id='1.4',discovered_at=observed(event['original']),issue_type=event['kind'],rule_or_adr_id='',description=event['actual'],review_id='S14-ROUND-01',evidence_path=PREFIX+'/'+event['original'],resolution=event['resolution'],resolved_at=observed('edge-probes-04/result.json'),retest_evidence=PREFIX+'/edge-probes-04/result.json',notes='本轮评审工具错误，原轮保留；不计产品缺陷、PC/ADR或done后返工。'))

append_csv(ROOT/'evidence/work-sessions.csv',dict(work_item_id='1.4',story_id='1.4',session_id=audit['thread_id'],session_purpose='故事1.4首轮新聊天独立顺序评审；指纹/源码/隔离复验/真实Edge反例与记录，不修复',condition='非实验',started_at='',ended_at='',message_count='',evidence_path=PREFIX+'/review-session.json;'+PREFIX+'/report.md',notes='与开发聊天不同，无子agent；可靠观测区间另载，准确聊天起止/消息数/个人分钟与等待缺测留空。保持review，A接受不代填，不写Git索引。'))
append_csv(ROOT/'evidence/worklog.csv',dict(entry_id='S14-ROUND-01-OBS',work_item_id='1.4',story_id='1.4',condition='非实验',entry_kind='active',activity='1.4独立顺序评审：规则/完整交付指纹、源码、隔离测试/Edge反例、triage与记录',started_at=audit['recorded_at'],ended_at=now,actual_minutes='',evidence_path=PREFIX+'/report.md',notes='仅可靠AI协作机器观测区间，开始前读取未计时；不把墙钟算A个人工时，外部等待/个人有效分钟未分别测量。无产品修复或done后返工。'))

metrics_path=ROOT/'evidence/metrics.csv'
raw=metrics_path.read_bytes(); text=raw.decode('utf-8')
reader=csv.DictReader(io.StringIO(text,newline='')); rows=list(reader)
row=next(r for r in rows if r['story_id']=='1.4')
row.update(session_count='2',first_review_result='需修改',pc_violation_count='6',adr_conflict_count='0')
row['evidence_paths'] += ';'+PREFIX+'/report.md;'+PREFIX+'/findings.json;'+PREFIX+'/review-session.json'
row['notes'] += ' '+now+' 首轮新聊天独立顺序评审需修改：P2一项/P3两项open，修复0项；源码及原证据指纹未漂移。2个实际聊天，新增PC事件对2（001+PC13、003+PC14）加原开发4为6，ADR0。第三项普通异常不强贴PC；独立缺陷3不与规则对相加。人工接受/消息数/个人分钟/等待/返工仍空；review不变，不计8点。'
buffer=io.StringIO(newline='');csv.DictWriter(buffer,fieldnames=reader.fieldnames,lineterminator='\n').writerow(row)
# 仅替换本故事原来的一行，保留历史CSV行原字节。
old_lines=[line for line in raw.splitlines(keepends=True) if line.startswith(b'1.4,')]
assert len(old_lines)==1
metrics_path.write_bytes(raw.replace(old_lines[0],buffer.getvalue().encode('utf-8'),1))

write_json('review-session.json',dict(review_id='S14-ROUND-01',thread_id=audit['thread_id'],development_thread_id='01a207e5-2cca-73b0-9e91-5d0e1678f49d',independent_chat=True,first_recorded_at=audit['recorded_at'],recorded_at=now,actual_chat_started_at=None,actual_chat_ended_at=None,message_count=None,active_minutes=None,external_wait_minutes=None,head=audit['head'],branch='main',code_state='完整未提交工作区；本轮源码未改',result='需修改',findings_open=3,fixed=0,sequential=True,subagents=0,human_acceptance=None,accepted_at=None,story_status='review',spec_status='in-review',accepted_business_points=23,allowed_review_document_changes=['README.md','_bmad-output/implementation-artifacts/spec-1-4-membership-review.md','_bmad-output/implementation-artifacts/sprint-plan.md','_bmad-output/implementation-artifacts/preparation-tasks.md','evidence/issues.csv','evidence/metrics.csv','evidence/work-sessions.csv','evidence/worklog.csv']))
print('评审报告、3项open及过程记录已保存；产品/测试/原证据/规则/原生状态未修改。')

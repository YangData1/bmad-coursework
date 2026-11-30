"""白名单封存文案收口及准备新独立复核包；不启动服务或更改主项目产品。"""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import difflib
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parent.parent
MAIN = Path('D:/UserData/Documents/ChatGPT/软件工程项目')
INTEGRATION = ROOT / 'integration/project'
MANUAL = ROOT / 'integration/manual-session-01'
PUBLIC = MAIN / 'evidence/experiment-a/run-01/integration-01'
DELIVERY = INTEGRATION / 'evidence/integration/copy-closeout-01'
REVIEW = ROOT / 'integration-copy-review/project'
PRIOR = ROOT / 'integration-independent-review/project'
COMMIT = '7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5'
TARGET = 'frontend/src/views/AccountView.vue'

def now():
    return datetime.now(timezone(timedelta(hours=8))).isoformat()

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

def digest(data):
    return hashlib.sha256(data).hexdigest()

def safe(root, name):
    root = root.resolve()
    result = (root / name).resolve()
    if not result.is_relative_to(root) or result == root:
        raise RuntimeError('清单路径越界：' + name)
    return result

def entry(root, name):
    data = safe(root, name).read_bytes()
    return dict(path=name, bytes=len(data), sha256=digest(data))

def copy_checked(source, destination, expected=None):
    data = source.read_bytes()
    if expected is not None:
        assert digest(data) == expected['sha256'], str(source)
        if 'bytes' in expected:
            assert len(data) == expected['bytes'], str(source)
    if destination.exists():
        assert destination.read_bytes() == data, '拒绝覆盖不同字节：' + str(destination)
    else:
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
    assert destination.read_bytes() == data

assert not REVIEW.exists(), '新评审目录已经存在，不覆盖'
products = read(DELIVERY / 'product-manifest.json')
before = read(DELIVERY / 'product-before-manifest.json')
standards = read(DELIVERY / 'standards-manifest.json')
assert len(products) == 134 and len(standards) == 202
assert [p['path'] for p in products] == [p['path'] for p in before]
assert [a['path'] for a, b in zip(before, products) if a != b] == [TARGET]
for p in products:
    assert entry(DELIVERY / 'product-snapshot', p['path']) == p
    assert entry(INTEGRATION, p['path']) == p
for s in standards:
    assert entry(INTEGRATION, s['path'])['sha256'] == s['sha256']

# 1. 按用户真实反馈续写人工记录，保留原始待反馈版本；不读取或归档密码值。
feedback_root = MANUAL / 'evidence/manual-session-01'
old_results = feedback_root / 'manual-results.json'
copy_checked(old_results, feedback_root / 'before-M64-M66-manual-results.json')
results = read(old_results)
recorded_at = now()
updates = {
    'M-64': ('pass', 'A明确确认亲手以新虚构密码登录原Lab_乙，并读到原4项、各版本1清单，符合本项预期。', '已亲手完成，登录和清单均符合'),
    'M-65': ('pass', 'A明确确认已用旧虚构密码尝试登录，页面提示账号或密码不正确。', '已尝试，被提示账号或密码不正确'),
    'M-66': ('observed_copy_sync_pending_recheck', 'A粘贴页面确认Lab_主管、当前虚构邮箱、有效成员和主管理员；原文末段确含服务器管理尚未交付的旧说明。身份正常与文案收口分列，修后仍须本人补查。', '主管身份；页面下方好像没有写这个；随后粘贴全文，末段确含旧说明。'),
}
for item in results['checks']:
    if item['id'] in updates:
        outcome, actual, reply = updates[item['id']]
        item.update(result=outcome, actual=actual, operator_feedback=reply,
                    feedback_observed_at=None, recorded_at=recorded_at, actual_operation_at=None)
results.update(status='copy_sync_self_check_complete_pending_independent_review',
               human_pass_count=sum(c['result'] == 'pass' for c in results['checks']))
assert results['human_pass_count'] == 65
results['password_reset_preparation']['new_password_login_verified'] = True
results['password_reset_preparation']['old_password_login_rejected_verified'] = True
write(old_results, results)
feedback = dict(recorded_at=recorded_at, actual_operation_at=None, original_template_reply='M-64：登录和清单结果；M-65：旧密码登录提示',
                clarification_questions=['M-64实际是否用新虚构密码登录Lab_乙并读取原4项、各版本1？', 'M-65实际用旧虚构密码登录时提示什么？'],
                clarification_replies={k: v[2] for k, v in updates.items() if k != 'M-66'},
                checks=[c for c in results['checks'] if c['id'] in updates],
                source='当前协调聊天中操作者逐条明确回复；记录工具时刻不是实际操作或反馈到达时刻',
                human_pass_count=65, human_acceptance=None, accepted_points=58,
                original_xy_metrics_changed=False, private_values_archived=False)
feedback['M66_operator_pasted_page'] = '''M-64：登录和清单结果
M-65：旧密码登录提示
M-66：主管身份；页面下方好像没有写这个**服务器管理、管理员任免和主管理员交接尚未交付”**，下面是页面的内容：

# 我的账号
## 本人身份摘要
系统登录名
Lab_主管
已验证邮箱
fictional-lab-0@example.org
当前成员资格
有效成员
当前角色
主管理员
## 更换本人邮箱
当前生效邮箱：fictional-lab-0@example.org
1 填写新邮箱
2 验证并更换
新邮箱
使用本人可收信地址，不限QQ邮箱。验证成功前当前邮箱继续生效。
获取换邮箱验证码
核对当前邮箱与更换结果
更换只更新本人联系及邮箱登录地址。原登录名、密码、资格和角色保持；已撤销资格不会因此恢复。
登录只确认当前本人身份。共享及管理能力须以当前资格和权限为准。
查看或办理本人成员资格：http://127.0.0.1:8041/membership
主管理员同时具备有效成员和管理员能力。当前可从管理入口审核成员申请、撤销普通成员资格；服务器管理、管理员任免和主管理员交接尚未交付。
退出登录
'''
feedback['M66_paste_capture_note'] = '保留所贴页面文字，Markdown空行/强调等排版已规范化；未添加未述内容。'
write(feedback_root / 'password-reset-login-controls-feedback.json', feedback)
private_path = MANUAL / 'runtime/private-member-reset-01.json'
private = read(private_path)
assert private['fictional'] is True and private['account_id'] == 3
private.update(status='operator_verified_new_password_login_and_old_password_rejected',
               new_password_login_verified=True, old_password_rejected_verified=True,
               login_feedback_recorded_at=recorded_at, actual_login_at=None)
write(private_path, private)
manual_archive = PUBLIC / 'manual-session-01'
for name in ['password-reset-login-controls-feedback.json', 'before-M64-M66-manual-results.json']:
    copy_checked(feedback_root / name, manual_archive / 'feedback' / name)
copy_checked(old_results, manual_archive / 'feedback/after-M64-M66-manual-results.json')
copy_checked(old_results, manual_archive / 'session/manual-results.json') if not (manual_archive / 'session/manual-results.json').exists() else None
# 既有session快照保留；本轮后续快照单独命名。
copy_checked(old_results, manual_archive / 'session/after-M64-M66-manual-results.json')
progress = manual_archive / 'PROGRESS.md'
copy_checked(progress, manual_archive / 'session/before-M64-M66-PROGRESS.md')
progress.write_text('''# 本人检查当前进度

已按A明确反馈记录65项人工通过：M-64新虚构密码登录原乙并读取原4项版本1清单通过；M-65旧虚构密码登录被“账号或密码不正确”拒绝。原模板回复与澄清分别保留，实际操作时间、个人投入及等待分钟缺测留空。

M-66主管身份正常；现场末段确含旧能力说明，另列文案同步待独立复核及本人补查。外部整合仅AccountView.vue两段文字已同步，前端292项及构建通过；其余133产品文件/202标准原字节保持。人工环境尚未更新，先前65项属于原已评审指纹，不能改记为新指纹全量重测。

原M-10—12未明版本差异及后续受控复查各自保留；故意离线已恢复；原F01独立关闭保持。修后文字独立复核、环境更新及重启补查、逐AC汇总、两故事分别正式接受尚待完成。两故事review，58点，未应用主项目、无Git写入，各7天观察未开始。
''', encoding='utf-8')

# 2. 小范围修正报告与精确白名单封存。
report = '''# 整合收口：账号页能力说明同步

人工M-66现场确认主管理员身份正常，但账号页仍有基线旧文案“服务器管理、管理员任免和主管理员交接尚未交付”。本次已整合1.7成员关联维护及2.1新增服务器清单，应同步两种管理角色的当前能力说明。

仅修改 frontend/src/views/AccountView.vue 两段文字：

> 可从管理入口审核成员申请、核对成员关联、撤销普通成员资格和新增服务器清单项。

主管理员/管理员各自首句、条件渲染、逻辑、DOM结构及样式保持。未引入角色任免、交接、服务器停用等后续故事能力。依据完整标准中的epics故事1.7/2.1和EXPERIENCE角色表及相关页面；不改写批准标准或规则。

产品134项，仅该1路径不同，其余133项逐字节相同；202份标准摘要保持。product-snapshot及manifest记录实际字节；copy-only.review-LF.diff只作规范化文本审阅，不宣称可字节保真应用。

开发自检：前端292/292通过、0失败、0跳过；构建退出0，原commands及日志保留。本轮后端/迁移/锁未变，未重跑后端，旧独立结论按其原范围接续。汇总脚本首次只识别#摘要、未识别ℹ导致汇总退出1，保留原脚本/错误，随后从已成功原日志补足self-check；未重跑测试、不计产品失败/PC。

当前修改助手参与了本次实施，不能充当独立复核。新聊天应先读取规则和权威契约、累计故事差异，再核实本两段文字的准确范围、其余133文件及202标准保持，按影响补充前端/构建证据；不强制无关后台/浏览器大矩阵，不预设通过。

原X/Y首交付、首评、PC计数、整合round01/02/03原件及F01已独立关闭保持。本修正不回写原实验结果。人工环境仍为修改前产品，原65项人工通过只对应原指纹；新文案须独立复核后更新环境及由A补查，不冒称已人工通过。

主项目产品未应用、无Git暂存提交推送。当前58点，两故事仍review，未正式接受/未done，各7天观察未开始。真实邮件、个人库/凭据、AutoDL均未操作。
'''
(DELIVERY / 'report.md').write_text(report, encoding='utf-8')
(DELIVERY / 'README.md').write_text('# 文案收口交付\n\n见report.md、self-check.json、code-before-after.csv及product-manifest.json。开发自检完成，独立复核与人工补查待执行。\n', encoding='utf-8')
delivery_names = ['README.md', 'report.md', 'self-check.json', 'commands.json', 'frontend-test.log', 'frontend-build.log',
                  'coordinator-tool-error-01.json', 'product-before-manifest.json', 'product-manifest.json',
                  'standards-manifest.json', 'copy-only.review-LF.diff', 'code-before-after.csv',
                  'before/' + TARGET, 'tooling/closeout_copy_sync.initial.py', 'tooling/closeout_copy_sync.parser-fixed.py']
delivery_names += ['product-snapshot/' + p['path'] for p in products]
delivery_files = [entry(DELIVERY, name) for name in sorted(delivery_names)]
write(DELIVERY / 'delivery-manifest.json', dict(created_at=now(), files=delivery_files,
      exclusions=['npm-cache', 'node_modules', 'runtime', '数据库', '私有配置/凭据/验证码/收件箱'], independent_review=None))
for dest in [ROOT / 'coordinator/frozen/integration/copy-closeout-01', PUBLIC / 'copy-closeout-01']:
    assert not dest.exists(), '封存目录已存在，不覆盖：' + str(dest)
    for item in delivery_files:
        copy_checked(safe(DELIVERY, item['path']), safe(dest, item['path']), item)
    copy_checked(DELIVERY / 'delivery-manifest.json', dest / 'delivery-manifest.json')

# 3. 独立聊天副本：真实逐项复制，不带任何旧runtime/依赖/对话。
for p in products:
    copy_checked(safe(DELIVERY / 'product-snapshot', p['path']), safe(REVIEW, p['path']), p)
for s in standards:
    copy_checked(safe(INTEGRATION, s['path']), safe(REVIEW, s['path']), s)
standard_entries = [entry(REVIEW, s['path']) for s in standards]
old_inputs = read(PRIOR / 'REVIEW-INPUTS.json')
baseline = [x for x in old_inputs['files'] if x['path'].startswith('baseline/code/')]
assert len(baseline) == 111 and len({x['path'] for x in baseline}) == 111
for p in baseline:
    copy_checked(safe(PRIOR, p['path']), safe(REVIEW, p['path']), p)
baseline_product = [dict(p, path=p['path'].removeprefix('baseline/code/')) for p in baseline]
write(REVIEW / 'baseline/SOURCE-MANIFEST.json', baseline_product)
write(REVIEW / 'PRODUCT-MANIFEST.json', products)
copy_checked(DELIVERY / 'product-before-manifest.json', REVIEW / 'PREVIOUS-PRODUCT-MANIFEST.json')
copy_checked(PRIOR / 'BASELINE-ID.txt', REVIEW / 'BASELINE-ID.txt')
assert COMMIT in (REVIEW / 'BASELINE-ID.txt').read_text(encoding='utf-8-sig')
for item in delivery_files:
    if not item['path'].startswith('product-snapshot/'):
        copy_checked(safe(DELIVERY, item['path']), safe(REVIEW / 'submission/copy-closeout-01', item['path']), item)
copy_checked(DELIVERY / 'delivery-manifest.json', REVIEW / 'submission/copy-closeout-01/delivery-manifest.json')
history_names = ['report.md', 'finding-resolution.json', 'seal-check.json', 'ac-evidence-map.json',
                 'historical-backend-evidence.json', 'input-end.json', 'output-manifest.json', 'output-manifest.sha256']
for name in history_names:
    copy_checked(PRIOR / 'review-output/round-03' / name, REVIEW / 'history/integration-round-03' / name)
copy_checked(MANUAL / 'tools/lab_runtime.py', REVIEW / 'tools/lab_runtime.py')

# 累计差异：只从净111源码与本次134产品生成；不访问错误的integration/project/baseline/code。
old_map = {p['path']: p for p in baseline_product}
new_map = {p['path']: p for p in products}
parts, cumulative = [], []
for name in sorted(old_map.keys() | new_map.keys()):
    a = safe(REVIEW / 'baseline/code', name).read_bytes() if name in old_map else b''
    b = safe(REVIEW, name).read_bytes() if name in new_map else b''
    if a == b:
        continue
    cumulative.append(dict(path=name, before=old_map.get(name), after=new_map.get(name)))
    try:
        left = a.decode('utf-8-sig').replace('\r\n', '\n').splitlines(keepends=True)
        right = b.decode('utf-8-sig').replace('\r\n', '\n').splitlines(keepends=True)
        parts.append(''.join(difflib.unified_diff(left, right, fromfile=('a/' + name if name in old_map else '/dev/null'), tofile=('b/' + name if name in new_map else '/dev/null'))))
    except UnicodeDecodeError:
        parts.append('Binary differs: ' + name + '\n')
diff_path = REVIEW / 'submission/cumulative.review-LF.diff'
diff_path.write_bytes(''.join(parts).encode('utf-8'))
write(REVIEW / 'submission/cumulative-paths.json', cumulative)
write(REVIEW / 'REVIEW-STANDARDS-MANIFEST.json', standard_entries)
submission_names = ['PRODUCT-MANIFEST.json', 'PREVIOUS-PRODUCT-MANIFEST.json', 'baseline/SOURCE-MANIFEST.json',
                    'submission/cumulative.review-LF.diff', 'submission/cumulative-paths.json', 'tools/lab_runtime.py']
submission_names += ['submission/copy-closeout-01/' + x['path'] for x in delivery_files if not x['path'].startswith('product-snapshot/')]
submission_names += ['submission/copy-closeout-01/delivery-manifest.json']
submission_names += ['history/integration-round-03/' + name for name in history_names]
submission_entries = [entry(REVIEW, name) for name in sorted(submission_names)]
write(REVIEW / 'SUBMISSION-MANIFEST.json', dict(product_files=products, supporting_files=submission_entries,
    product_file_count=134, supporting_file_count=len(submission_entries), previous_product_file_count=134))
status = '''# 整合收口文案的独立复核准备

本project提供1.7+2.1整合后的134项产品、同版202份完整标准、净基线111源码、累计故事差异和本次两段文字的精确前后指纹。旧规则中的冻结/进度按历史时点保留，当前由本状态接续；G-A和外部整合已授权，不重新要求确认。本次只是材料准备，正式复核另待操作者指令。

原整合round03已独立关闭INT-R1-F01；history仅提供原报告/关闭/摘要摘录用于追溯，未带完整旧运行附件。旧报告的原路径只作来源文字，不能跟随到project外补取；需要其他必要材料时报告具体相对路径。原X/Y首评和PC计数保持；本次不重新评判实验优劣。

本次变更仅AccountView.vue两段当前能力说明；其余133项产品、202标准保持。旧134指纹及现场M-66观察为旧版本，开发自检292/构建属于新版本。本新聊天应按AGENTS/project-context来源逐一读取相关权威契约和完整累计故事差异，确认当前文字与已交付能力一致、不暗示后续任免/交接/停用已交付，再根据纯文字影响选择必要前端/构建验证。不强制后端/Edge完整矩阵，不编写镜像测试，不预设通过。后端未改，本轮未重跑；旧证据仅按原范围引用。

本聊天不得参与产品修复。先核对是否由操作者新建空白聊天、未分叉或继承修复会话；仅阅读本包修复报告和相同模型不等于参与修复。不要把历史报告中的第一人称当当前聊天身份；不要求隐藏指令，也不能证明平台完整谱系。当前模型/High/Full access由操作者界面核实。

只读产品、标准、baseline、submission及history；可新建review-output/copy-round-01、runtime、隔离依赖与构建输出。先审阅tools/lab_runtime.py，若确需运行只允许本project内新虚构runtime、MockSMTP、example.org；禁用guard-probe和其他带外部路径的探针，禁止读取其他项目、个人库/凭据、真实SMTP、AutoDL、Git历史/远程及外网检索。8041/9241—9244正在供操作者人工检查，不访问/占用/结束这些服务或浏览器；需要运行时先核实8042/5142/9251空闲，遇未知进程停止并报告。依赖按锁文件，不复制别处运行环境，不读个人npm配置；网络仅限必要的锁定依赖安装。

Full access不提供OS强隔离。实际边界靠本project白名单、命令记录及开始/结束SHA审计约束，无法据此证明OS或平台底层上下文完全隔离。正式复核前后核验REVIEW-INPUTS的每个保护项和索引自身摘要；不能只比声明清单。差异稿统一LF供审阅，实际字节以源码/manifest为准，不宣称patch可保真重放。

原人工环境尚未更新；65项人工通过属于旧134指纹，M-66文案需修后本人补查，不能当新版本全量重测。两故事仍review/58点，未正式接受/done/应用主项目，各7天观察未开始。中文顺序，无子agent；无Git暂存提交推送，不改规则/标准/产品/历史。正式结束输出中文报告、发现、范围/未执行、输入收口摘要和输出清单，停止本次新服务。独立通过也不代替A人工接受。
'''
(REVIEW / 'REVIEW-STATUS.md').write_text(status, encoding='utf-8')
protected_names = sorted({p['path'] for p in products} | {s['path'] for s in standards} |
                         {b['path'] for b in baseline} | set(submission_names) |
                         {'REVIEW-STATUS.md', 'REVIEW-STANDARDS-MANIFEST.json', 'SUBMISSION-MANIFEST.json', 'BASELINE-ID.txt'})
protected = [entry(REVIEW, name) for name in protected_names]
review_inputs = dict(prepared_at=now(), condition='integration-copy-closeout', round='copy-round-01', stories=['1.7', '2.1'],
                    baseline_commit=COMMIT, standards_file_count=202, product_file_count=134, baseline_source_file_count=111,
                    submission_supporting_file_count=len(submission_entries), protected_file_count=len(protected), files=protected,
                    modified_product_paths=[TARGET], independent_review_started=False,
                    reviewer_independence_verified=None, interface_settings_verified=None, private_runtime_copied=False)
write(REVIEW / 'REVIEW-INPUTS.json', review_inputs)
assert all(entry(REVIEW, p['path']) == p for p in protected)
summary = dict(prepared_at=now(), review_project=str(REVIEW), baseline_commit=COMMIT, product_files=134,
               standards_files=202, baseline_source_files=111, supporting_files=len(submission_entries),
               protected_files=len(protected), protected_files_hash_verified=True,
               review_inputs_sha256=digest((REVIEW / 'REVIEW-INPUTS.json').read_bytes()),
               delivery_files=len(delivery_files), cumulative_changed_paths=len(cumulative),
               manual_pass_count=65, human_acceptance=None, accepted_points=58,
               main_product_applied=False, manual_environment_updated=False, independent_review_started=False,
               git_write=False, private_runtime_copied=False)
write(ROOT / 'coordinator/copy-closeout-review-materials-ready-20261130.json', summary)
write(PUBLIC / 'copy-closeout-review-materials-ready-20261130.json', summary)
print(json.dumps(summary, ensure_ascii=False, indent=2))

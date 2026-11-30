import hashlib
import json
import re
import shutil
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path.cwd().resolve()
assert str(ROOT).lower() == r'D:\CourseLabs\ExperimentA\run-01\integration-copy-review\project'.lower()
OUT = ROOT / 'review-output/copy-round-01'
RUNTIME = ROOT / 'runtime/copy-round-01'
def read(path):
    assert path.resolve().is_relative_to(ROOT)
    return json.loads(path.read_text(encoding='utf-8-sig'))
def write(name, obj):
    (OUT / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
def stamp():
    return datetime.now(timezone(timedelta(hours=8))).isoformat()
def fingerprint(path):
    b = path.read_bytes()
    return {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}

start, end = [read(OUT / ('input-' + phase + '.json')) for phase in ('start', 'end')]
assert start['all_match'] and end['all_match']
assert start['index']['sha256'] == end['index']['sha256']
assert start['files'] == end['files']
mechanical = read(OUT / 'mechanical-check.json')
assert mechanical['exact_raw_bytes_equal_after_only_two_text_replacements']
test_log = (OUT / 'frontend-test.stdout.log').read_text(encoding='utf-8')
test_summary = {m[1]: m[2] for m in re.finditer(r'(?m)^(?:#|ℹ) (tests|suites|pass|fail|cancelled|skipped|todo|duration_ms) (\S+)\s*$', test_log)}
assert int(test_summary['tests']) == int(test_summary['pass']) == 292
assert all(int(test_summary[k]) == 0 for k in ('fail', 'cancelled', 'skipped', 'todo'))
test_meta = read(OUT / 'frontend-test.json')
assert test_meta['exit_code'] == 0
write('frontend-test-summary.json', {'source': 'frontend-test.stdout.log', 'execution': 'this independent review', 'summary': test_summary, 'exit_code': 0, 'parser': 'supports TAP # and actual Node spec ℹ', 'rerun_for_summary': False, 'original_metadata': 'frontend-test.json'})
runner = (OUT / 'run-frontend.ps1').read_text(encoding='utf-8-sig')
fixed = runner.replace("'^# (tests|suites|pass|fail|cancelled|skipped|todo|duration_ms) (.+)'", "'^(?:#|ℹ) (tests|suites|pass|fail|cancelled|skipped|todo|duration_ms) (.+)'")
(OUT / 'run-frontend-v2.ps1').write_text(fixed, encoding='utf-8')
versions = {'node': '24.16.0', 'npm': (OUT / 'frontend-versions.stdout.log').read_text(encoding='utf-8').strip()}
lock = read(ROOT / 'frontend/package-lock.json')
for name in ('vue', 'vue-router', 'vite', '@vitejs/plugin-vue', '@vue/compiler-sfc', '@vue/server-renderer'):
    p = RUNTIME / 'frontend/node_modules' / name / 'package.json'
    v = read(p)['version']
    assert lock['packages']['node_modules/' + name]['version'] == v
    versions[name] = v
write('versions.json', {'actual': versions, 'node_source': 'Get-Command node; node --version', 'npm_source': 'frontend-versions.stdout.log using cleared environment', 'packages_source': 'new runtime installed package.json compared with submitted lock', 'personal_config_loaded': False})
copied = read(OUT / 'runtime-preparation.json')
runtime_checks = []
for row in copied['files']:
    path = RUNTIME / row['path']
    actual = fingerprint(path)
    assert actual == {k: row[k] for k in ('bytes', 'sha256')}
    runtime_checks.append({'path': row['path'], **actual, 'unchanged': True})
write('runtime-input-end.json', {'files': runtime_checks, 'matched': len(runtime_checks), 'all_match': True, 'lock_unchanged': True, 'recorded_at': stamp()})
assert read(OUT / 'frontend-build.json')['exit_code'] == 0
build_dir = OUT / 'build-artifacts'
build_dir.mkdir()
build_files = []
for src in sorted((RUNTIME / 'frontend/dist').rglob('*')):
    if not src.is_file():
        continue
    rel = src.relative_to(RUNTIME / 'frontend/dist')
    dest = build_dir / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)
    build_files.append({'path': 'build-artifacts/' + rel.as_posix(), **fingerprint(dest)})
assert len(build_files) == 3
write('build-manifest.json', {'files': build_files, 'vite': versions['vite'], 'modules_transformed': 55, 'exit_code': 0})
resolution = read(ROOT / 'history/integration-round-03/finding-resolution.json')
historical_backend = read(ROOT / 'history/integration-round-03/historical-backend-evidence.json')
historical_ac = read(ROOT / 'history/integration-round-03/ac-evidence-map.json')
assert resolution['finding_id'] == 'INT-R1-F01' and resolution['status_after'] == 'closed'
write('history-boundary.json', {'original_f01': {'source': 'history/integration-round-03/finding-resolution.json', 'status_in_source': 'closed', 'reopened': False, 'closed_again_this_round': False}, 'historical_backend': historical_backend, 'historical_ac_entries': len(historical_ac), 'original_report_read': 'history/integration-round-03/report.md', 'referenced_unprovided_execution_attachments_read': False, 'historical_absolute_paths_followed': False, 'backend_rerun_this_round': False, 'old_experiment_and_pc_counts_changed': False})
write('session.json', {'operator_confirmed_new_blank_chat': True, 'operator_confirmed_not_forked_or_attached_old_repair_chat': True, 'operator_confirmed_interface': '6.1sol / High / Full access', 'current_chat_visible_implementation_participation': False, 'old_repair_chat_full_text_seen': False, 'fork_context_seen': False, 'separate_chat_attachment_seen': False, 'historical_report_first_person_belongs_to_original_author': True, 'independence_basis': '操作者明确确认＋本聊天实际可见记录；未参与AccountView.vue文案实施。当前只写评审工具、隔离副本和证据。', 'complete_platform_session_genealogy_proven': False, 'internal_model_inferred': False, 'os_strong_isolation_claimed': False, 'subagents_started': 0})
write('findings.json', {'condition': 'integration-copy-closeout', 'round': 'copy-round-01', 'stories': ['1.7', '2.1'], 'conclusion': '通过', 'scope': 'AccountView.vue管理员与主管理员两段当前能力说明同步', 'product_findings': [], 'product_finding_count': 0, 'blocking_findings': 0, 'independence_basis': 'session.json', 'historical_f01_status': '原整合round03独立关闭，本轮接续原范围，不重开、不重复计数', 'human_acceptance': None, 'new_copy_human_check': '待A本人补查；原65项人工结果仅对应修改前指纹', 'story_status': 'review', 'accepted_story_points': 58, 'main_project_applied': False, 'observation_7_days_started': False})
write('scope-unexecuted.json', {'performed': ['开始/结束481项实际存在性、字节数、SHA及索引自身核验', '134/202/111/30数量与manifest交叉核对', '实际前像、前后manifest及当前源码的两处文案字节比较', '相关权威契约与完整累计差异逐一阅读', '共同基线40变化路径独立生成LF差异并逐文件块核对', '新前端副本按原锁npm ci，37包', '本轮前端292/292及构建成功'], 'not_executed': ['后端pytest、迁移、数据库、并发、回滚或锁矩阵重跑', '真实Edge/完整浏览器矩阵、截图及A本人文案检查', '任何业务服务、SMTP、AutoDL或现实人员核对', '原X/Y实验和PC计数重新评判', '主项目应用、故事接受、done、加点及7天观察'], 'reason': '仅两处文字变化，条件渲染/逻辑/DOM/样式/权限原字节保持；前端回归和构建与影响相称。原F01和后端仅接续包内有限历史证据。未提供的旧运行附件不冒称已读。', 'services_or_dedicated_browsers_started': [], 'protected_manual_ports_touched': [], 'network': '仅锁定npm依赖安装；无检索', 'writes': ['review-output/copy-round-01', 'runtime/copy-round-01'], 'boundary': '所有顶层命令显式project workdir，源码/标准/基线/支持项按清单读取；输入审计拒绝project内reparse越界。子进程仅新前端副本cwd，环境清空后显式设置本项目HOME/USERPROFILE/npm配置/cache/temp；这是操作与审计边界，不是OS强隔离证明。'})
write('failure-retest-unexecuted.json', {'product_test_failures': [], 'product_repair_by_reviewer': False, 'tool_events': [
    {'id': 'T01', 'kind': 'display', 'detail': 'OrderedDictionary直接Select-Object导致审计摘要null；保存的逐项JSON正常，立即回读确认。保留audit-inputs.ps1及v2。', 'evidence': ['tool-error-01.json', 'input-start.json', 'audit-inputs-v2.ps1'], 'retest': '结束时v2完整核验481项通过'},
    {'id': 'T02', 'kind': 'read-tool-parser', 'detail': 'PowerShell ConvertFrom-Json未加-AsHashtable，遇package-lock空键失败。改用Python标准库完整解析原JSON；未改锁。', 'evidence': ['commands.json', 'mechanical-check.json'], 'retest': 'Python完整解析成功'},
    {'id': 'T03', 'kind': 'review-tool-normalization', 'detail': '首版累计LF比较没有先规范化两个CRLF后端测试文件，断言失败；诊断确认仅行尾差异。保留原/v2/诊断，v3仅对审阅稿生成做CRLF→LF，原字节核验保持。', 'evidence': ['mechanical-review.py', 'mechanical-review-v2.py', 'cumulative-diagnostic.json', 'mechanical-review-v3.py', 'mechanical-check.json'], 'retest': '全部40文件块一致；无patch重放'},
    {'id': 'T04', 'kind': 'stdout-summary-parser', 'detail': '本轮测试退出0，实际Node输出ℹ摘要；首版汇总仅识别#，元数据summary为空。保留原日志和原元数据，closeout.py从原成功日志解析ℹ，另存结果及runner v2；没有重跑成功测试。', 'evidence': ['frontend-test.json', 'frontend-test.stdout.log', 'frontend-test-summary.json', 'run-frontend.ps1', 'run-frontend-v2.ps1'], 'retest': '原日志tests/pass292，fail/cancelled/skipped/todo均0'},
    {'id': 'T05', 'kind': 'tool-output', 'detail': '批量读取输出曾截断；累计差异及必要契约分段补读，历史报告全文可见。Python诊断控制台中文编码显示不正确，UTF-8原JSON保留；最终结果另用ASCII转义输出。', 'evidence': ['commands.json', 'cumulative-diagnostic.json'], 'retest': '完整累计差异134738字符分段读至文件末尾；规范与报告按记录范围读取'}
], 'tests_rerun_to_inflate_count': False})
write('process-end.json', {'recorded_at': stamp(), 'services_started': [], 'browsers_started': [], 'service_cleanup_required': False, 'frontend_children': 'versions/install/test/build均通过WaitForExit收口并记录退出0；没有启动服务或浏览器', 'manual_environment_accessed_or_stopped': False, 'ports_8041_9241_9242_9243_9244_touched': False, 'unknown_processes_killed': False})
write('execution-summary.json', {'conclusion': '通过', 'condition': 'integration-copy-closeout', 'round': 'copy-round-01', 'baseline_commit': start['baseline_commit'], 'input_index_sha256': end['index']['sha256'], 'input_start_all_match': True, 'input_end_all_match': True, 'protected_count': 481, 'runtime_frontend_files_unchanged': 50, 'frontend_tests': test_summary, 'build_exit_code': 0, 'new_product_findings': 0, 'new_services': 0, 'new_browsers': 0, 'completed_at': stamp()})
print(json.dumps({'summary': test_summary, 'versions': versions, 'build_files': build_files, 'runtime_files_unchanged': len(runtime_checks), 'protected_input_end': end['all_match']}, ensure_ascii=True, indent=2))

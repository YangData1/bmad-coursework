"""Build separate review workspaces from frozen copies and equal standards."""
from pathlib import Path, PurePosixPath
import csv
import hashlib
import json
import shutil
import stat
from datetime import datetime
from zoneinfo import ZoneInfo

LAB = Path(r'D:\CourseLabs\ExperimentA\run-01')
MAIN = Path(r'D:\UserData\Documents\ChatGPT\软件工程项目')
BASELINE = '7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def safe(root, rel):
    parts = PurePosixPath(rel)
    assert not parts.is_absolute() and '..' not in parts.parts and ':' not in rel and '\\' not in rel
    path = root / rel
    assert path.resolve().is_relative_to(root.resolve())
    part = path
    while part != root:
        assert not part.is_symlink() and not part.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
        part = part.parent
    return path

def copy(src, target):
    assert not target.exists(), target
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, target)
    assert sha(src) == sha(target)

with (MAIN / 'evidence/experiment-a/preparation-01/baseline-source-files.csv').open(encoding='utf-8-sig', newline='') as file:
    baseline = list(csv.DictReader(file))
assert len(baseline) == 111
assert not (LAB / 'review-X/project').exists() and not (LAB / 'review-Y/project').exists()
std_sets = []
for label in ['review-X', 'review-Y']:
    items = json.loads((LAB / label / 'standards-manifest.json').read_text(encoding='utf-8-sig'))
    assert len(items) == 202
    assert all(sha(safe(LAB / label / 'standards', row['path'])) == row['sha256'] for row in items)
    std_sets.append(items)
assert std_sets[0] == std_sets[1]

run_root_files = {'.gitattributes', '.python-version', 'pyproject.toml', 'uv.lock', 'BASELINE-ID.txt', 'BASELINE-FILES.csv', 'RUN-BASELINE.txt'}
summaries = []
for condition, story in [('Y', '2.1'), ('X', '1.7')]:
    parent = LAB / ('review-' + condition)
    project = parent / 'project'
    frozen = LAB / 'coordinator/frozen' / condition / 'first-delivery-01'
    frozen_rows = json.loads((frozen / 'freeze-manifest.json').read_text(encoding='utf-8'))
    assert all(sha(safe(frozen / 'project', row['path'])) == row['sha256'] for row in frozen_rows)
    for row in std_sets[0]:
        copy(parent / 'standards' / row['path'], project / row['path'])
    executable = []
    for row in frozen_rows:
        rel = row['path']
        src = frozen / 'project' / rel
        copy(src, project / 'submission' / rel)
        if rel.startswith(('backend/', 'frontend/', 'tools/')) or rel in run_root_files:
            assert not rel.startswith(('frontend/node_modules/', 'runtime/', '.venv/'))
            copy(src, project / rel)
            executable.append(rel)
    for row in baseline:
        source = LAB / 'baseline/code' / row['path']
        assert sha(source) == row['sha256']
        copy(source, project / 'baseline/code' / row['path'])
    copy(LAB / 'baseline/runtime/lab_runtime.py', project / 'baseline/tools/lab_runtime.py')
    copy(project / 'RUN-BASELINE.txt', project / 'baseline/RUN-BASELINE.txt')
    copy(project / 'BASELINE-ID.txt', project / 'baseline/BASELINE-ID.txt')
    copy(project / 'BASELINE-FILES.csv', project / 'baseline/BASELINE-FILES.csv')
    copy(parent / 'standards-manifest.json', project / 'REVIEW-STANDARDS-MANIFEST.json')
    copy(frozen / 'freeze-manifest.json', project / 'SUBMISSION-MANIFEST.json')
    (project / 'review-output').mkdir()
    own_report = 'submission/delivery/README.md' if condition == 'Y' else 'submission/evidence/implementation/1.7/development-01/report.md'
    own_diff = 'submission/delivery/baseline.diff' if condition == 'Y' else 'submission/evidence/implementation/1.7/development-01/complete-diff.patch'
    note = f'''# 本条件首轮独立评审目录

条件{condition}，仅评故事{story}；共同原始提交{BASELINE}。本次输入已从封存件复制，未启动首评，未运行安装/测试/服务，不代表人工接受。

目录映射：
- 根目录backend/frontend/tools及依赖锁：本条件首交付的可运行副本，逐字节匹配封存件。
- submission/：本条件原始首交付完整文件，包括新增文件、原日志、失败修复及声明；只读保留。
- baseline/code/：同一提交的原始111份共同源码，未含本故事实现；baseline/tools/lab_runtime.py为原共同运行器。
- 根AGENTS.md、_bmad-output/project-context.md及其本地来源：两评审完全同版的202份完整标准。全部原字节保留；来源索引中的历史路径/旧冻结状态不是外部读取许可或当前状态。
- review-output/：本次新的独立评审报告、复现辅助器及测试结果，只在这里写评审证据。

开发报告：{own_report}

完整差异：{own_diff}

当前G-A已确认，本条件已获开发授权并首交付封存；本次是后续独立首评。人工接受尚未进行，当前累计接受58点。历史标准中的旧数字/冻结/backlog仅描述原时点，勿修改它们。本目录只有本条件的新增产物，不读取其他开发/评审目录、coordinator或主项目，不做跨条件比较。历史已提供规划审查/接受记录是标准追溯来源，不是本故事的首评结果。

输入清单：REVIEW-INPUTS.json；同版完整标准清单：REVIEW-STANDARDS-MANIFEST.json；原首交付清单：SUBMISSION-MANIFEST.json。新的评审结果不能覆盖开发原件或首轮结论，不能修产品或同步done。

界面模型/推理/权限应由A核对6.1sol / High / Full access，其他不可核实项留空。Full access下这是受控读取，未建立操作系统强隔离。

运行环境尚未安装，runtime尚未创建；不得借用开发目录或主项目的.venv/node_modules/数据库/配置/浏览器资料。正式首评授权且设置核对后，可在本目录按锁独立安装、构建；按RUN-BASELINE及本目录共同入口创建新的虚构运行资料/MockSMTP，不接触个人库或发送真实邮件。已有Git历史依赖测试与临时Git暂存测试的排除按原共同约定保留。需要新复现用例在review-output保存，不修改送审源码/测试/迁移/锁/规格/标准，必要路径覆盖写清证据。

正式首评先冻结通过/需修改/证据不足结论，逐项记录已测/失败/未执行/待接续，缺测计数留空。完成后停止服务，交协调聊天保全结果。本文件是目录使用说明，不替代完整批准契约。
'''
    (project / 'REVIEW-STATUS.md').write_text(note, encoding='utf-8')
    inventories = []
    for file in sorted(project.rglob('*')):
        if file.is_file():
            inventories.append({'path': file.relative_to(project).as_posix(), 'bytes': file.stat().st_size, 'sha256': sha(file)})
    payload = {
        'prepared_at': datetime.now(ZoneInfo('Asia/Shanghai')).isoformat(),
        'condition': condition, 'story': story, 'baseline_commit': BASELINE,
        'standards_file_count': 202, 'submission_file_count': len(frozen_rows),
        'executable_file_count': len(executable), 'baseline_source_file_count': 111,
        'files': inventories, 'inventory_self_excluded': True,
        'review_started': False, 'settings_checked_in_new_review_chat': False,
        'installed_dependencies_copied': False, 'runtime_or_private_data_copied': False,
        'other_condition_outputs_included': False,
    }
    (project / 'REVIEW-INPUTS.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    (parent / 'review-inputs.sha256').write_text(sha(project / 'REVIEW-INPUTS.json')+'  project/REVIEW-INPUTS.json\n', encoding='utf-8')
    for row in inventories:
        assert sha(safe(project, row['path'])) == row['sha256']
    assert all(sha(project / row['path']) == row['sha256'] for row in std_sets[0])
    summary = {k: v for k, v in payload.items() if k != 'files'}
    summary['path'] = str(project)
    summary['review_inputs_sha256'] = sha(project / 'REVIEW-INPUTS.json')
    summaries.append(summary)

report = {'prepared_at': datetime.now(ZoneInfo('Asia/Shanghai')).isoformat(), 'both_first_deliveries_frozen': True, 'same_202_standards': True, 'conditions': summaries, 'tests_or_reviews_executed': False}
for root in [LAB / 'coordinator', MAIN / 'evidence/experiment-a/run-01']:
    (root / 'first-review-materials-20261129.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print(json.dumps(report, ensure_ascii=False, indent=2))

from pathlib import Path
import hashlib
import json
import shutil
from datetime import datetime
from zoneinfo import ZoneInfo

LAB = Path(r'D:\CourseLabs\ExperimentA\run-01')
MAIN = Path(r'D:\UserData\Documents\ChatGPT\软件工程项目')
PARENT = LAB / 'review-Y/project'
TARGET = PARENT / 'recheck-02/project'
FIXED = LAB / 'coordinator/frozen/Y/repair-01'
FIRST = LAB / 'coordinator/frozen/Y/first-delivery-01'
REVIEW = LAB / 'coordinator/frozen/Y/first-review-01'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def copy(source, target):
    assert not target.exists()
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    assert sha(source) == sha(target)

assert not TARGET.exists()
old_inputs = json.loads((PARENT / 'REVIEW-INPUTS.json').read_text(encoding='utf-8'))
assert all(sha(PARENT / row['path']) == row['sha256'] for row in old_inputs['files'])
standards = json.loads((LAB / 'review-Y/standards-manifest.json').read_text(encoding='utf-8-sig'))
assert len(standards) == 202
for row in standards:
    source = LAB / 'review-Y/standards' / row['path']
    assert sha(source) == row['sha256']
    copy(source, TARGET / row['path'])
for root, directory in [(FIXED, 'submission-fix-01'), (FIRST, 'first-delivery')]:
    rows = json.loads((root / 'freeze-manifest.json').read_text(encoding='utf-8'))
    for row in rows:
        source = root / 'project' / row['path']
        assert sha(source) == row['sha256']
        copy(source, TARGET / directory / row['path'])
    copy(root / 'freeze-manifest.json', TARGET / (directory + '-manifest.json'))
review_rows = json.loads((REVIEW / 'freeze-manifest.json').read_text(encoding='utf-8'))
for row in review_rows:
    prefix = 'review-output/round-01/'
    assert row['path'].startswith(prefix)
    copy(REVIEW / 'project' / row['path'], TARGET / 'first-review/round-01' / row['path'][len(prefix):])
source = json.loads((FIXED / 'project/delivery-fix-01/source-after.json').read_text(encoding='utf-8'))
assert len(source) == 132
for row in source:
    file = FIXED / 'project' / row['path']
    assert sha(file) == row['sha256']
    copy(file, TARGET / row['path'])
baseline = json.loads((PARENT / 'REVIEW-INPUTS.json').read_text(encoding='utf-8'))
baseline_rows = [row for row in baseline['files'] if row['path'].startswith('baseline/')]
assert len([row for row in baseline_rows if row['path'].startswith('baseline/code/')]) == 111
for row in baseline_rows:
    copy(PARENT / row['path'], TARGET / row['path'])
copy(LAB / 'review-Y/standards-manifest.json', TARGET / 'RECHECK-STANDARDS-MANIFEST.json')
(TARGET / 'review-output/round-02').mkdir(parents=True)
now = datetime.now(ZoneInfo('Asia/Shanghai')).isoformat()
status = f'''# 原Y评审聊天的round-02独立复验副本

准备观测：{now}。本目录为原review-Y/project的内部子目录，原首评代码/608份输入及round-01证据保持。沿用原Y评审聊天，所有命令显式workdir为本目录，不另开新首评或重计聊天。

实际工作目录：{TARGET}

目录映射：
- 根backend/frontend/tools和锁等132份文件来自协调封存的修后源码，不改它们。
- submission-fix-01/：完整修后封存646项，清单submission-fix-01-manifest.json的path相对该目录。
- first-delivery/：首交付158项，清单first-delivery-manifest.json相对该目录；用于修复增量核对。
- first-review/round-01/：原首评完整98份证据，结论需修改、两个P2。不得覆盖；不自动采信开发自检关闭。
- baseline/code/：共同111份原始源码；baseline/tools为原共同运行器。
- 根AGENTS/project-context及其本地来源：原同版202份完整标准，原字节保留；RECHECK-STANDARDS-MANIFEST.json相对本目录。
- review-output/round-02/：本次新的独立复验报告/问题关闭/新发现/命令与复现辅助器。
- runtime：本次新虚构库/配置/浏览器及工具缓存，尚未创建。依赖也未安装，不借用原开发或原首评私有库/凭据/浏览器资料。

修后报告：submission-fix-01/delivery-fix-01/README.md；增量及累计差异、修前后源码快照和原命令同目录。RECHECK-INPUTS.json的files.path相对本目录，清单自排除；所有历史清单保留原路径语义，不跟随原绝对路径到其他位置。

仅沿Y21-F01/Y21-E01、Y21-F02/Y21-E02及必要回归，判定关闭/仍未关闭/证据不足和新增问题；先核对两个原反例，再独立检查修复增量、累计完整差异/新增文件、迁移和旧行为。首轮需修改/PC事件1历史保持，修后若通过仅记录round-02，不能回改首轮。

本条是材料使用说明，不代表实际复验已开始或问题已关闭。原规则旧冻结及准备状态按时点保留，正式复验指令接续本次授权。只读本副本，不读取父目录或其他开发/评审/主项目/协调材料；本副本已复制全部必要来源和本组原首评。复制的运行辅助器先核对路径，必要时在review-output新增本副本运行器，不运行会回读旧配置/覆盖原交付的工具。

设置由A在原Y评审聊天界面核实6.1sol/High/Full access；不猜后端型号，不因复验重新要求G-A。顺序无子agent，不修产品/改标准，不暂存提交推送，不个人库/凭据/真实邮件/AutoDL。58点、无人工接受/整合/7天观察；同日边界11月30日00:00 +08:00保持。
'''
(TARGET / 'RECHECK-STATUS.md').write_text(status, encoding='utf-8')
files = [{'path': file.relative_to(TARGET).as_posix(), 'bytes': file.stat().st_size, 'sha256': sha(file)} for file in sorted(TARGET.rglob('*')) if file.is_file()]
payload = {'prepared_at': now, 'condition': 'Y', 'story': '2.1', 'round': 2, 'first_review_result': '需修改', 'review_chat': 'same original Y independent review chat; ID unverified', 'baseline_commit': '7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5', 'standards_file_count': 202, 'fixed_source_file_count': 132, 'fixed_submission_count': 646, 'first_delivery_count': 158, 'first_review_count': 98, 'original_baseline_code_count': 111, 'files': files, 'inventory_self_excluded': True, 'actual_recheck_started': False, 'runtime_or_dependency_environment_copied': False, 'private_database_or_credentials_copied': False, 'other_condition_outputs_included': False}
(TARGET / 'RECHECK-INPUTS.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
(TARGET.parent / 'recheck-inputs.sha256').write_text(sha(TARGET / 'RECHECK-INPUTS.json')+'  project/RECHECK-INPUTS.json\n', encoding='utf-8')
assert all(sha(TARGET / row['path']) == row['sha256'] for row in files)
assert all(sha(PARENT / row['path']) == row['sha256'] for row in old_inputs['files'])
report = {key: value for key, value in payload.items() if key != 'files'}
report.update({'path': str(TARGET), 'total_manifest_files': len(files), 'input_manifest_sha256': sha(TARGET / 'RECHECK-INPUTS.json'), 'original_review_608_inputs_unchanged': True})
for root in [LAB / 'coordinator', MAIN / 'evidence/experiment-a/run-01/Y/repair-01']:
    (root / 'recheck-02-materials-ready-20261129.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print(json.dumps(report, ensure_ascii=False, indent=2))

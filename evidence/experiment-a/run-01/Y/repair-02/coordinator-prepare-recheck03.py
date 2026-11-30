from pathlib import Path
import hashlib
import json
import shutil
from datetime import datetime
from zoneinfo import ZoneInfo

LAB = Path(r'D:\CourseLabs\ExperimentA\run-01')
MAIN = Path(r'D:\UserData\Documents\ChatGPT\软件工程项目')
PARENT = LAB / 'review-Y/project'
TARGET = PARENT / 'recheck-03/project'
FIXED = LAB / 'coordinator/frozen/Y/repair-02'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def copy(source, target):
    assert not target.exists(), target
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    assert sha(source) == sha(target)

assert not TARGET.exists()
protected_inputs = []
for project, filename in [(PARENT, 'REVIEW-INPUTS.json'), (PARENT / 'recheck-02/project', 'RECHECK-INPUTS.json')]:
    rows = json.loads((project / filename).read_text(encoding='utf-8'))['files']
    assert all(sha(project / row['path']) == row['sha256'] for row in rows)
    protected_inputs.append((project, rows))
standards = json.loads((LAB / 'review-Y/standards-manifest.json').read_text(encoding='utf-8-sig'))
assert len(standards) == 202
for row in standards:
    source = LAB / 'review-Y/standards' / row['path']
    assert sha(source) == row['sha256']
    copy(source, TARGET / row['path'])
stages = [
    (FIXED, 'submission-fix-02'),
    (LAB / 'coordinator/frozen/Y/first-delivery-01', 'first-delivery'),
]
for root, directory in stages:
    rows = json.loads((root / 'freeze-manifest.json').read_text(encoding='utf-8'))
    for row in rows:
        file = root / 'project' / row['path']
        assert sha(file) == row['sha256']
        copy(file, TARGET / directory / row['path'])
    copy(root / 'freeze-manifest.json', TARGET / (directory + '-manifest.json'))
for phase, prefix, directory in [
    ('first-review-01', 'review-output/round-01/', 'first-review/round-01'),
    ('recheck-02', 'review-output/round-02/', 'previous-review/round-02'),
]:
    root = LAB / 'coordinator/frozen/Y' / phase
    rows = json.loads((root / 'freeze-manifest.json').read_text(encoding='utf-8'))
    for row in rows:
        assert row['path'].startswith(prefix)
        source = root / 'project' / row['path']
        assert sha(source) == row['sha256']
        copy(source, TARGET / directory / row['path'][len(prefix):])
source_rows = json.loads((FIXED / 'project/delivery-fix-02/source-after.json').read_text(encoding='utf-8-sig'))
assert len(source_rows) == 138
for row in source_rows:
    source = FIXED / 'project' / row['path']
    assert sha(source) == row['sha256']
    copy(source, TARGET / row['path'])
baseline_rows = [row for row in protected_inputs[0][1] if row['path'].startswith('baseline/')]
assert len([row for row in baseline_rows if row['path'].startswith('baseline/code/')]) == 111
for row in baseline_rows:
    copy(PARENT / row['path'], TARGET / row['path'])
copy(LAB / 'review-Y/standards-manifest.json', TARGET / 'RECHECK-STANDARDS-MANIFEST.json')
(TARGET / 'review-output/round-03').mkdir(parents=True)
now = datetime.now(ZoneInfo('Asia/Shanghai')).isoformat()
note = f'''# Y原评审聊天round-03独立复验副本

准备观测：{now}。准确workdir：{TARGET}

沿原Y评审聊天，显式将每个命令workdir指定本副本；不另建首评或重计聊天。原首评608输入及round-02的1355输入保持，代码和证据不覆盖。

- 根138份源码/测试/工具/锁/声明：修后fix-02可运行只读副本。
- submission-fix-02/：1125份完整修后封存。submission-fix-02-manifest.json的path相对该目录。
- first-delivery/：原158首交付（first-delivery-manifest.json相对该目录）。
- first-review/round-01/：原98首评证据，首轮需修改不变。
- previous-review/round-02/：原110复验证据，F01/F02关闭，F03新P2未关闭，工具原稿补记/日志覆盖限制均保留。
- submission-fix-02/delivery-fix-02/source-before/及source-before.json：fix-01修前132源码；fix01-to-fix02.diff及变化清单是本次增量；另外两套累计差异同目录。
- baseline/code/：共同111份原源码，baseline/tools为原共同运行器。
- 根202份完整同版标准原字节保留；当前状态由本文件接续旧冻结/数字，勿修改它们。
- review-output/round-03/：新的复验报告/问题关闭或新发现/复现器/日志；runtime仅放本轮新虚构库/配置/浏览器和构建，依赖未安装/未复制。

RECHECK-INPUTS.json的files.path相对本副本、清单自排除；历史输出清单/说明中旧绝对路径只是来源，不按它外读。复制的工具运行前先核对路径/配置/秘密/输出消费，必要时另写本副本复现器。不要运行会覆盖送审证据或读取旧私有材料的工具。

只沿F03/E03核验接口带Z ISO8601和库存整数对应、三位毫秒/UTC跨日/北京时间、重复读取/拒绝/重启不改原值、两模式及F01/F02相关回归；前七迁移必须原字节保持。本轮不等于重新首评，不改首轮/round-02历史，复验通过方可独立关闭F03；没有新发现时不凑问题。

先核对操作者界面6.1sol/High/Full access，再正式复验。无子agent、不修产品、不Git暂存提交推送、不个人库/既有凭据/真实邮件/AutoDL、不外读主项目/其他条件/协调区。项目所有必要材料在本副本，无需回父目录。原同日边界11月30日00:00 +08:00保持，未完成则保存停止讨论。累计58点，未接受/整合/7天观察。

本文件只是材料使用说明，尚未实际复验或关闭问题。
'''
(TARGET / 'RECHECK-STATUS.md').write_text(note, encoding='utf-8')
files = [{'path': p.relative_to(TARGET).as_posix(), 'bytes': p.stat().st_size, 'sha256': sha(p)} for p in sorted(TARGET.rglob('*')) if p.is_file()]
payload = {'prepared_at': now, 'condition': 'Y', 'story': '2.1', 'round': 3, 'same_original_review_chat': True, 'baseline_commit': '7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5', 'standards_file_count': 202, 'fixed_source_file_count': 138, 'fixed_submission_count': 1125, 'first_delivery_count': 158, 'first_review_count': 98, 'previous_recheck_count': 110, 'baseline_code_count': 111, 'files': files, 'inventory_self_excluded': True, 'actual_recheck_started': False, 'private_runtime_or_environment_copied': False, 'other_condition_outputs_included': False}
(TARGET / 'RECHECK-INPUTS.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
(TARGET.parent / 'recheck-inputs.sha256').write_text(sha(TARGET / 'RECHECK-INPUTS.json')+'  project/RECHECK-INPUTS.json\n', encoding='utf-8')
assert all(sha(TARGET / row['path']) == row['sha256'] for row in files)
assert all(sha(project / row['path']) == row['sha256'] for project, rows in protected_inputs for row in rows)
report = {key: value for key, value in payload.items() if key != 'files'}
report.update({'path': str(TARGET), 'total_manifest_files': len(files), 'input_manifest_sha256': sha(TARGET / 'RECHECK-INPUTS.json'), 'old_608_and_1355_inputs_unchanged': True})
for root in [LAB / 'coordinator', MAIN / 'evidence/experiment-a/run-01/Y/repair-02']:
    (root / 'recheck-03-materials-ready-20261129.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print(json.dumps(report, ensure_ascii=False, indent=2))

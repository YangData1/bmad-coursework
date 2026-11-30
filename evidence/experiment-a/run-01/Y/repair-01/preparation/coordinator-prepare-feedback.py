from pathlib import Path
import hashlib
import json
import re
import shutil
from datetime import datetime
from zoneinfo import ZoneInfo

LAB = Path(r'D:\CourseLabs\ExperimentA\run-01')
MAIN = Path(r'D:\UserData\Documents\ChatGPT\软件工程项目')
Y = LAB / 'Y/project'
PACKET = Y / 'review-feedback/round-01'
ARCHIVE = MAIN / 'evidence/experiment-a/run-01/Y/repair-01/preparation'
PREP = MAIN / 'evidence/experiment-a/preparation-01'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def section(text, heading):
    start = text.index(heading)
    depth = len(heading) - len(heading.lstrip('#'))
    next_heading = re.search(r'(?m)^#{1,' + str(depth) + r'} ', text[start + len(heading):])
    end = start + len(heading) + next_heading.start() if next_heading else len(text)
    return text[start:end].rstrip()

assert not PACKET.exists() and not ARCHIVE.exists()
for condition in ['X', 'Y']:
    root = LAB / 'coordinator/frozen' / condition / 'first-review-01'
    rows = json.loads((root / 'freeze-manifest.json').read_text(encoding='utf-8'))
    assert all(sha(root / 'project' / row['path']) == row['sha256'] for row in rows)
y_delivery = LAB / 'coordinator/frozen/Y/first-delivery-01'
before = json.loads((y_delivery / 'freeze-manifest.json').read_text(encoding='utf-8'))
assert all(sha(Y / row['path']) == row['sha256'] for row in before), 'Original Y delivery changed before repair'

origin = LAB / 'coordinator/frozen/Y/first-review-01'
rows = json.loads((origin / 'freeze-manifest.json').read_text(encoding='utf-8'))
copied = []
for row in rows:
    prefix = 'review-output/round-01/'
    assert row['path'].startswith(prefix)
    rel = row['path'][len(prefix):]
    source = origin / 'project' / row['path']
    target = PACKET / rel
    assert target.resolve().is_relative_to(PACKET.resolve())
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    assert sha(target) == row['sha256']
    copied.append({'path': rel, 'sha256': row['sha256']})

standard = LAB / 'review-Y/standards'
standard_manifest = json.loads((LAB / 'review-Y/standards-manifest.json').read_text(encoding='utf-8-sig'))
expected = {row['path']: row['sha256'] for row in standard_manifest}
selected = [
    ('_bmad-output/planning-artifacts/epics.md', '### 故事2.1：'),
    ('_bmad-output/planning-artifacts/architecture/architecture-软件工程项目-2026-11-21/technical-contract.md', None),
    ('_bmad-output/project-context.md', None),
]
fragments = []
provenance = []
for rel, heading in selected:
    path = standard / rel
    assert sha(path) == expected[rel]
    text = path.read_text(encoding='utf-8-sig')
    if heading:
        full_heading = next(line for line in text.splitlines() if line.startswith(heading))
        snippets = [section(text, full_heading)]
    elif rel.endswith('technical-contract.md'):
        snippets = [
            '\n'.join(line for line in text.splitlines() if line.startswith(('| servers |', '| schema_migrations |'))),
            section(text, '### 3.1 每个请求的检查'),
            section(text, '### 3.2 三种变化与页面'),
            next(line for line in text.splitlines() if line.startswith('接口JSON固定含')),
        ]
    else:
        snippets = [section(text, '### PC-08 会话、CSRF与旧页内容'), section(text, '### PC-16 运行、数据维护与证据真实性')]
    fragments.append('来源标识：' + rel + '\n原完整文件SHA-256：' + sha(path) + '\n\n' + '\n\n'.join(snippets))
    provenance.append({'canonical_source_path': rel, 'full_source_sha256': sha(path), 'source_is_original_approved_review_standard': True, 'not_an_external_read_permission': True})
header = '''# Y自身问题的原契约摘录（修复阶段新增输入）

以下内容逐字摘自本条件首评已经使用的同版完整标准；不是新需求或为迁就实现降低的标准。原始路径仅是来源标识，不能据此访问主项目或其他评审目录。仅提供2.1及本组问题需要的原文，不含其他条件的代码、提示或结果。

本包是首评反馈后的新增材料，应单列记录；不能将修复后的交付描述为仍只获得初始口述需求。故事2.1完整当期AC用于防止修复破坏已测分支；未来登记/改名/启停/角色业务仍不实施。

'''
(PACKET / 'contract-excerpts.md').write_text(header + '\n\n---\n\n'.join(fragments) + '\n', encoding='utf-8')
(PACKET / 'contract-sources.json').write_text(json.dumps(provenance, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
now = datetime.now(ZoneInfo('Asia/Shanghai')).isoformat()
readme = f'''# Y首评反馈修复包

准备观测：{now}。仅是修复输入准备，尚未授权或执行实际修改。本包98份原证据逐字节来自Y自己的已封存首评，另提供对应批准契约摘录及来源摘要，不含另一条件新增材料。

先读report.md、findings.json、contract-excerpts.md及contract-sources.json；必要时读本包对应反例/原日志。packet-manifest.json的path相对本包。原outputs-manifest的path仍相对原评审project，只是保留原件，不应据其路径访问外部。复制到此的复现辅助器不能未经核对路径/秘密/启动方式就直接执行；需要时在Y自己的tools/runtime改成新的复现辅助器。

范围是Y21-F01/Y21-E01及Y21-F02/Y21-E02：补齐本故事初始对象字段/状态和操作前身份核实；沿原问题ID保留修前失败、修复、自检、重测。产品修复后是否关闭由原Y评审聊天决定。

已应用0001—0006迁移原字节和摘要保持，使用下一份新增迁移升级，验证空库及包含本轮虚构清单项的旧库、备份/重启/原ID及内容保持；不删库、不prepare覆盖、不编造历史字段。不要提前实现改名、启停或登记来补缺口。

原delivery/、runtime/y-source-baseline和本review-feedback包保持只读。修后交付另写delivery-fix-01/；不要直接运行会覆盖原delivery的旧打包器。需要打包工具时另写本阶段新工具。新清单明确基线→首交付→修后的差异关系，不能用原基线号代替修后实际文件摘要。

反馈阶段新增材料及其读取/澄清、有效投入/等待有实测才填，缺测留空；首轮需修改、原开发失败/修复与首评结果不回写，done前修复和done后返工分开。当前仍review/58点，无人工接受/整合或接受后7天观察。

只在原Y目录实施和使用本组虚构库/MockSMTP，不读原评审目录、协调区、主项目或其他条件；不读取个人库/配置/凭据，不真实发信、不操作AutoDL、不执行Git暂存提交推送，无子agent。新交付后停服务、回协调封存，再向原Y评审聊天提供独立修复副本复验。
'''
(PACKET / 'REPAIR-FEEDBACK-README.md').write_text(readme, encoding='utf-8')
inventory = [{'path': file.relative_to(PACKET).as_posix(), 'bytes': file.stat().st_size, 'sha256': sha(file)} for file in sorted(PACKET.rglob('*')) if file.is_file()]
payload = {'prepared_at': now, 'stage': 'Y post-first-review repair input', 'original_review_evidence_files': len(copied), 'files': inventory, 'self_excluded': ['packet-manifest.json', 'packet-manifest.sha256'], 'not_initial_oral_only_input': True, 'no_other_condition_output_included': True, 'actual_repair_started': False}
(PACKET / 'packet-manifest.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
(PACKET / 'packet-manifest.sha256').write_text(sha(PACKET / 'packet-manifest.json')+'  packet-manifest.json\n', encoding='utf-8')
ARCHIVE.mkdir(parents=True)
for name in ['REPAIR-FEEDBACK-README.md', 'contract-excerpts.md', 'contract-sources.json', 'packet-manifest.json', 'packet-manifest.sha256']:
    shutil.copyfile(PACKET / name, ARCHIVE / name)
report = {'prepared_at': now, 'packet': str(PACKET), 'original_Y_first_delivery_158_files_unchanged_before_repair': True, 'both_first_reviews_frozen': True, 'original_Y_review_evidence_files_copied': len(copied), 'new_contract_source_files': provenance, 'packet_manifest_file_count': len(inventory), 'packet_manifest_sha256': sha(PACKET / 'packet-manifest.json'), 'initial_experiment_results_unchanged': True, 'stage_input_changed_after_first_review': True, 'contains_other_condition_results': False, 'actual_repair_started_at': None, 'repair_authorization_message_pending_operator_send': True, 'accepted_points': 58}
for root in [ARCHIVE, LAB / 'coordinator']:
    (root / 'Y-repair-feedback-prepared-20261129.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
assert all(sha(PACKET / row['path']) == row['sha256'] for row in inventory)
assert all(sha(Y / row['path']) == row['sha256'] for row in before)
print(json.dumps({'prepared_at': now, 'packet': str(PACKET), 'original_evidence': len(copied), 'packet_files_before_self_manifest': len(inventory), 'actual_repair_started': False}, ensure_ascii=False, indent=2))

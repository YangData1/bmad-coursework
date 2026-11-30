"""Y修复阶段独立交付器；原delivery、反馈包及首阶段快照仅只读。"""

import csv
from datetime import datetime, timezone, timedelta
import difflib
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'delivery-fix-01'
STAGE = ROOT / 'runtime/fix-01'
BASELINE = '7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5'
SCOPES = ['backend/app', 'backend/migrations', 'backend/tests', 'frontend/src', 'frontend/tests', 'tools']
SELF = {'delivery-fix-01/SHA256-after.csv', 'delivery-fix-01/SHA256-after.csv.sha256'}


def now():
    stamp = datetime.now(timezone(timedelta(hours=8)))
    if stamp.date().isoformat() != '2026-11-29':
        raise RuntimeError('达到同日边界，停止。')
    return stamp.isoformat()


def safe(relative):
    path = (ROOT / relative).resolve()
    if not path.is_relative_to(ROOT):
        raise RuntimeError('本阶段交付路径越界，停止。')
    return path


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def load(relative):
    return json.loads(safe(relative).read_text(encoding='utf-8-sig'))


def output(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')


def files(scope):
    for directory, children, names in os.walk(safe(scope), followlinks=False):
        children[:] = sorted(x for x in children if x not in {'__pycache__', 'node_modules', '.venv', '.git', 'instance'}
                             and not (Path(directory) / x).is_symlink())
        for name in sorted(names):
            if name.endswith(('.pyc', '.pyo')) or name.startswith('.env'):
                continue
            yield safe(Path(directory) / name)


def record(path):
    raw = path.read_bytes()
    return {'path': path.relative_to(ROOT).as_posix(), 'bytes': len(raw), 'sha256': digest(raw)}


def write_csv(name, rows, fields=('path', 'bytes', 'sha256')):
    with (OUT / name).open('w', encoding='utf-8-sig', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader(); writer.writerows(rows)


def diff(relative, before, after):
    return ''.join(difflib.unified_diff(before.decode('utf-8-sig').splitlines(keepends=True),
        after.decode('utf-8-sig').splitlines(keepends=True),
        fromfile='a/' + relative if before else '/dev/null', tofile='b/' + relative))


def current_sources(before):
    paths = {safe(row['path']) for row in before}
    for scope in SCOPES:
        paths.update(files(scope))
    return sorted(paths)


def changes(before_rows):
    before = {row['path']: row for row in before_rows}
    baseline = {row['path']: row for row in csv.DictReader(safe('BASELINE-FILES.csv').open(encoding='utf-8-sig', newline=''))}
    incremental, cumulative, first_patch, all_patch, auxiliary = [], [], [], [], []
    current = current_sources(before_rows)
    after_rows = []
    for path in current:
        relative = path.relative_to(ROOT).as_posix()
        after = path.read_bytes(); sha = digest(after)
        snapshot = OUT / 'source-after' / relative
        snapshot.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, snapshot)
        after_rows.append({'path': relative, 'bytes': len(after), 'sha256': sha})
        old = before.get(relative)
        raw_before = safe('delivery-fix-01/source-before/' + relative).read_bytes() if old else b''
        if old and digest(raw_before) != old['sha256']:
            raise RuntimeError('修前原件摘要不符：' + relative)
        if old is None or sha != old['sha256']:
            incremental.append({'path': relative, 'status': 'modified' if old else 'added',
                'before_sha256': old['sha256'] if old else None, 'after_sha256': sha,
                'replacement': snapshot.relative_to(ROOT).as_posix()})
            first_patch.append(diff(relative, raw_before, after))
        if relative in baseline:
            expected = baseline[relative]['sha256']
            if sha == expected:
                continue
            original = safe('runtime/y-source-baseline/' + relative)
            base = original.read_bytes() if original.is_file() else raw_before
            if digest(base) != expected:
                base = base.replace(b'\r\n', b'\n')
            if digest(base) != expected:
                raise RuntimeError('共同基线原件摘要不符：' + relative)
            reference = 'common-baseline'
        elif relative == 'tools/lab_runtime.py':
            base = safe('runtime/y-source-baseline/tools/lab_runtime.py').read_bytes()
            expected = '4d5aa2feccbbc4e131f0ed8ee2c3071c762373939fe21e1d893a1e2ed9c16551'
            if digest(base) != expected:
                raise RuntimeError('原运行辅助器开工原件摘要不符')
            reference = 'session-start-auxiliary-snapshot-not-git-baseline'
            auxiliary.append(diff(relative, base, after))
        else:
            base, expected, reference = b'', None, 'added-since-common-baseline'
        cumulative.append({'path': relative, 'reference': reference, 'before_sha256': expected,
            'after_sha256': sha, 'replacement': snapshot.relative_to(ROOT).as_posix()})
        if relative != 'tools/lab_runtime.py':
            all_patch.append(diff(relative, base, after))
    output('incremental-changes.json', incremental)
    output('baseline-to-fixed-replacements.json', cumulative)
    output('source-after.json', after_rows)
    (OUT / 'first-delivery-to-fixed.diff').write_text(''.join(first_patch), encoding='utf-8', newline='\n')
    (OUT / 'baseline-to-fixed.diff').write_text(''.join(all_patch), encoding='utf-8', newline='\n')
    (OUT / 'baseline-auxiliary-to-fixed.diff').write_text(''.join(auxiliary), encoding='utf-8', newline='\n')
    return incremental, cumulative, after_rows


def protections(before):
    protected = load('delivery-fix-01/protected-before.json')
    for row in protected:
        if record(safe(row['path'])) != row:
            raise RuntimeError('封存保护原件变化：' + row['path'])
    checks = load('delivery-fix-01/migrations-rules-locks-verification.json')
    for row in checks:
        if record(safe(row['path']))['sha256'] != row['sha256']:
            raise RuntimeError('迁移/规则/锁变化：' + row['path'])
    source_before = {row['path']: row for row in before}
    for index in range(1, 7):
        path = next(safe('backend/migrations').glob(f'{index:04d}_*.sql'))
        relative = path.relative_to(ROOT).as_posix()
        assert digest(path.read_bytes()) == source_before[relative]['sha256']
    stop = load('delivery-fix-01/protection-and-stop.json')
    assert stop['listeners'] == 0 and stop['protected_mismatches'] == 0
    return protected


def reports():
    folder = OUT / 'checks'; folder.mkdir(exist_ok=True)
    for name in ['existing-v6-upgrade.json', 'prepare-result.json']:
        value = load('runtime/fix-01/' + name)
        assert value['result'] == 'passed'
        shutil.copyfile(STAGE / name, folder / name)
    edge = []
    for path in sorted((OUT / 'edge').glob('*.json')):
        value = json.loads(path.read_text(encoding='utf-8'))
        edge.append({'path': path.relative_to(ROOT).as_posix(), 'phase': value['phase'],
                     'result': value['result'], 'checks': len(value['checks']), 'failure': value.get('failure'), 'sha256': digest(path.read_bytes())})
    output('edge-summary.json', edge)
    for phase in ['demo', 'development', 'restart']:
        assert any(row['phase'] == phase and row['result'] == 'passed' for row in edge)
    return edge


def manifests(before, protected, sources):
    write_csv('SHA256-before.csv', sorted(before + protected, key=lambda row: row['path']))
    paths = {safe(row['path']) for row in sources + protected}
    paths.update(files('delivery-fix-01'))
    paths.update(files('runtime/fix-01/build'))
    paths.update(files('frontend/dist'))
    rows = [record(path) for path in sorted(paths) if path.relative_to(ROOT).as_posix() not in SELF]
    write_csv('SHA256-after.csv', rows)
    (OUT / 'SHA256-after.csv.sha256').write_text(digest((OUT / 'SHA256-after.csv').read_bytes()) + '  SHA256-after.csv\n', encoding='ascii')
    for row in rows:
        if record(safe(row['path'])) != row:
            raise RuntimeError('收口SHA-256复核失败：' + row['path'])
    assert (OUT / 'SHA256-after.csv.sha256').read_text().split()[0] == digest((OUT / 'SHA256-after.csv').read_bytes())
    return rows


def main():
    stamp = now()
    assert safe('BASELINE-ID.txt').read_text().strip() == BASELINE
    before = load('delivery-fix-01/source-before.json')
    protected = protections(before)
    incremental, cumulative, after = changes(before)
    edge = reports()
    suites = list(ET.parse(OUT / 'backend-regression.xml').getroot().iter('testsuite'))
    backend = {key: sum(int(suite.attrib.get(key, '0')) for suite in suites) for key in ['tests', 'failures', 'errors', 'skipped']}
    assert backend['failures'] == 0 and backend['errors'] == 0
    summaries = []
    for file in sorted((OUT / 'command-output').glob('*.log')):
        content = file.read_text(encoding='utf-8-sig')
        matched = {key: re.search(r'ℹ ' + key + r' (\d+)', content) for key in ['tests', 'pass', 'fail']}
        if all(matched.values()):
            summaries.append({key: int(value.group(1)) for key, value in matched.items()} | {'source': file.relative_to(OUT).as_posix()})
    frontend = summaries[-1]
    assert frontend['fail'] == 0
    output('runtime-exclusions.json', {'private_runtime_contents_copied_to_delivery': False,
        'excluded_without_content_read_for_packaging': [
            'runtime/fix-01/private-config*.json', 'runtime/fix-01/private-login*.json',
            'runtime/fix-01/edge-profile/**', 'runtime/fix-01/edge-cache/**', 'runtime/fix-01/temp/**',
            'runtime/fix-01/uv-cache/**', 'runtime/fix-01/npm-cache/**',
            'runtime/*.sqlite3及数据库备份原文件（交付只含脱敏升级结果及备份摘要）',
            'runtime/private-*及其他旧阶段私有运行资料'],
        'preserved_failed_fixture': 'runtime/fix-01/browser.sqlite3（首次prepare失败，未覆盖/删除）',
        'current_fixture': 'runtime/fix-01/browser-attempt02.sqlite3',
        'dependency_installation': '本阶段未安装或升级依赖，沿用本组独立已安装环境'})
    result = {'finished_at': now(), 'started_at': load('delivery-fix-01/session.json')['started_at'],
        'chat_id': '', 'effective_effort': '', 'waiting': '', 'common_baseline': BASELINE,
        'modified_since_first_delivery': sum(row['status'] == 'modified' for row in incremental),
        'added_source_test_tool_files': sum(row['status'] == 'added' for row in incremental),
        'cumulative_replacement_count': len(cumulative), 'protected_files_unchanged': len(protected),
        'backend_regression': backend | {'source': 'backend-regression.xml', 'exclusion_note': '按约定忽略Git暂存模块并deselect指定原Git历史用例；命令及原输出另存'},
        'frontend_regression': frontend,
        'final_edge_evidence': [row for row in edge if row['result'] == 'passed'],
        'problems': {'Y21-F01': '已实施及开发自检，待独立round-02决定', 'Y21-F02': '已实施及开发自检，待独立round-02决定'},
        'first_review_conclusion': '需修改（原件不变）', 'independent_close': False, 'human_acceptance': None,
        'points': 58, 'seven_day_observation_started': False, 'strict_same_day_boundary_crossed': False}
    output('final-verification.json', result)
    artifact_paths = {path.relative_to(ROOT).as_posix() for path in files('delivery-fix-01')}
    artifact_paths.update('delivery-fix-01/' + name for name in ['artifact-paths.json', 'SHA256-before.csv', 'SHA256-after.csv', 'SHA256-after.csv.sha256'])
    output('artifact-paths.json', {'all_new_delivery_files': sorted(artifact_paths),
        'source_added_or_modified': incremental, 'note': '交付文件均为本阶段新增；完整字节由最终SHA256-after.csv校验；清单自摘要排除遵循标准自引用限制。'})
    with (OUT / 'commands.log').open('a', encoding='utf-8') as log:
        log.write('\n## ' + stamp + '\nuv run --frozen --no-sync python tools/y_fix01_evidence.py\n生成本阶段差异、原件/修后源码快照及全部新增证据路径；原封存保护复核通过，最后清单逐文件复算。\n')
    rows = manifests(before, protected, after)
    print(f'修复交付SHA-256核验通过：修改{result["modified_since_first_delivery"]}项，新增源码/测试/工具{result["added_source_test_tool_files"]}项，保护{len(protected)}项，最终清单{len(rows)}项。不代表独立关闭或人工接受。')


if __name__ == '__main__':
    main()

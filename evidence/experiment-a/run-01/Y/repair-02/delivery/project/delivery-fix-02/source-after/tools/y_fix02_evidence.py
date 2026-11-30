"""F03独立打包器；仅写delivery-fix-02，不读/打包运行私密资料。"""

import csv
from datetime import datetime, timezone, timedelta
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'delivery-fix-02'
BASELINE = '7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5'
SCOPES = ['backend/app', 'backend/migrations', 'backend/tests', 'frontend/src', 'frontend/tests', 'tools']
SELF = {'delivery-fix-02/SHA256-after.csv', 'delivery-fix-02/SHA256-after.csv.sha256'}


def now():
    stamp = datetime.now(timezone(timedelta(hours=8)))
    if stamp.date().isoformat() != '2026-11-29':
        raise RuntimeError('达到同日边界，停止。')
    return stamp.isoformat()


def safe(value):
    path = (ROOT / value).resolve()
    if not path.is_relative_to(ROOT):
        raise RuntimeError('路径越界，停止。')
    return path


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(relative):
    return json.loads(safe(relative).read_text(encoding='utf-8-sig'))


def output(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')


def files(scope):
    for folder, children, names in os.walk(safe(scope), followlinks=False):
        children[:] = sorted(x for x in children if x not in {'__pycache__', 'node_modules', '.venv', '.git', 'instance'}
                             and not (Path(folder) / x).is_symlink())
        for name in sorted(names):
            if not name.endswith(('.pyc', '.pyo')) and not name.startswith('.env'):
                yield safe(Path(folder) / name)


def record(path):
    raw = path.read_bytes()
    return {'path': path.relative_to(ROOT).as_posix(), 'bytes': len(raw), 'sha256': sha(raw)}


def write_csv(name, rows):
    with (OUT / name).open('w', encoding='utf-8-sig', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=['path', 'bytes', 'sha256'])
        writer.writeheader(); writer.writerows(rows)


def difference(relative, before, after):
    return ''.join(difflib.unified_diff(before.decode('utf-8-sig').splitlines(keepends=True),
        after.decode('utf-8-sig').splitlines(keepends=True),
        fromfile='a/' + relative if before else '/dev/null', tofile='b/' + relative))


def protect(before, protected):
    for row in protected:
        assert record(safe(row['path'])) == row, '封存件改变：' + row['path']
    stop = load('delivery-fix-02/protection-and-stop.json')
    assert stop['listeners'] == 0 and stop['protected_mismatches'] == 0
    for row in stop['migrations_rules_locks']:
        assert record(safe(row['path'])) == row
    mapping = {row['path']: row for row in before}
    # 时间表示修复不允许迁移、库存操作、授权机制或数据层跟随变化。
    for path in list(safe('backend/migrations').glob('*.sql')) + [safe('backend/app/data/servers.py'), safe('backend/app/services/auth.py'), safe('frontend/src/auth.js')]:
        relative = path.relative_to(ROOT).as_posix()
        assert record(path) == mapping[relative], '受保护实现改变：' + relative


def snapshots_and_diffs(before):
    current = {safe(row['path']) for row in before}
    for scope in SCOPES:
        current.update(files(scope))
    old = {row['path']: row for row in before}
    first = {row['path']: row for row in load('delivery-fix-01/source-before.json')}
    baseline = {row['path']: row for row in csv.DictReader(safe('BASELINE-FILES.csv').open(encoding='utf-8-sig', newline=''))}
    sources, delta, cumulative, base_list = [], [], [], []
    patches = {'fix01-to-fix02.diff': [], 'first-delivery-to-fixed.diff': [], 'baseline-to-fixed.diff': [], 'baseline-auxiliary-to-fixed.diff': []}
    for path in sorted(current):
        relative = path.relative_to(ROOT).as_posix()
        raw = path.read_bytes(); current_sha = sha(raw)
        sources.append({'path': relative, 'bytes': len(raw), 'sha256': current_sha})
        copy = OUT / 'source-after' / relative
        copy.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(path, copy)
        for mapping, prefix, table, patchname in [
            (old, 'delivery-fix-02/source-before/', delta, 'fix01-to-fix02.diff'),
            (first, 'delivery-fix-01/source-before/', cumulative, 'first-delivery-to-fixed.diff'),
        ]:
            previous = mapping.get(relative)
            prior_raw = safe(prefix + relative).read_bytes() if previous else b''
            if previous:
                assert sha(prior_raw) == previous['sha256']
            if previous is None or previous['sha256'] != current_sha:
                table.append({'path': relative, 'status': 'modified' if previous else 'added',
                    'before_sha256': previous['sha256'] if previous else None, 'after_sha256': current_sha,
                    'replacement': copy.relative_to(ROOT).as_posix()})
                patches[patchname].append(difference(relative, prior_raw, raw))
        if relative in baseline:
            expected = baseline[relative]['sha256']
            if current_sha == expected:
                continue
            original = safe('runtime/y-source-baseline/' + relative)
            base = original.read_bytes() if original.is_file() else safe('delivery-fix-01/source-before/' + relative).read_bytes()
            if sha(base) != expected:
                base = base.replace(b'\r\n', b'\n')
            assert sha(base) == expected, relative
            reference, patchname = 'common-baseline', 'baseline-to-fixed.diff'
        elif relative == 'tools/lab_runtime.py':
            base = safe('runtime/y-source-baseline/tools/lab_runtime.py').read_bytes()
            expected = '4d5aa2feccbbc4e131f0ed8ee2c3071c762373939fe21e1d893a1e2ed9c16551'
            assert sha(base) == expected
            reference, patchname = 'first-session-start-auxiliary-snapshot', 'baseline-auxiliary-to-fixed.diff'
        else:
            base, expected = b'', None
            reference, patchname = 'added-since-common-baseline', 'baseline-to-fixed.diff'
        base_list.append({'path': relative, 'reference': reference, 'before_sha256': expected,
                          'after_sha256': current_sha, 'replacement': copy.relative_to(ROOT).as_posix()})
        patches[patchname].append(difference(relative, base, raw))
    for name, chunks in patches.items():
        (OUT / name).write_text(''.join(chunks), encoding='utf-8', newline='\n')
    output('fix01-to-fix02-changes.json', delta)
    output('first-delivery-to-fixed-changes.json', cumulative)
    output('baseline-to-fixed-changes.json', base_list)
    output('source-after.json', sources)
    return sources, delta, cumulative, base_list


def evidence():
    stage = safe('runtime/fix-02')
    checks = OUT / 'checks'; checks.mkdir(exist_ok=True)
    http = []
    for path in sorted(stage.glob('http-*.json')):
        data = json.loads(path.read_text(encoding='utf-8'))
        if data['phase'] == 'pre':
            assert data['iso_contract_satisfied'] is False and data['api_type'] == 'int'
        else:
            assert data['iso_contract_satisfied'] and data['api_type'] == 'str'
            assert data['database_row_unchanged'] and data['repeat_reads_equal'] and data['duplicate_status'] == 409
            assert all(row['current_api_value'] == row['expected_iso'] and row['unchanged_storage'] for row in data['previous_records_preserved'])
        assert data['storage_type_integer'] and data['blocked_events'] == []
        # 仅复制已知结构的脱敏HTTP响应/单一服务器行，不复制私有运行资料。
        shutil.copyfile(path, checks / path.name)
        http.append({'path': path.relative_to(ROOT).as_posix(), 'phase': data['phase'],
            'iso_contract_satisfied': data['iso_contract_satisfied'], 'api_type': data['api_type'],
            'database_ms': data['database']['updated_at'], 'api_value': data['create_response']['body']['data']['server']['updated_at'], 'sha256': sha(path.read_bytes())})
    assert {row['phase'] for row in http} == {'pre', 'demo', 'development', 'restart'}
    edge = []
    for path in sorted((stage / 'edge').glob('*.json')):
        data = json.loads(path.read_text(encoding='utf-8'))
        edge.append({'path': path.relative_to(ROOT).as_posix(), 'phase': data['phase'],
                     'result': data['result'], 'checks': len(data['checks']), 'sha256': sha(path.read_bytes())})
    assert all(any(row['phase'] == phase and row['result'] == 'passed' for row in edge) for phase in ['demo', 'development', 'restart'])
    output('http-summary.json', http); output('edge-summary.json', edge)
    prepare = load('runtime/fix-02/prepare-result.json')
    assert prepare['result'] == 'passed' and prepare['existing_credentials_read'] is False
    shutil.copyfile(stage / 'prepare-result.json', checks / 'prepare-result.json')
    suites = list(ET.parse(OUT / 'backend-regression.xml').getroot().iter('testsuite'))
    backend = {key: sum(int(suite.attrib.get(key, '0')) for suite in suites) for key in ['tests', 'failures', 'errors', 'skipped']}
    assert backend['failures'] == backend['errors'] == 0
    front = []
    for path in sorted((OUT / 'command-output').glob('*.log')):
        content = path.read_text(encoding='utf-8-sig')
        groups = {key: re.search(r'ℹ ' + key + r' (\d+)', content) for key in ['tests', 'pass', 'fail']}
        if all(groups.values()):
            front.append({key: int(value.group(1)) for key, value in groups.items()} | {'source': path.relative_to(OUT).as_posix()})
    assert front[-1]['fail'] == 0
    return backend, front[-1], http, edge


def manifests(before, protected, after):
    write_csv('SHA256-before.csv', sorted(before + protected, key=lambda row: row['path']))
    included = {safe(row['path']) for row in after + protected}
    included.update(files('delivery-fix-02'))
    included.update(files('runtime/fix-02/build'))
    included.update(files('runtime/fix-02/edge'))
    # 仅非私有HTTP/准备报告；数据库、配置/登录/收件箱/浏览器/缓存不扫描或读取。
    included.update(safe('runtime/fix-02').glob('http-*.json'))
    included.add(safe('runtime/fix-02/prepare-result.json'))
    rows = [record(path) for path in sorted(included) if path.relative_to(ROOT).as_posix() not in SELF]
    write_csv('SHA256-after.csv', rows)
    (OUT / 'SHA256-after.csv.sha256').write_text(sha((OUT / 'SHA256-after.csv').read_bytes()) + '  SHA256-after.csv\n', encoding='ascii')
    for row in rows:
        assert record(safe(row['path'])) == row, row['path']
    assert (OUT / 'SHA256-after.csv.sha256').read_text().split()[0] == sha((OUT / 'SHA256-after.csv').read_bytes())
    return rows


def main():
    at = now()
    assert safe('BASELINE-ID.txt').read_text().strip() == BASELINE
    before, protected = load('delivery-fix-02/source-before.json'), load('delivery-fix-02/protected-before.json')
    protect(before, protected)
    after, delta, cumulative, base_list = snapshots_and_diffs(before)
    backend, frontend, http, edge = evidence()
    output('runtime-exclusions.json', {'private_contents_read_for_packaging': False,
        'excluded_without_read': ['runtime/fix-02/*.sqlite3及数据库原文件', 'runtime/fix-02/private-*.json',
            'runtime/fix-02/edge-profile/**', 'runtime/fix-02/edge-cache/**', 'runtime/fix-02/temp/**',
            'runtime/fix-02/uv-cache/**', 'runtime/fix-02/npm-cache/**', '旧阶段运行私有资料/缓存/浏览器'],
        'public_runtime_whitelist': ['runtime/fix-02/build/**', 'runtime/fix-02/edge/*.json及*.png',
                                    'runtime/fix-02/http-*.json', 'runtime/fix-02/prepare-result.json']})
    output('final-verification.json', {'started_at': load('delivery-fix-02/session.json')['started_at'], 'finished_at': now(),
        'chat_id': '', 'personal_effort': '', 'waiting': '', 'baseline_reference': BASELINE,
        'stage': '原Y开发聊天后续修复，非done后返工，聊天计数不增加',
        'finding': 'Y21-F03/Y21-E03', 'developer_self_check': 'passed', 'independent_close': False,
        'previous_F01_F02': 'round-02已独立关闭，原结论保持',
        'points': 58, 'human_acceptance': None, 'seven_day_observation_started': False,
        'protected_files_unchanged': len(protected), 'migrations_0001_0007_unchanged': True,
        'fix01_to_fix02': {'modified': sum(row['status'] == 'modified' for row in delta), 'added': sum(row['status'] == 'added' for row in delta)},
        'first_delivery_to_fixed_count': len(cumulative), 'baseline_to_fixed_count': len(base_list),
        'backend': backend | {'source': 'backend-regression.xml', 'exclusion': 'ignore Git暂存模块并deselect原Git历史用例，非全量通过'},
        'frontend': frontend, 'http': http, 'edge': edge,
        'remaining': '原Y评审聊天独立round-03尚未执行，不能称同日独立通过'})
    paths = {path.relative_to(ROOT).as_posix() for path in files('delivery-fix-02')}
    paths.update('delivery-fix-02/' + name for name in ['artifact-paths.json', 'SHA256-before.csv', 'SHA256-after.csv', 'SHA256-after.csv.sha256'])
    output('artifact-paths.json', {'new_delivery_files': sorted(paths), 'all_source_changes': delta,
        'runtime_evidence': '完整路径及内容摘要见SHA256-after.csv，截图/构建按授权保留runtime/fix-02，不移动旧输出'})
    with (OUT / 'commands.log').open('a', encoding='utf-8') as file:
        file.write('\n## ' + at + '\nuv run --frozen --no-sync python tools/y_fix02_evidence.py\n本阶段独立差异/快照/证据清单生成；保护原件及实测结果检查通过；最后逐文件SHA-256复算。\n')
    rows = manifests(before, protected, after)
    print(f'F03修复交付生成并核验：源码{len(after)}项，增量{len(delta)}项，保护{len(protected)}项，最终摘要{len(rows)}项；待独立round-03。')


if __name__ == '__main__':
    main()

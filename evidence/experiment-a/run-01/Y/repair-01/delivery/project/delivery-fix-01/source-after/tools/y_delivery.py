"""在本Y目录生成可复现差异及SHA-256清单；不使用Git历史/远程。"""

import csv
from datetime import datetime, timedelta, timezone
import difflib
import hashlib
import json
import os
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'delivery'
ORIGINAL = ROOT / 'runtime/y-source-baseline'
BASELINE = '7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5'
SELF_FILES = {'delivery/SHA256SUMS.csv', 'delivery/SHA256SUMS.csv.sha256'}
SCOPES = ['backend/app', 'backend/migrations', 'backend/tests', 'frontend/src', 'frontend/tests', 'tools']


def timestamp():
    stamp = datetime.now(timezone(timedelta(hours=8)))
    if stamp.date().isoformat() != '2026-11-29':
        raise RuntimeError('已跨过北京时间同日边界，停止交付。')
    return stamp.isoformat()


def safe(path):
    path = path.resolve()
    if not path.is_relative_to(ROOT):
        raise RuntimeError('交付路径越界，停止。')
    return path


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def paths(scope):
    for folder, directories, files in os.walk(safe(ROOT / scope), followlinks=False):
        directories[:] = sorted(d for d in directories if d not in {'__pycache__', 'node_modules', '.venv', 'instance'}
                                 and not (Path(folder) / d).is_symlink())
        for name in sorted(files):
            if name.startswith('.env') or name.endswith(('.pyc', '.pyo')):
                continue
            yield safe(Path(folder) / name)


def write_csv(name, fields, rows):
    with (OUT / name).open('w', encoding='utf-8-sig', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def diff(relative, before, after, *, added=False):
    return ''.join(difflib.unified_diff(before.decode('utf-8-sig').splitlines(keepends=True),
        after.decode('utf-8-sig').splitlines(keepends=True),
        fromfile='/dev/null' if added else 'a/' + relative, tofile='b/' + relative))


def source_changes():
    records = list(csv.DictReader((ROOT / 'BASELINE-FILES.csv').open(encoding='utf-8-sig', newline='')))
    rows, patch, auxiliary = [], [], []
    known = set()
    for record in records:
        relative = record['path']; known.add(relative)
        file = safe(ROOT / relative)
        if not file.is_file():
            raise RuntimeError('基线文件缺失：' + relative)
        after = file.read_bytes()
        sha = digest(after)
        original = safe(ORIGINAL / relative)
        before = original.read_bytes() if original.is_file() else after
        if digest(before) != record['sha256']:
            before = before.replace(b'\r\n', b'\n')
        if digest(before) != record['sha256']:
            raise RuntimeError('缺少可验证的共同基线原件：' + relative)
        if sha == record['sha256']:
            status = 'unchanged'
        elif after.replace(b'\r\n', b'\n') == before:
            status = 'line-endings-only'
        else:
            status = 'modified'
            patch.append(diff(relative, before, after))
        rows.append({'path': relative, 'status': status, 'reference': 'common-baseline',
                     'before_sha256': record['sha256'], 'sha256': sha, 'bytes': len(after)})
    for scope in SCOPES:
        for file in paths(scope):
            relative = file.relative_to(ROOT).as_posix()
            if relative in known:
                continue
            known.add(relative)
            after = file.read_bytes()
            original = safe(ORIGINAL / relative)
            if original.is_file():
                before = original.read_bytes()
                assert relative == 'tools/lab_runtime.py'
                assert digest(before) == '4d5aa2feccbbc4e131f0ed8ee2c3071c762373939fe21e1d893a1e2ed9c16551'
                status, reference = 'modified-auxiliary', 'verified-session-start-snapshot'
                auxiliary.append(diff(relative, before, after))
            else:
                before = b''
                status, reference = 'added', 'new-in-Y'
                patch.append(diff(relative, before, after, added=True))
            rows.append({'path': relative, 'status': status, 'reference': reference,
                         'before_sha256': digest(before) if before else '', 'sha256': digest(after), 'bytes': len(after)})
    (OUT / 'baseline.diff').write_text(''.join(patch), encoding='utf-8', newline='\n')
    (OUT / 'auxiliary.diff').write_text(''.join(auxiliary), encoding='utf-8', newline='\n')
    fields = ['path', 'status', 'reference', 'before_sha256', 'sha256', 'bytes']
    write_csv('source-files.csv', fields, sorted(rows, key=lambda row: row['path']))
    write_csv('changes.csv', fields, sorted((row for row in rows if row['status'] not in {'unchanged', 'line-endings-only'}), key=lambda row: row['path']))
    return rows


def artifacts():
    checks = OUT / 'checks'
    checks.mkdir(exist_ok=True)
    reports = [ROOT / 'runtime' / name for name in ['y-http-create-result.json', 'y-http-restart-result.json', 'y-migration-result.json']]
    reports.append(sorted((ROOT / 'runtime').glob('smoke-*/result.json'))[-1])
    for report in reports:
        data = json.loads(safe(report).read_text(encoding='utf-8'))
        assert data['result'] == 'passed'
        name = 'existing-business-smoke.json' if report.name == 'result.json' else report.name
        shutil.copyfile(report, checks / name)


def runtime_inventory():
    rows = []
    for file in paths('runtime'):
        relative = file.relative_to(ROOT).as_posix()
        if file.name.startswith('private-') or 'inbox' in file.name:
            rows.append({'path': relative, 'bytes': file.stat().st_size, 'sha256': '', 'classification': 'private-runtime-excluded-no-content-read'})
        else:
            raw = file.read_bytes()
            rows.append({'path': relative, 'bytes': len(raw), 'sha256': digest(raw), 'classification': 'local-generated-runtime'})
    write_csv('runtime-files.csv', ['path', 'bytes', 'sha256', 'classification'], rows)


def manifests(source_rows):
    files = {safe(ROOT / row['path']) for row in source_rows}
    files.update(paths('delivery'))
    files.update(paths('frontend/dist'))
    files.update(safe(ROOT / name) for name in ['BASELINE-ID.txt', 'BASELINE-FILES.csv', 'RUN-BASELINE.txt'])
    rows = []
    for file in sorted(files):
        relative = file.relative_to(ROOT).as_posix()
        if relative in SELF_FILES:
            continue
        raw = file.read_bytes()
        rows.append({'path': relative, 'bytes': len(raw), 'sha256': digest(raw)})
    write_csv('SHA256SUMS.csv', ['path', 'bytes', 'sha256'], rows)
    (OUT / 'SHA256SUMS.csv.sha256').write_text(digest((OUT / 'SHA256SUMS.csv').read_bytes()) + '  SHA256SUMS.csv\n', encoding='ascii')
    return rows


def verify(rows):
    for row in rows:
        assert digest(safe(ROOT / row['path']).read_bytes()) == row['sha256'], row['path']
    assert (OUT / 'SHA256SUMS.csv.sha256').read_text().split()[0] == digest((OUT / 'SHA256SUMS.csv').read_bytes())


def main():
    stamp = timestamp()
    assert (ROOT / 'BASELINE-ID.txt').read_text().strip() == BASELINE
    with (OUT / 'commands.log').open('a', encoding='utf-8') as log:
        log.write('\n## ' + stamp + '\nuv run --frozen python tools/y_delivery.py\n生成并验证差异及哈希清单；此命令为交付终结命令，不再使用长驻Tee日志。\n')
    source_rows = source_changes()
    artifacts()
    runtime_inventory()
    first = manifests(source_rows)
    verify(first)
    status = {'observed_at': timestamp(), 'common_baseline': BASELINE,
              'modified_baseline_files': sum(row['status'] == 'modified' for row in source_rows),
              'modified_auxiliary_files': sum(row['status'] == 'modified-auxiliary' for row in source_rows),
              'added_source_or_test_or_tool_files': sum(row['status'] == 'added' for row in source_rows),
              'manifest_verification': 'passed', 'independent_review': False, 'human_acceptance': None}
    (OUT / 'final-verification.json').write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding='utf-8')
    with (OUT / 'commands.log').open('a', encoding='utf-8') as log:
        log.write('交付文件生成及首轮哈希核验通过；最终清单纳入本结果后再次只读核验。\n')
    rows = manifests(source_rows)
    verify(rows)
    print(f'交付差异及SHA-256核验通过：基线修改{status["modified_baseline_files"]}，辅助器修改{status["modified_auxiliary_files"]}，新增源码/测试/工具{status["added_source_or_test_or_tool_files"]}，交付清单{len(rows)}项。')


if __name__ == '__main__':
    main()

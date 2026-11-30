import difflib
import hashlib
import json
from pathlib import Path

ROOT = Path.cwd().resolve()
assert str(ROOT).lower() == r'D:\CourseLabs\ExperimentA\run-01\integration-copy-review\project'.lower()
OUT = ROOT / 'review-output/copy-round-01'
reads = []

def raw(path):
    p = ROOT / path
    assert p.resolve().is_relative_to(ROOT)
    assert not p.is_symlink()
    reads.append(path)
    return p.read_bytes()

def js(path):
    return json.loads(raw(path).decode('utf-8-sig'))

def sha(b):
    return hashlib.sha256(b).hexdigest()

def mapping(path):
    rows = js(path)
    assert len(rows) == len({r['path'].casefold() for r in rows})
    return {r['path']: r for r in rows}

before = mapping('PREVIOUS-PRODUCT-MANIFEST.json')
after = mapping('PRODUCT-MANIFEST.json')
submitted_before = mapping('submission/copy-closeout-01/product-before-manifest.json')
submitted_after = mapping('submission/copy-closeout-01/product-manifest.json')
standards = mapping('REVIEW-STANDARDS-MANIFEST.json')
old_standards = mapping('submission/copy-closeout-01/standards-manifest.json')
baseline = mapping('baseline/SOURCE-MANIFEST.json')
assert before == submitted_before
assert after == submitted_after
assert before.keys() == after.keys() and len(after) == 134
changes = [p for p in after if after[p] != before[p]]
assert changes == ['frontend/src/views/AccountView.vue']
current_checks = []
for path, row in after.items():
    data = raw(path)
    assert len(data) == row['bytes'] and sha(data) == row['sha256'], path
    current_checks.append({'path': path, 'sha256': sha(data), 'bytes': len(data), 'matches_before': row == before[path]})
assert len(standards) == len(old_standards) == 202
for path, row in standards.items():
    data = raw(path)
    assert sha(data) == row['sha256'] == old_standards[path]['sha256'], path
    assert len(data) == row['bytes']
assert len(baseline) == 111
for path, row in baseline.items():
    data = raw('baseline/code/' + path)
    assert sha(data) == row['sha256'] and len(data) == row['bytes'], path

path = changes[0]
preimage = raw('submission/copy-closeout-01/before/' + path)
current = raw(path)
assert sha(preimage) == before[path]['sha256'] and len(preimage) == before[path]['bytes']
old = '当前可从管理入口审核成员申请、撤销普通成员资格；服务器管理、管理员任免和主管理员交接尚未交付。'.encode()
new = '可从管理入口审核成员申请、核对成员关联、撤销普通成员资格和新增服务器清单项。'.encode()
assert preimage.count(old) == 2 and current.count(new) == 2
assert preimage.replace(old, new) == current
assert raw('baseline/code/' + path) == preimage
copy_diff = ''.join(difflib.unified_diff(preimage.decode().splitlines(keepends=True), current.decode().splitlines(keepends=True), fromfile='a/' + path, tofile='b/' + path))
assert copy_diff == raw('submission/copy-closeout-01/copy-only.review-LF.diff').decode()
(OUT / 'independent-copy.review-LF.diff').write_text(copy_diff, encoding='utf-8', newline='\n')

all_paths = sorted(baseline.keys() | after.keys())
pieces = {}
actual_changed = []
for path in all_paths:
    old_bytes = raw('baseline/code/' + path) if path in baseline else b''
    new_bytes = raw(path) if path in after else b''
    if old_bytes == new_bytes:
        continue
    actual_changed.append(path)
    pieces[path] = ''.join(difflib.unified_diff(old_bytes.decode().splitlines(keepends=True), new_bytes.decode().splitlines(keepends=True), fromfile='a/' + path if path in baseline else '/dev/null', tofile='b/' + path if path in after else '/dev/null'))
supplied = raw('submission/cumulative.review-LF.diff').decode()
blocks = {}
lines = supplied.splitlines(keepends=True)
starts = [i for i, line in enumerate(lines) if line.startswith('--- ')]
for i, start in enumerate(starts):
    end = starts[i + 1] if i + 1 < len(starts) else len(lines)
    header = lines[start + 1].strip()
    assert header.startswith('+++ b/')
    path = header[len('+++ b/'):]
    assert path not in blocks
    blocks[path] = ''.join(lines[start:end])
if blocks != pieces:
    mismatches = {p: {'supplied_head': blocks.get(p, '')[:250], 'generated_head': pieces.get(p, '')[:250], 'supplied_chars': len(blocks.get(p, '')), 'generated_chars': len(pieces.get(p, '')), 'delta': ''.join(difflib.unified_diff(blocks.get(p, '').splitlines(True), pieces.get(p, '').splitlines(True)))[:4000]} for p in blocks.keys() | pieces.keys() if blocks.get(p) != pieces.get(p)}
    (OUT / 'cumulative-diagnostic.json').write_text(json.dumps(mismatches, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(mismatches, ensure_ascii=False, indent=2))
    raise SystemExit(2)
paths_index = js('submission/cumulative-paths.json')
assert {r['path'] for r in paths_index} == set(actual_changed)
(OUT / 'independent-cumulative.review-LF.diff').write_text(''.join(pieces.values()), encoding='utf-8', newline='\n')
lock = js('frontend/package-lock.json')
result = {
    'product_paths': 134, 'changed_product_paths': changes, 'other_products_identical_to_before': 133,
    'standards_original_sha_matches': 202, 'baseline_sources_verified': 111,
    'preimage': {'bytes': len(preimage), 'sha256': sha(preimage)},
    'current': {'bytes': len(current), 'sha256': sha(current)},
    'exact_raw_bytes_equal_after_only_two_text_replacements': True,
    'script_conditions_structure_style_permission_bytes_unchanged': True,
    'copy_diff_matches_independent_generation': True,
    'cumulative_changed_paths': actual_changed, 'cumulative_changed_count': len(actual_changed),
    'cumulative_diff_all_blocks_match_independent_generation': True,
    'lf_diff_byte_replay_claimed': False,
    'lockfile_version': lock['lockfileVersion'], 'lock_package_entries': len(lock['packages']),
    'product_checks': current_checks,
    'read_paths': sorted(set(reads)),
}
(OUT / 'mechanical-check.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({k: v for k, v in result.items() if k not in ('read_paths', 'product_checks', 'cumulative_changed_paths')}, ensure_ascii=False, indent=2))


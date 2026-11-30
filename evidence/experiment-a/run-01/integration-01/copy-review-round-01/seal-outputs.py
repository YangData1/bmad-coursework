import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone, timedelta

root = Path.cwd().resolve()
assert str(root).lower() == r'D:\CourseLabs\ExperimentA\run-01\integration-copy-review\project'.lower()
out = root / 'review-output/copy-round-01'
def digest(path):
    b = path.read_bytes()
    return {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}
def js(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))
initial = js(out / 'initial-index.json')
index = js(root / 'REVIEW-INPUTS.json')
assert digest(root / 'REVIEW-INPUTS.json') == {k: initial[k] for k in ('bytes', 'sha256')}
for row in index['files']:
    path = root / row['path']
    assert path.resolve().is_relative_to(root)
    assert digest(path) == {k: row[k] for k in ('bytes', 'sha256')}, row['path']
recheck = {'recorded_at': datetime.now(timezone(timedelta(hours=8))).isoformat(), 'protected_count': len(index['files']), 'all_match': True, 'index': digest(root / 'REVIEW-INPUTS.json'), 'purpose': '输出封存前再次只读重算全部保护输入及索引自身；未改变input-end原记录。'}
(out / 'seal-input-recheck.json').write_text(json.dumps(recheck, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
for path in out.rglob('*.json'):
    if path.name != 'outputs-manifest.json':
        js(path)
assert js(out / 'findings.json')['conclusion'] == '通过'
assert js(out / 'input-end.json')['all_match']
assert js(out / 'frontend-test-summary.json')['summary']['pass'] == '292'
assert js(out / 'frontend-build.json')['exit_code'] == 0
excluded = {'outputs-manifest.json', 'outputs-manifest.sha256'}
files = []
for path in sorted(out.rglob('*')):
    if path.is_file() and path.relative_to(out).as_posix() not in excluded:
        assert not path.is_symlink()
        files.append({'path': path.relative_to(out).as_posix(), **digest(path)})
manifest = {'condition': 'integration-copy-closeout', 'round': 'copy-round-01', 'root': 'review-output/copy-round-01', 'files': files, 'file_count': len(files), 'exclusions': sorted(excluded), 'self_reference_policy': '清单及侧SHA排除自引用；侧SHA核验清单本身。runtime依赖/cache不作为公开输出收录，构建三文件已复制至build-artifacts并纳入。'}
manifest_path = out / 'outputs-manifest.json'
manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
sha = digest(manifest_path)['sha256']
(out / 'outputs-manifest.sha256').write_text(sha + '  outputs-manifest.json\n', encoding='ascii')
assert js(manifest_path)['file_count'] == len(files)
for row in js(manifest_path)['files']:
    assert digest(out / row['path']) == {k: row[k] for k in ('bytes', 'sha256')}
assert (out / 'outputs-manifest.sha256').read_text().split()[0] == digest(manifest_path)['sha256']
print(json.dumps({'output_file_count': len(files), 'outputs_manifest_sha256': sha, 'output_hashes_verified': True, 'protected_inputs_rechecked': len(index['files']), 'input_index_sha256': recheck['index']['sha256'], 'input_unchanged': True}, indent=2))

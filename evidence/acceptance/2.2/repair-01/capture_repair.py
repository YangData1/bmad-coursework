"""本次修复完整交付：复用只读Git采集，保留原交付/原评审；单列修复增量。"""
from datetime import datetime, timezone, timedelta
import difflib
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'scripts'))
import capture_usage_registration_delivery as capture


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    preflight = json.loads((HERE / 'preflight.json').read_text(encoding='utf-8'))
    for entry in preflight['protected_prior_evidence']:
        assert sha(ROOT / entry['path']) == entry['sha256'], entry['path']
    index = ROOT / subprocess.check_output(['git', 'rev-parse', '--git-path', 'index'], cwd=ROOT, text=True).strip()
    assert sha(index) == preflight['index_sha256']
    capture.OUTPUT = HERE / 'delivery'
    capture.main()  # 不改原evidence/acceptance/2.2/delivery，也不写索引。
    manifest_path = capture.OUTPUT / 'manifest.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    before_hashes = {entry['path']: entry['sha256'] for entry in preflight['source_files']}
    source_changes = [entry for entry in manifest['source_files'] if before_hashes.get(entry['path']) != entry['sha256']]
    all_changes = source_changes + [dict(path=p.relative_to(ROOT).as_posix()) for p in
        [ROOT / 'README.md', ROOT / 'decision-log.md', ROOT / '_bmad-output/implementation-artifacts/spec-2-2-create-own-registration.md']]
    chunks = []
    for entry in all_changes:
        name = entry['path']; before = HERE / 'before' / name
        old = before.read_text(encoding='utf-8') if before.exists() else ''
        if name in before_hashes and not before.exists(): raise RuntimeError('未保存该已变更源码的修前全文：' + name)
        chunks.append('diff --git a/' + name + ' b/' + name + '\n')
        chunks.extend(difflib.unified_diff(old.splitlines(keepends=True), (ROOT / name).read_text(encoding='utf-8').splitlines(keepends=True),
            fromfile='a/' + name if before.exists() else '/dev/null', tofile='b/' + name))
    repair_patch = capture.OUTPUT / 'repair.patch'
    repair_patch.write_text(''.join(chunks), encoding='utf-8', newline='\n')
    manifest.update(repair_observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
        repair_source_changes=source_changes,
        original_delivery_manifest='evidence/acceptance/2.2/delivery/manifest.json',
        original_review='evidence/reviews/2.2/round-01/report.md',
        original_review_sha256=sha(ROOT / 'evidence/reviews/2.2/round-01/report.md'),
        protected_prior_evidence_count=len(preflight['protected_prior_evidence']),
        protected_prior_evidence_unchanged=True,
        git_index_sha256=sha(index), findings={'R22-01': '开发修复/自检，待原评审复验', 'R22-02': '开发修复/自检，待原评审复验'})
    manifest['patches']['repair.patch'] = sha(repair_patch)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    evidence_path = capture.OUTPUT / 'evidence-manifest.json'
    entries = [dict(path=p.relative_to(HERE).as_posix(), size=p.stat().st_size, sha256=sha(p))
        for p in sorted(HERE.rglob('*')) if p.is_file() and p != evidence_path]
    evidence_path.write_text(json.dumps(entries, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'repair_source_changes': [entry['path'] for entry in source_changes],
        'prior_evidence_unchanged': len(preflight['protected_prior_evidence']), 'repair_patch': str(repair_patch),
        'index_unchanged': True}, ensure_ascii=False, indent=2))


if __name__ == '__main__': main()

"""Read-only baseline, raw-byte manifest and complete-patch verification."""
import datetime
import difflib
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
DELIVERY = ROOT / 'evidence/acceptance/2.6/delivery'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def git(*args):
    return subprocess.check_output(['git', '-c', 'core.quotepath=false', *args], cwd=ROOT)

def main():
    manifest = json.loads((DELIVERY / 'manifest.json').read_text(encoding='utf-8'))
    base = manifest['baseline']
    assert git('cat-file', '-t', base).strip() == b'commit'
    assert git('rev-parse', 'HEAD').decode().strip() == base
    assert git('branch', '--show-current').strip() == b'main'
    index = Path(git('rev-parse', '--git-path', 'index').decode().strip())
    if not index.is_absolute():
        index = ROOT / index
    failures = []
    groups = {'source': manifest['source_files'], 'build': manifest['build_files'],
              'changes': manifest['changes'],
              'evidence': json.loads((DELIVERY / 'evidence-manifest.json').read_text(encoding='utf-8'))}
    for group, entries in groups.items():
        for entry in entries:
            path = ROOT / entry['path']
            if not path.is_file() or path.stat().st_size != entry['size'] or sha(path) != entry['sha256']:
                failures.append([group, entry['path']])
    for name, digest in manifest['protected_files'].items():
        if sha(ROOT / name) != digest:
            failures.append(['protected', name])
    for name, digest in manifest['patches'].items():
        if sha(DELIVERY / name) != digest:
            failures.append(['patch', name])
    assert sha(index) == manifest['git_index_sha256']
    assert not git('diff', '--cached', '--name-only').strip()
    changed = set(git('diff', '--name-only', base).decode('utf-8').splitlines())
    untracked = set(git('ls-files', '--others', '--exclude-standard').decode('utf-8').splitlines())
    excluded = manifest['excluded_existing_untracked']
    scope = sorted(p for p in changed | untracked if not p.startswith((excluded, 'evidence/reviews/2.6/round-01/')))
    changes = {entry['path']: entry for entry in manifest['changes']}
    unexpected = [p for p in scope if p not in changes and not p.startswith('evidence/acceptance/2.6/')]
    rebuilt = {}
    for patchname in ['source.patch', 'documents.patch']:
        patch = (DELIVERY / patchname).read_text(encoding='utf-8')
        paths = re.findall(r'^diff --git a/(.*?) b/.*$', patch, re.M)
        pieces = []
        for name in paths:
            entry = changes[name]
            old = '' if entry['new'] else git('show', base + ':' + name).decode('utf-8').replace('\r\n', '\n').replace('\r', '\n')
            current = (ROOT / name).read_text(encoding='utf-8')
            pieces.append('diff --git a/' + name + ' b/' + name + '\n')
            pieces.extend(difflib.unified_diff(old.splitlines(keepends=True), current.splitlines(keepends=True),
                          fromfile='/dev/null' if entry['new'] else 'a/' + name, tofile='b/' + name, n=3))
        rebuilt[patchname] = {'files': paths, 'lines': len(patch.splitlines()), 'matches': ''.join(pieces) == patch}
        assert rebuilt[patchname]['matches']
    with tempfile.NamedTemporaryFile(prefix='independent-review-2-6-', suffix='.patch', delete=False) as stream:
        stream.write(b''.join((DELIVERY / p).read_bytes() for p in ['source.patch', 'documents.patch']))
        diff_file = stream.name
    claims = OUT / 'claims.txt'
    claims.write_text((ROOT / 'evidence/acceptance/2.6/independent-review-request.md').read_text(encoding='utf-8'), encoding='utf-8')
    result = dict(observed_at=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),
                  baseline=base, branch='main', git_index_sha256=sha(index), staged_changes=False,
                  counts={key: len(value) for key, value in groups.items()}, failures=failures,
                  protected_files=len(manifest['protected_files']), unexpected=unexpected,
                  changed_files=scope, patches=rebuilt, diff_file=diff_file,
                  additions=sum(line.startswith('+') and not line.startswith('+++') for line in Path(diff_file).read_text(encoding='utf-8').splitlines()),
                  deletions=sum(line.startswith('-') and not line.startswith('---') for line in Path(diff_file).read_text(encoding='utf-8').splitlines()))
    label = sys.argv[1] if len(sys.argv) > 1 else 'scope-audit'
    destination = OUT / (label + '.json')
    assert not destination.exists(), 'Use a new label; preserve prior evidence.'
    destination.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: value for key, value in result.items() if key not in ['changed_files', 'patches']}, ensure_ascii=False, indent=2))
    print(json.dumps(rebuilt, ensure_ascii=False, indent=2))
    assert not failures and not unexpected

if __name__ == '__main__':
    main()

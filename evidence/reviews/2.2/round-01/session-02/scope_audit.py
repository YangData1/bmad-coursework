"""Read-only independent scope audit; writes only this review's evidence."""
from pathlib import Path
import difflib
import hashlib
import json
import subprocess
import tempfile
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[5]
OUT = Path(__file__).parent
DELIVERY = ROOT / 'evidence/acceptance/2.2/delivery'

def git(*args):
    return subprocess.check_output(['git', '-c', 'core.quotepath=false', *args], cwd=ROOT)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def main():
    manifest = json.loads((DELIVERY / 'manifest.json').read_text(encoding='utf-8'))
    changed = json.loads((DELIVERY / 'changed-files.json').read_text(encoding='utf-8'))
    checks = []
    for group, entries in [('source', manifest['source_files']), ('build', manifest['build_files']), ('changed', changed)]:
        for item in entries:
            raw = (ROOT / item['path']).read_bytes()
            checks.append(dict(group=group, path=item['path'], expected=item['sha256'], actual=sha(raw),
                               matches=sha(raw) == item['sha256'] and len(raw) == item['size']))
    protected = {p: git('show', manifest['baseline'] + ':' + p) == (ROOT / p).read_bytes()
                 for p in manifest['protected_original_bytes']}
    tracked = git('diff', '--name-only', manifest['baseline']).decode('utf-8').splitlines()
    untracked = git('ls-files', '--others', '--exclude-standard').decode('utf-8').splitlines()
    source = sorted(p for p in set(tracked + untracked) if p.startswith(('backend/', 'frontend/', 'scripts/')))
    expected = [x['path'] for x in changed if x['path'].startswith(('backend/', 'frontend/', 'scripts/'))]
    patch_checks = {}
    for patch_name, paths in [('source.patch', source), ('documents.patch', [x['path'] for x in changed if x['path'] not in source])]:
        chunks = []
        for name in paths:
            old = git('show', manifest['baseline'] + ':' + name).decode('utf-8').replace('\r\n', '\n') if name in tracked else ''
            current = (ROOT / name).read_text(encoding='utf-8')
            chunks.append('diff --git a/' + name + ' b/' + name + '\n')
            chunks.extend(difflib.unified_diff(old.splitlines(keepends=True), current.splitlines(keepends=True),
                          fromfile='a/' + name if name in tracked else '/dev/null', tofile='b/' + name, n=3))
        actual = ''.join(chunks).encode('utf-8')
        saved = (DELIVERY / patch_name).read_bytes()
        patch_checks[patch_name] = dict(reconstructed_equal=actual == saved, hash_matches=sha(saved) == manifest['patches'][patch_name],
                                      sha256=sha(saved), lines=len(saved.splitlines()))
    temp = Path(tempfile.mkdtemp(prefix='independent-story22-review-'))
    (temp / 'source.patch').write_bytes((DELIVERY / 'source.patch').read_bytes())
    (temp / 'claims.md').write_bytes((ROOT / 'evidence/acceptance/2.2/report.md').read_bytes())
    index = ROOT / '.git/index'
    result = dict(observed_at=datetime.now(timezone.utc).isoformat(), baseline=manifest['baseline'],
                  head=git('rev-parse', 'HEAD').decode().strip(), branch=git('branch', '--show-current').decode().strip(),
                  checks=checks, protected=protected, source_count=len(source), new_source_count=sum(p in untracked for p in source),
                  missing=sorted(set(expected)-set(source)), extra=sorted(set(source)-set(expected)), patches=patch_checks,
                  temp_diff=str(temp / 'source.patch'), claims_file=str(temp / 'claims.md'),
                  index_sha256=sha(index.read_bytes()), staged_diff=git('diff', '--cached', '--name-only').decode())
    (OUT / 'scope-audit.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    assert all(x['matches'] for x in checks) and all(protected.values())
    assert all(x['reconstructed_equal'] and x['hash_matches'] for x in patch_checks.values())
    assert not result['missing'] and not result['extra'] and result['head'] == manifest['baseline'] and not result['staged_diff']
    print(json.dumps({k: v for k, v in result.items() if k not in ['checks']}, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()

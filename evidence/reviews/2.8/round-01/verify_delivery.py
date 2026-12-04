"""Independent read-only delivery audit; never invokes git index mutations."""
from pathlib import Path
import difflib
import hashlib
import json
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args): return subprocess.check_output(['git', '-c', 'core.quotepath=false', *args], cwd=ROOT)
def normalized(raw): return raw.decode('utf-8').replace('\r\n', '\n').replace('\r', '\n')
def main():
    manifest = json.loads((ROOT/'evidence/acceptance/2.8/delivery/manifest.json').read_text(encoding='utf-8'))
    evidence = json.loads((ROOT/'evidence/acceptance/2.8/delivery/evidence-manifest.json').read_text(encoding='utf-8'))
    failures = []
    groups = {}
    for key, entries in [('source_files', manifest['source_files']), ('build_files', manifest['build_files']), ('changes', manifest['changes']), ('evidence', evidence)]:
        for entry in entries:
            p = ROOT/entry['path']
            if not p.is_file() or digest(p) != entry['sha256'] or p.stat().st_size != entry['size']: failures.append(entry['path'])
        groups[key] = len(entries)
    for name, expected in manifest['protected_files'].items():
        if digest(ROOT/name) != expected: failures.append(name)
    for name, expected in manifest['patches'].items():
        if digest(ROOT/'evidence/acceptance/2.8/delivery'/name) != expected: failures.append(name)
    index = Path(git('rev-parse', '--git-path', 'index').decode().strip())
    if not index.is_absolute(): index = ROOT/index
    assert digest(index) == manifest['git_index_sha256']
    assert not git('diff', '--cached', '--name-only').strip()
    assert git('rev-parse', 'HEAD').decode().strip() == manifest['baseline']
    tracked = set(normalized(git('diff', '--name-only', manifest['baseline'])).splitlines())
    untracked = set(normalized(git('ls-files', '--others', '--exclude-standard')).splitlines())
    for kind, selected in [('source', [e for e in manifest['changes'] if e['path'].startswith(('backend/', 'frontend/', 'scripts/'))]), ('documents', [e for e in manifest['changes'] if not e['path'].startswith(('backend/', 'frontend/', 'scripts/'))])]:
        parts = []
        for e in selected:
            name = e['path']
            old = '' if e['new'] else normalized(git('show', manifest['baseline']+':'+name))
            current = normalized((ROOT/name).read_bytes())
            parts.append('diff --git a/'+name+' b/'+name+'\n')
            parts.extend(difflib.unified_diff(old.splitlines(keepends=True), current.splitlines(keepends=True), fromfile='/dev/null' if e['new'] else 'a/'+name, tofile='b/'+name, n=3))
        actual = ''.join(parts)
        if actual != (ROOT/f'evidence/acceptance/2.8/delivery/{kind}.patch').read_text(encoding='utf-8'): failures.append(kind+' patch reconstruction')
    declared = {e['path'] for e in manifest['changes']}
    missing = sorted(p for p in tracked|untracked if p.startswith(('backend/', 'frontend/', 'scripts/')) and p not in declared)
    assert not missing, missing
    with tempfile.NamedTemporaryFile(prefix='independent-2-8-', suffix='.patch', delete=False) as f:
        f.write((ROOT/'evidence/acceptance/2.8/delivery/source.patch').read_bytes())
        f.write((ROOT/'evidence/acceptance/2.8/delivery/documents.patch').read_bytes())
        diff_file = f.name
    result = dict(baseline=manifest['baseline'], branch=git('branch', '--show-current').decode().strip(), counts=groups, protected_files=len(manifest['protected_files']), failures=failures, missing_sources=missing, git_index_sha256=digest(index), temp_diff=diff_file, source_changes=[e['path'] for e in manifest['changes'] if e['path'].startswith(('backend/', 'frontend/', 'scripts/'))])
    name = 'delivery-audit'+('-'+sys.argv[1] if len(sys.argv)>1 else '')+'.json'
    (OUT/name).write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    assert not failures
if __name__ == '__main__': main()

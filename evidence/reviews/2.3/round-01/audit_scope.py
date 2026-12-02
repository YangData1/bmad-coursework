"""Independent read-only baseline/delivery audit; writes only this review directory."""
import difflib
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
BASE = 'dbc6d5b4e0498a600113b1c04c5bdac232155707'

def git(*args):
    return subprocess.check_output(['git', '-c', 'core.quotepath=false', *args], cwd=ROOT)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    delivery = ROOT / 'evidence/acceptance/2.3/delivery'
    manifest = json.loads((delivery / 'manifest.json').read_text(encoding='utf-8'))
    pre = json.loads((ROOT / 'evidence/acceptance/2.3/preflight-baseline.json').read_text(encoding='utf-8'))
    failures = []
    checked = {}
    for key in ['source_files', 'build_files', 'changes', 'protected']:
        items = manifest[key]
        checked[key] = len(items)
        for item in items:
            p = ROOT / item['path']
            if not p.is_file() or sha(p) != item['sha256']:
                failures.append([key, item['path']])
    evidence = json.loads((delivery / 'evidence-manifest.json').read_text(encoding='utf-8'))
    checked['evidence_files'] = len(evidence)
    for item in evidence:
        p = ROOT / item['path']
        if not p.is_file() or sha(p) != item['sha256']:
            failures.append(['evidence', item['path']])
    tracked = set(git('diff', '--name-only', BASE).decode('utf-8').splitlines())
    untracked = set(git('ls-files', '--others', '--exclude-standard').decode('utf-8').splitlines())
    paths = tracked | untracked
    source = sorted(p for p in paths if p.startswith(('backend/', 'frontend/', 'scripts/')) or p in ['pyproject.toml', 'uv.lock', '.gitattributes', '.python-version'])
    docs = sorted(p for p in paths if p in ['README.md', 'decision-log.md'] or p.startswith('_bmad-output/implementation-artifacts/'))
    stats = {}
    for name, names in [('source.patch', source), ('documents.patch', docs)]:
        chunks = []
        for p in names:
            old = git('show', BASE + ':' + p).decode('utf-8').replace('\r\n', '\n') if p in tracked else ''
            new = (ROOT / p).read_text(encoding='utf-8') if (ROOT / p).exists() else ''
            chunks.append('diff --git a/' + p + ' b/' + p + '\n')
            chunks.extend(difflib.unified_diff(old.splitlines(True), new.splitlines(True), fromfile='a/' + p if p in tracked else '/dev/null', tofile='b/' + p, n=3))
        data = ''.join(chunks).encode('utf-8')
        (OUT / name).write_bytes(data)
        if data != (delivery / name).read_bytes() or sha(delivery / name) != manifest['patches'][name]:
            failures.append(['patch', name])
        stats[name] = dict(files=len(names), new=sum(p in untracked for p in names), lines=len(data.splitlines()), added=sum(l.startswith(b'+') and not l.startswith(b'+++') for l in data.splitlines()), removed=sum(l.startswith(b'-') and not l.startswith(b'---') for l in data.splitlines()), sha256=hashlib.sha256(data).hexdigest())
    with tempfile.NamedTemporaryFile(prefix='independent-2-3-', suffix='.patch', delete=False) as f:
        f.write((OUT / 'source.patch').read_bytes()); temp = f.name
    idx = Path(git('rev-parse', '--git-path', 'index').decode().strip())
    if not idx.is_absolute(): idx = ROOT / idx
    result = dict(baseline=BASE, commit_type=git('cat-file', '-t', BASE).decode().strip(), head=git('rev-parse', 'HEAD').decode().strip(), branch=git('branch', '--show-current').decode().strip(), index_matches_preflight=sha(idx) == pre['git_index_sha256'], index_matches_delivery=sha(idx) == manifest['git_index_sha256'], staged_diff_empty=not git('diff', '--cached', '--name-only').strip(), checked=checked, source_paths=source, document_paths=docs, stats=stats, temp_diff=temp, failures=failures)
    report = OUT / ('scope-audit-final.json' if (OUT / 'scope-audit.json').exists() else 'scope-audit.json')
    report.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()

"""Read-only delivery verification; writes only new independent-review evidence."""
from pathlib import Path
import hashlib
import json
import difflib
import subprocess
import tempfile
from datetime import datetime, timezone, timedelta

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
DELIVERY = ROOT / 'evidence/acceptance/2.4/delivery'
BASE = '4c299d5c5f1a3f4710e2971e3ed19a4945df6ece'
def git(*args):
    return subprocess.check_output(['git', '-c', 'core.quotepath=false', *args], cwd=ROOT)
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    manifest = json.loads((DELIVERY/'manifest.json').read_text(encoding='utf-8'))
    evidence = json.loads((DELIVERY/'evidence-manifest.json').read_text(encoding='utf-8'))
    checked = {}
    for group in ['source_files', 'build_files', 'changes', 'protected']:
        checked[group] = [dict(path=e['path'], matches=sha(ROOT/e['path']) == e['sha256']) for e in manifest[group]]
    checked['evidence'] = [dict(path=e['path'], matches=sha(ROOT/e['path']) == e['sha256']) for e in evidence]
    checked['patches'] = [dict(path=p, matches=sha(DELIVERY/p) == h) for p,h in manifest['patches'].items()]
    tracked = set(git('diff', '--name-only', BASE).decode('utf-8').splitlines())
    untracked = set(git('ls-files', '--others', '--exclude-standard').decode('utf-8').splitlines())
    sources = sorted(p for p in tracked | untracked if p.startswith(('backend/', 'frontend/', 'scripts/')))
    patches = []
    for name in sources:
        old = git('show', BASE+':'+name).decode('utf-8').replace('\r\n', '\n') if name in tracked else ''
        current = (ROOT/name).read_text(encoding='utf-8')
        patches.append('diff --git a/'+name+' b/'+name+'\n')
        patches.extend(difflib.unified_diff(old.splitlines(keepends=True), current.splitlines(keepends=True),
            fromfile='a/'+name if name in tracked else '/dev/null', tofile='b/'+name, n=3))
    actual = ''.join(patches)
    with tempfile.NamedTemporaryFile(prefix='independent-2-4-', suffix='.patch', delete=False) as f:
        f.write(actual.encode('utf-8')); diff_file = f.name
    with tempfile.NamedTemporaryFile(prefix='independent-2-4-claims-', suffix='.md', delete=False) as f:
        f.write((ROOT/'evidence/acceptance/2.4/independent-review-request.md').read_bytes()); claims_file = f.name
    index = Path(git('rev-parse', '--git-path', 'index').decode().strip())
    if not index.is_absolute(): index = ROOT/index
    result = dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(), baseline=BASE,
        head=git('rev-parse', 'HEAD').decode().strip(), branch=git('branch', '--show-current').decode().strip(),
        git_index_sha256=sha(index), index_matches_delivery=sha(index)==manifest['git_index_sha256'],
        staged_files=git('diff', '--cached', '--name-only').decode().splitlines(),
        source_paths=sources, new_source_paths=sorted(set(sources)&untracked),
        full_source_patch_matches=actual==(DELIVERY/'source.patch').read_text(encoding='utf-8'),
        source_lines=len(actual.splitlines()), additions=sum(l.startswith('+') and not l.startswith('+++') for l in actual.splitlines()),
        deletions=sum(l.startswith('-') and not l.startswith('---') for l in actual.splitlines()),
        diff_file=diff_file, claims_file=claims_file, review_mode='full', checked=checked,
        mismatches=[e for entries in checked.values() for e in entries if not e['matches']])
    (OUT/'scope-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n', encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='checked'},ensure_ascii=False,indent=2))
if __name__ == '__main__': main()

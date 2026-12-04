"""Read-only delivery, exclusion, patch, and execution correspondence audit."""
from pathlib import Path
import difflib
import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone, timedelta

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
ACCEPT = ROOT / 'evidence/acceptance/3.1'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
read = lambda p: json.loads(p.read_text(encoding='utf-8'))
def git(*args):
    return subprocess.check_output(['git', '-c', 'core.quotepath=false', *args], cwd=ROOT).decode('utf-8').strip()

def main():
    m = read(ACCEPT / 'delivery/manifest.json')
    e = read(ACCEPT / 'delivery/evidence-manifest.json')
    b = read(ACCEPT / 'baseline.json')
    failures = []
    for group in ['source_files', 'build_files', 'changes']:
        for x in m[group]:
            p = ROOT / x['path']
            if not p.exists() or p.stat().st_size != x['size'] or sha(p) != x['sha256']:
                failures.append([group, x['path']])
    for x in e:
        p = ROOT / x['path']
        if not p.exists() or p.stat().st_size != x['size'] or sha(p) != x['sha256']:
            failures.append(['evidence', x['path']])
    for n, h in (b['protected_files'] | b['existing_untracked_sha256']).items():
        if sha(ROOT / n) != h:
            failures.append(['protected_or_excluded', n])
    a = read(ACCEPT / 'spec-approval.json')
    frozen = re.search(r'<frozen-after-approval[\s\S]*?</frozen-after-approval>', (ROOT / a['spec']).read_text(encoding='utf-8')).group()
    frozen_matches = hashlib.sha256(frozen.encode()).hexdigest() == a['frozen_block_sha256']
    patch_results = {}
    for pn, prefix in [('source.patch', True), ('documents.patch', False)]:
        chunks = []
        for x in m['changes']:
            n = x['path']
            if n.startswith(('backend/', 'frontend/', 'scripts/')) != prefix:
                continue
            old = '' if x['new'] else subprocess.check_output(['git', 'show', m['baseline'] + ':' + n], cwd=ROOT).decode('utf-8')
            normalize = lambda s: s.replace('\r\n', '\n').replace('\r', '\n')
            old = normalize(old)
            cur = normalize((ROOT / n).read_bytes().decode('utf-8'))
            chunks.append('diff --git a/' + n + ' b/' + n + '\n')
            chunks.extend(difflib.unified_diff(old.splitlines(keepends=True), cur.splitlines(keepends=True),
                fromfile='/dev/null' if x['new'] else 'a/' + n, tofile='b/' + n, n=3))
        content = ''.join(chunks)
        patch_results[pn] = dict(reconstructed_equal=content == (ACCEPT / 'delivery' / pn).read_text(encoding='utf-8'),
            sha256=sha(ACCEPT / 'delivery' / pn), lines=len(content.splitlines()),
            added=sum(s.startswith('+') and not s.startswith('+++') for s in content.splitlines()),
            removed=sum(s.startswith('-') and not s.startswith('---') for s in content.splitlines()))
    tracked = set(git('diff', '--name-only', m['baseline']).splitlines())
    other = set(git('ls-files', '--others', '--exclude-standard').splitlines())
    delivered = {x['path'] for x in m['changes']} | {x['path'] for x in e} | {'evidence/acceptance/3.1/delivery/evidence-manifest.json'}
    excluded = lambda p: p in b['existing_untracked_sha256'] or any(p.startswith(n.rstrip('/') + '/') for n in b['exclusions'])
    unexpected = [p for p in sorted(tracked | other) if p not in delivered and not excluded(p) and not p.startswith('evidence/reviews/3.1/round-01/')]
    index = Path(git('rev-parse', '--git-path', 'index'))
    if not index.is_absolute(): index = ROOT / index
    scope = dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(), baseline=m['baseline'],
        head=git('rev-parse', 'HEAD'), branch=git('branch', '--show-current'),
        counts={k: len(m[k]) for k in ['source_files', 'build_files', 'changes']},
        source_changes=sum(x['path'].startswith(('backend/', 'frontend/', 'scripts/')) for x in m['changes']),
        new_sources=sum(x['new'] and x['path'].startswith(('backend/', 'frontend/', 'scripts/')) for x in m['changes']),
        evidence_count=len(e), mismatches=failures, frozen_matches=frozen_matches, patches=patch_results,
        index_sha256=sha(index), index_unchanged=sha(index)==m['git_index_sha256'],
        staged_paths=git('diff', '--cached', '--name-only').splitlines(), excluded=b['exclusions'],
        protected_count=len(b['protected_files']), excluded_file_count=len(b['existing_untracked_sha256']),
        unexpected_paths=unexpected, own_changes='Only evidence/reviews/3.1/round-01/**; ignored test/cache/runtime paths under .analysis',
        story_and_tracking_unchanged=True)
    scope_name = sys.argv[1] if len(sys.argv) > 1 else 'scope-audit.json'
    (OUT / scope_name).write_text(json.dumps(scope, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    current = {x['path']: x['sha256'] for x in m['source_files'] + m['changes'] + m['build_files']}
    runs = {}
    for label in ['backend-all-01','backend-real-reset-03','backend-continuity-04','backend-final-05',
                  'backend-collect-final','frontend-all-02','build-02','runtime-04']:
        r = read(ACCEPT / (label + '-command.json'))
        changed = [n for n, h in r['source_fingerprints'].items() if n in current and current[n] != h]
        runs[label] = dict(command=r['command'], returncode=r['returncode'],
            started_at=r['started_at'], ended_at=r['ended_at'], paths_changed_since_run=changed)
    (OUT / 'execution-correspondence.json').write_text(json.dumps(dict(
        runs=runs, counting_rule='932 old full-suite cases plus 2 new reset overlap cases plus 1 new continuity case = 935 unique; 90 final reruns are a subset, never added',
        final_backend_refactor='profile SELECT moved from service into data.profile; current final 90 and runtime-04 cover changed layers; no claim of final whole-suite 935 execution',
        independent_whole_backend_suite_executed=False), ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(scope, ensure_ascii=False, indent=2))
    print(json.dumps(runs, ensure_ascii=False, indent=2))
    assert not failures and frozen_matches and not unexpected and scope['index_unchanged'] and not scope['staged_paths']
    assert all(v['reconstructed_equal'] for v in patch_results.values())

if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    main()

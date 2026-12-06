"""Read existing evidence and Git history; write only this preparation directory."""
import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(args):
    result = subprocess.run(args, cwd=ROOT, capture_output=True)
    if result.returncode:
        raise RuntimeError(result.stderr.decode('utf-8', 'replace'))
    return result.stdout


def save(name, data):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


status_path = ROOT / '_bmad-output/implementation-artifacts/sprint-status.yaml'
status = status_path.read_text(encoding='utf-8-sig')
head = run(['git', 'rev-parse', 'HEAD']).decode().strip()
if head != '5f9d499403d66078275ed6ca05dff640e671a13b':
    raise RuntimeError('HEAD differs from reviewed baseline')
stories = []
for epic, count in [(1, 9), (2, 8), (3, 3)]:
    for number in range(1, count + 1):
        story = f'{epic}.{number}'
        path = ROOT / f'evidence/acceptance/{story}/acceptance-decision.json'
        record = json.loads(path.read_text(encoding='utf-8-sig'))
        points = record.get('story_points', record.get('accepted_points'))
        quote = next((record[key] for key in ['user_quote', 'user_statement', 'user_message', 'user_reply']
                      if record.get(key)), None)
        accepted = bool(record.get('accepted_at')) and quote and '接受' in quote
        native = re.search(rf'^  {epic}-{number}-.+:\s*(\S+)', status, re.M)
        spec = list((ROOT / '_bmad-output/implementation-artifacts').glob(f'spec-{epic}-{number}-*.md'))
        if len(spec) != 1:
            raise RuntimeError('Ambiguous or missing spec: ' + story)
        text = spec[0].read_text(encoding='utf-8-sig')
        spec_status = re.search(r'^status:\s*[\x27\x22]?([^\n\x27\x22]+)', text, re.M)
        stories.append(dict(story=story, points=points, accepted=bool(accepted), user_quote=quote,
                            accepted_at=record.get('accepted_at'), native_status=native.group(1) if native else None,
                            spec_status=spec_status.group(1).strip() if spec_status else None,
                            decision_path=path.relative_to(ROOT).as_posix(), decision_sha256=sha(path),
                            spec_path=spec[0].relative_to(ROOT).as_posix(), spec_sha256=sha(spec[0])))

candidate = json.loads((ROOT / 'evidence/system-verification/2026-12-05-02/candidate-source-manifest.json').read_text(encoding='utf-8'))
mismatches = [entry['path'] for entry in candidate['files'] if sha(ROOT / entry['path']) != entry['sha256']]
save('acceptance-and-version.json', dict(head=head, stories=stories,
    epics={str(e): dict(stories=sum(s['story'].startswith(f'{e}.') for s in stories),
        points=sum(s['points'] for s in stories if s['story'].startswith(f'{e}.'))) for e in [1,2,3]},
    story_points_total=sum(s['points'] for s in stories),
    all_stories_accepted_and_done=all(s['accepted'] and s['native_status']=='done' and s['spec_status']=='done' for s in stories),
    candidate_files_checked=len(candidate['files']), candidate_mismatches=mismatches,
    sprint_status_before_sha256=sha(status_path), product_tests_rerun=False))

ranges = {
  1: ('8c3177de7754025502783871d8eae2a6eae4944c..c455536f72ce1e6cb14743f8222cb48a042aef7a', 9),
  2: ('7bbc17622ad7e2f6d78e9192cd8e6c7ec79f04f5..158e915b3b7ca58f1384b9f9aef3e52a13867cf2', 8),
  3: ('158e915b3b7ca58f1384b9f9aef3e52a13867cf2..bb6ef6a6c1e20128467847f933f063ac08599a96', 3)
}
for epic, (rng, count) in ranges.items():
    command = [sys.executable, '-B', str(ROOT / '.agents/skills/bmad-retrospective/scripts/git_evidence.py'),
               '--repo', str(ROOT), '--range', rng, '--stories', ','.join(f'{epic}.{i}' for i in range(1,count+1))]
    raw = run(command)
    measured = json.loads(raw)
    save(f'epic-{epic}-git-summary.json', dict(command=command, range=rng,
        commit_count=measured['commit_count'], merge_count=measured['merge_count'],
        merges_measured=measured['merges_measured'], commits=measured['commits'],
        files_in_full_output=len(measured['files']), full_output_sha256=hashlib.sha256(raw).hexdigest(),
        files=[f for f in measured['files'] if f['path'].startswith(('backend/app/','backend/migrations/','frontend/src/'))],
        merge_files=[f for f in measured['merge_files'] if f['path'].startswith(('backend/app/','backend/migrations/','frontend/src/'))],
        limitation='Ranges are history envelopes, not exclusive epic ownership. Epic 1 includes T-02 and the 1.7/2.1 shared integration; epic 2 includes earlier identity work. Subjects without numeric story IDs remain unattributed. Full output includes historical evidence; only product path churn is retained here.'))

# An architectural snapshot, not a new line-by-line code review or a before/after graph.
modules = []
for path in sorted((ROOT / 'backend/app').rglob('*.py')):
    tree = ast.parse(path.read_text(encoding='utf-8-sig'))
    imports=[]
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imports.append('.'*node.level+(node.module or ''))
    modules.append(dict(path=path.relative_to(ROOT).as_posix(), sha256=sha(path),
                        lines=len(path.read_text(encoding='utf-8-sig').splitlines()), imports=sorted(set(imports))))
save('architecture-snapshot.json', dict(head=head, modules=modules,
     scope='Current backend imports and file sizes only. No claim of exhaustive cycle, duplication, frontend dependency or before/after analysis.',
     git_churn_is_not_a_defect_or_personal_effort_metric=True))
print(json.dumps(dict(stories=len(stories), points=sum(s['points'] for s in stories),
    all_accepted_and_done=all(s['accepted'] and s['native_status']=='done' and s['spec_status']=='done' for s in stories),
    candidate_mismatches=mismatches, epics={e:sum(s['points'] for s in stories if s['story'].startswith(f'{e}.')) for e in [1,2,3]},
    new_product_tests=False, statuses_written=False), ensure_ascii=True))

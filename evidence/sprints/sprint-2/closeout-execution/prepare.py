"""Freeze authorized documents before the approved closeout; do not change state."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def git(*args):
    return subprocess.check_output(['git', '--no-optional-locks', *args], cwd=ROOT)

paths = ['_bmad-output/implementation-artifacts/sprint-status.yaml',
         '_bmad-output/implementation-artifacts/sprint-plan.md', 'decision-log.md']
paths += [f'_bmad-output/implementation-artifacts/epic-{i}-context.md' for i in [1,2,3]]
paths += [f'_bmad-output/implementation-artifacts/epic-{i}-retro-2026-12-05.md' for i in [1,2,3]]
paths += [f'evidence/sprints/sprint-2/{p}' for p in ['review.md','retrospective.md','progress.md','closeout-proposal.md']]
for name in paths:
    source = ROOT / name
    dest = OUT / 'before' / name
    if dest.exists():
        raise RuntimeError('Before snapshot already exists: ' + name)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(source.read_bytes())

protected = ['AGENTS.md','_bmad-output/project-context.md',
             '_bmad-output/implementation-artifacts/sprint-plan-v1-baseline.md',
             '_bmad-output/implementation-artifacts/sprint-2-plan-v1.1.md',
             'KNOWN-LIMITATIONS.md','README.md','evidence/issues.csv',
             '_bmad-output/implementation-artifacts/deferred-work.md']
candidate = json.loads((ROOT/'evidence/system-verification/2026-12-05-02/candidate-source-manifest.json').read_text(encoding='utf-8'))
protected += [f['path'] for f in candidate['files']]
delivery = json.loads((ROOT/'evidence/delivery/system-verification-2026-12-05/git-delivery-manifest.json').read_text(encoding='utf-8'))
protected += [f['path'] for f in delivery['existing_local_exclusions']]
protected += [f'evidence/acceptance/{e}.{n}/acceptance-decision.json' for e,c in [(1,9),(2,8),(3,3)] for n in range(1,c+1)]
protected += [p.relative_to(ROOT).as_posix() for p in (ROOT/'_bmad-output/planning-artifacts').rglob('*') if p.is_file()]
index = Path(git('rev-parse','--git-path','index').decode().strip())
if not index.is_absolute(): index = ROOT/index
record = dict(head=git('rev-parse','HEAD').decode().strip(),branch=git('branch','--show-current').decode().strip(),
              index_sha256=sha(index),authorized_before={p:sha(ROOT/p) for p in paths},
              protected={p:sha(ROOT/p) for p in sorted(set(protected))})
(OUT/'protection-before.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

# English headings are a parser adapter only; all titles come from the approved Chinese source.
epics=(ROOT/'_bmad-output/planning-artifacts/epics.md').read_text(encoding='utf-8-sig')
headings=[]
for line in epics.splitlines():
    epic=re.match(r'^## 史诗(\d+)：(.+)$',line)
    story=re.match(r'^### 故事(\d+)\.(\d+)：(.+)$',line)
    if epic: headings.append(f'## Epic {epic[1]}: {epic[2]}')
    if story: headings.append(f'### Story {story[1]}.{story[2]}: {story[3]}')
if sum(h.startswith('## Epic') for h in headings)!=3 or sum(h.startswith('### Story') for h in headings)!=20:
    raise RuntimeError('Heading projection does not contain exactly 3 epics/20 stories')
(OUT/'parser-headings.txt').write_text('\n'.join(headings)+'\n',encoding='utf-8')
print(json.dumps(dict(before_documents=len(paths),protected_files=len(record['protected']),projection_only=True,state_changed=False)))

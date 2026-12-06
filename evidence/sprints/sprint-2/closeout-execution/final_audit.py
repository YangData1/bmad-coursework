"""Verify the approved documentation closeout without running the product."""
from pathlib import Path
import collections
import hashlib
import json
import re
import subprocess

ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent
before=json.loads((OUT/'protection-before.json').read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
changed=[p for p,h in before['protected'].items() if sha(ROOT/p)!=h]
status=ROOT/'_bmad-output/implementation-artifacts/sprint-status.yaml'
raw=status.read_text(encoding='utf-8-sig')
old=(OUT/'before/_bmad-output/implementation-artifacts/sprint-status.yaml').read_text(encoding='utf-8-sig')
oldcomments=collections.Counter(l for l in old.splitlines() if l.lstrip().startswith('#'))
newcomments=collections.Counter(l for l in raw.splitlines() if l.lstrip().startswith('#'))
development=raw.split('development_status:\n',1)[1].split('\naction_items:',1)[0]
entries=re.findall(r'^  (\S[^\n:]*): (\S+)$',development,re.M)
assert len(entries)==26 and all(v=='done' for k,v in entries)
assert len(re.findall(r'^    status: done$',raw,re.M))==3
assert not oldcomments-newcomments
index=Path(subprocess.check_output(['git','rev-parse','--git-path','index'],cwd=ROOT).decode().strip())
index=index if index.is_absolute() else ROOT/index
assert sha(index)==before['index_sha256']
assert not changed
links=[]
for p in list((ROOT/'evidence/sprints/sprint-2').glob('*.md'))+list((ROOT/'_bmad-output/implementation-artifacts').glob('epic-*-retro-2026-12-05.md')):
    for t in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf-8-sig')):
        path=t.split('#')[0]
        if '://' not in t and path and not (p.parent/path).exists():
            links.append({'file':str(p),'link':t})
assert not links
for i in [1,2,3]:
    t=(ROOT/f'_bmad-output/implementation-artifacts/epic-{i}-retro-2026-12-05.md').read_text(encoding='utf-8')
    assert '\nverdict: accepted-with-open-items\n' in t and 'document_status: finalized' in t
result=dict(passed=True,protected_files_checked=len(before['protected']),protected_changes=changed,
    index_unchanged=True,comments_preserved=True,native_entries_done=26,action_items_done=3,broken_links=links,
    formal_verdicts=['accepted-with-open-items']*3,product_tests_rerun=False,
    formatting_note='Native YAML tools normalized line endings to LF; comment text and historical entries preserved. Before bytes retained.',
    checker_note='Initial ad-hoc regex included action fields; a second expression still included action list IDs. Both count assertions failed. Final count explicitly scopes development_status. Native YAML validation had already passed; these were checker failures, not product or state validation failures.')
(OUT/'final-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result,ensure_ascii=True))

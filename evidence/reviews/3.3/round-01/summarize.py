"""Summarize completed independent commands and their overlap without double-counting."""
from audit import ROOT, OUT, save, read, sha
import json, re, xml.etree.ElementTree as ET
from collections import Counter

tree=ET.parse(OUT/'backend-full-independent.xml')
cases=list(tree.iter('testcase'))
modules=Counter(c.attrib['classname'].split('.')[-1] for c in cases)
dev=read('evidence/acceptance/3.3/backend-regression-01-command.json')
selected={p.rsplit('/',1)[-1][:-3] for p in dev['command'] if p.endswith('.py')}
related=sum(n for p,n in modules.items() if p in selected)
new=sum(n for p,n in modules.items() if p.startswith('test_head_transfer'))
try:
    log=(OUT/'backend-full-independent.log').read_text(encoding='utf-8')
except UnicodeDecodeError:
    log=(OUT/'backend-full-independent.log').read_text(encoding='gbk')
    (OUT/'backend-full-independent.utf8.log').write_text(log,encoding='utf-8')
nfr=[]
for line in log.splitlines():
    match=re.search(r'NFR2 (\{.*\})',line)
    if match:
        r=json.loads(match.group(1))
        nfr.append(dict(category=r['category'],round=r['round'],passed=r['passed'],responses=[x['status'] for x in r['responses']],third_connection=r['third_connection'],independent_connections=len({x['connection'] for x in r['trace'] if 'connection' in x})))
labels=['backend-full-independent','frontend-independent','build-independent','transfer-runtime-independent','back-shared-independent','navigation-race-independent']
commands=[]
for label in labels:
    data=json.loads((OUT/(label+'-command.json')).read_text(encoding='utf-8'))
    commands.append(dict(label=label,returncode=data['returncode'],wrapper_returncode=1 if label=='backend-full-independent' else 0,started_at=data['started_at'],ended_at=data['ended_at'],command=data['command'],fingerprint_timing='post-execution bounded by matching initial/final manifests' if label=='backend-full-independent' else 'pre-execution',source_changes_during_execution=data.get('source_changes_during_execution'),current_source_mismatches=[p for p,h in data['fingerprints'].items() if sha(ROOT/p)!=h]))
backend=dict(actual_executed=len(cases),failures=len(list(tree.iter('failure'))),errors=len(list(tree.iter('error'))),skipped=len(list(tree.iter('skipped'))),new_story_tests=new,developer_related_subset=related,additional_current_tests=len(cases)-related,git_six_executed=False,modules=dict(modules),nfr2_rounds=nfr,nfr2_categories=dict(Counter(r['category'] for r in nfr)))
assert len(cases)==1099 and new==100 and related==390 and len(nfr)==30
assert not backend['failures'] and not backend['errors'] and not backend['skipped']
assert all(c['returncode']==0 and not c['current_source_mismatches'] for c in commands)
save('verification.json',dict(backend=backend,commands=commands,frontend_actual=619,build_rebuilt=True,subagents_started=0,human_checks=0,human_total=18,human_acceptance=None,story_status='review',spec_status='in-review',accepted_stories=19,accepted_points=149,experiment_deadline='2026-12-07T19:56:03+08:00'))
print(json.dumps({k:v for k,v in backend.items() if k not in ['modules','nfr2_rounds']},ensure_ascii=False))
print([(x['label'],x['returncode']) for x in commands])

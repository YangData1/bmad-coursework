"""Independent read-only evidence audit; never imports or starts the application."""
from pathlib import Path
import collections
from datetime import datetime, timezone, timedelta
import hashlib
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

sys.stdout.reconfigure(encoding='utf-8')
OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
B = ROOT / 'evidence/system-verification/2026-12-05-02'
SCRATCH = ROOT.parent / '_codex-isolated-validation/system-20261205-02'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p): return p.read_text(encoding='utf-8-sig')
def data(p): return json.loads(read(p))
def git(*args): return subprocess.check_output(['git', '--no-optional-locks', '-C', str(ROOT), *args]).decode('utf-8').strip()
def save(name, obj): (OUT/name).write_text(json.dumps(obj, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')

if sys.argv[1:] == ['--final']:
    before = data(OUT/'protection-before.json')
    changes = [p for p,h in before['files'].items() if not (ROOT/p).is_file() or sha(ROOT/p)!=h]
    result = dict(changed_inputs=changes, head=git('rev-parse','HEAD'),
                  index_unchanged=sha(Path(before['index']))==before['index_sha256'],
                  staged=git('diff','--cached','--name-only'))
    save('protection-after.json', result)
    print(json.dumps(result, ensure_ascii=False))
    raise SystemExit(0)

if (OUT/'audit-results.json').exists(): raise RuntimeError('Do not overwrite audit results')
paths=set()
for folder in [B, ROOT/'evidence/system-verification/2026-12-05-01', ROOT/'evidence/reviews/D22-01/round-01', ROOT/'evidence/reviews/3.3/round-01']:
    paths.update(p for p in folder.rglob('*') if p.is_file())
for name in ['candidate-source-manifest.json', 'final-manifest.json', 'manual-confirmation-01/manifest.json']:
    paths.update(ROOT/e['path'] for e in data(B/name)['files'])
paths.update([ROOT/'AGENTS.md',ROOT/'_bmad-output/project-context.md',ROOT/'_bmad-output/planning-artifacts/epics.md'])
idx=Path(git('rev-parse','--git-path','index'))
if not idx.is_absolute(): idx=ROOT/idx
save('protection-before.json',dict(head=git('rev-parse','HEAD'),index=str(idx),index_sha256=sha(idx),
    files={p.relative_to(ROOT).as_posix():sha(p) for p in sorted(paths)}))
result=dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),checks={})
c=result['checks']
c['git']=dict(head=git('rev-parse','HEAD'),branch=git('branch','--show-current'),staged=git('diff','--cached','--name-only'))
version=data(B/'candidate-version.json')
patch=ROOT/version['reviewed_patch']
c['patch']=dict(expected=version['patch_sha256'],actual=sha(patch),independent=sha(ROOT/'evidence/reviews/D22-01/round-01/actual-source.patch'))
manifest=data(B/'candidate-source-manifest.json')['files']
c['candidate_files']={}
for label,base in [('main',ROOT),('restore_source',SCRATCH/'restore-source'),('delivery_checkout',SCRATCH/'delivery-checkout')]:
    bad=[e['path'] for e in manifest if not (base/e['path']).is_file() or sha(base/e['path'])!=e['sha256']]
    c['candidate_files'][label]=dict(checked=len(manifest),mismatches=bad)
accepted=data(ROOT/'evidence/acceptance/3.3/accepted-manifest.json')
c['accepted_lineage']={k:dict(count=len(accepted[k]),changed=[e['path'] for e in accepted[k] if sha(ROOT/e['path'])!=e['sha256']]) for k in ['source_files','build_files']}
manual=data(B/'manual-confirmation-01/manifest.json')
c['manual_manifest']=dict(checked=len(manual['files']),mismatches=[e['path'] for e in manual['files'] if sha(ROOT/e['path'])!=e['sha256']],previous_hash_matches=sha(B/'final-manifest.json')==manual['previous_machine_manifest_sha256'])
old=data(B/'final-manifest.json')['files']; transitioned=[];bad=[]
for e in old:
    p=ROOT/e['path']
    if sha(p)==e['sha256']: continue
    before=B/'manual-confirmation-01/before'/e['path']
    if not before.is_file(): before=B/'manual-confirmation-01/before'/p.name
    if e['path'] in manual['expected_document_changes'] and before.is_file() and sha(before)==e['sha256']:
        transitioned.append(e['path'])
    else: bad.append(e['path'])
c['machine_manifest']=dict(checked=len(old),authorized_transitions=transitioned,unexplained_mismatches=bad)
formal=re.findall(r'\*\*AC-(\d+\.\d+)-(\d+)\s+([^\n]+)',read(ROOT/'_bmad-output/planning-artifacts/epics.md'))
formal_by={f'AC-{s}-{n}':title.rstrip('*。') for s,n,title in formal}
ac=data(B/'ac-index.json'); mismatches=[];statuses={}; future=[]
for row in ac['rows']:
    lines=read(ROOT/row['accepted_summary']).splitlines()
    if row['ac'] not in formal_by or row['title']!=formal_by[row['ac']] or lines[row['line']-1]!=row['original_evidence_row']: mismatches.append(row['ac'])
    statuses[row['story']]=data(ROOT/row['acceptance_record'])
    if any(w in row['original_evidence_row'] for w in ['未来','待验','未验','尚未','待后','后续','未执行']): future.append(row)
c['ac']=dict(formal=len(formal),mapped=len(ac['rows']),unique=len({r['ac'] for r in ac['rows']}),stories=len(statuses),missing=sorted(set(formal_by)-{r['ac'] for r in ac['rows']}),mismatches=mismatches,
    summary_hash_mismatches=[s for s,v in ac['stories'].items() if sha(ROOT/v['path'])!=v['sha256']])
save('acceptance-records-audit.json',statuses)
save('historical-forward-obligations.json',future)
def xml_result(p):
    t=ET.parse(p);cases=list(t.iter('testcase'))
    return dict(cases=len(cases),failures=sum(x.find('failure') is not None for x in cases),errors=sum(x.find('error') is not None for x in cases),skipped=sum(x.find('skipped') is not None for x in cases),modules=dict(collections.Counter(x.get('classname') for x in cases)))
c['junit']={}
for label,p in [('backend_3_3',ROOT/'evidence/reviews/3.3/round-01/backend-full-independent.xml'),('D22_independent',ROOT/'evidence/reviews/D22-01/round-01/ordinary-final.xml'),('cold',B/'cold-test-facilities.xml')]: c['junit'][label]=xml_result(p)
nfr=data(B/'nfr-evidence.json'); log=read(ROOT/nfr['source'])
extracted={}
for marker,key in [('NFR1_23 ','shared_identity_matrix'),('HEAD_TRANSFER_NFR1 ','role_matrix')]:
    rows=[json.loads(line.split(marker,1)[1]) for line in log.splitlines() if marker in line]
    extracted[key]=dict(count=len(rows),matches=rows==nfr[key])
verification=data(ROOT/'evidence/reviews/3.3/round-01/verification.json')
c['nfr']=dict(log_hash_matches=sha(ROOT/nfr['source'])==nfr['log_sha256'],extraction=extracted,
    nfr2_matches=nfr['nfr2_rounds']==verification['backend']['nfr2_rounds'],categories=dict(collections.Counter(x['category'] for x in nfr['nfr2_rounds'])))
restore=data(B/'restore-full.json'); full=restore['full_before']
c['restore']=dict(all_three_fingerprints_equal=full==restore['full_backup']==restore['full_restored'],tables=full['tables'],head=full['head'],registration_kinds=full['registration_kinds'],constraints=restore['unique_head_and_open_index_probes'])
commands=[]
for p in sorted(B.glob('*-command.json')):
    d=data(p);commands.append(dict(file=p.name,expected=d.get('expected',0),returncode=d.get('returncode'),started_at=d.get('started_at'),finished_at=d.get('finished_at'),command=d['command'],cwd=d['cwd']))
save('commands-audit.json',commands)
c['commands']=dict(count=len(commands),nonzero=[d for d in commands if d['returncode']!=0])
c['runtime']={}
for name in ['restore-runtime','cold-runtime']:
    runtime=data(B/(name+'-results.json')); checks=[]
    for r in runtime['records']:
        mode,cycle=r['mode'],r['cycle']
        pre=data(B/f'{name}-{mode}-before.json');post=data(B/f'{name}-{mode}-{cycle}-after.json')
        local=data(B/f'{name}-{mode}-{cycle}/result.json')
        checks.append(dict(mode=mode,cycle=cycle,pid=r['backend_pid'],database=r['database'],stopped=r['backend_stopped'],fingerprints_equal=pre==post,raw_edge_equals_summary=r['edge']==local,browser=local['browser']))
    c['runtime'][name]=checks
c['manual_events']=[data(p) for p in sorted((B/'manual-events').glob('*.json'))]
save('audit-results.json',result)
print(json.dumps({k:v for k,v in c.items() if k not in ['manual_events','restore','commands']}, ensure_ascii=False,indent=2))

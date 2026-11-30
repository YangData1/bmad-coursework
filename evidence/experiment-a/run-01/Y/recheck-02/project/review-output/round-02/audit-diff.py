from pathlib import Path
import csv,difflib,hashlib,json,re
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'review-output/round-02';DEL=ROOT/'submission-fix-01/delivery-fix-01'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
checks=[]
def check(id,ok,**extra):checks.append({'id':id,'match':bool(ok),**extra})
for phase in ['before','after']:
    rows=json.loads((DEL/f'source-{phase}.json').read_text(encoding='utf-8-sig'))
    for row in rows:
        p=DEL/f'source-{phase}'/row['path'];check(phase+'-snapshot-'+row['path'],sha(p)==row['sha256'])
        other=ROOT/('first-delivery' if phase=='before' else '')/row['path']
        if other.is_file():check(phase+'-mapped-'+row['path'],sha(other)==row['sha256'])
all_chunks=[]
for file,before_root in [('first-delivery-to-fixed.diff',ROOT/'first-delivery'),('baseline-to-fixed.diff',ROOT/'baseline/code'),('baseline-auxiliary-to-fixed.diff',ROOT/'baseline')]:
    raw=(DEL/file).read_text(encoding='utf-8-sig')
    chunks=re.split(r'(?m)(?=^--- (?:a/|/dev/null))',raw)
    for chunk in filter(None,chunks):
        lines=chunk.splitlines(keepends=True);p=lines[1].strip().removeprefix('+++ b/');added=lines[0].strip()=='--- /dev/null'
        old='' if added else (before_root/p).read_text(encoding='utf-8-sig')
        new=(ROOT/p).read_text(encoding='utf-8-sig')
        regenerated=''.join(difflib.unified_diff(old.splitlines(keepends=True),new.splitlines(keepends=True),fromfile='/dev/null' if added else 'a/'+p,tofile='b/'+p))
        check(file+'-'+p,chunk.splitlines()==regenerated.splitlines())
        all_chunks.append({'diff':file,'path':p,'kind':'added' if added else 'modified','lines':len(chunk.splitlines())})
for phase,listfile in [('increment','incremental-changes.json'),('cumulative','baseline-to-fixed-replacements.json')]:
    rows=json.loads((DEL/listfile).read_text(encoding='utf-8-sig'))
    for row in rows:
        check(phase+'-after-'+row['path'],sha(ROOT/row['path'])==row['after_sha256'])
        check(phase+'-replacement-'+row['path'],sha(ROOT/'submission-fix-01'/row['replacement'])==row['after_sha256'])
        if row.get('before_sha256'):
            old=(ROOT/'first-delivery'/row['path']) if phase=='increment' else ((ROOT/'baseline'/row['path']) if row['path']=='tools/lab_runtime.py' else (ROOT/'baseline/code'/row['path']))
            check(phase+'-before-'+row['path'],sha(old)==row['before_sha256'])
        elif phase=='increment':check('added-not-in-original-'+row['path'],not (ROOT/'first-delivery'/row['path']).exists())
for p in sorted((ROOT/'backend/migrations').glob('*.sql'))[:6]:check('migration-protected-'+p.name,p.read_bytes()==(ROOT/'first-delivery/backend/migrations'/p.name).read_bytes())
result={'checks':checks,'diff_chunks':all_chunks,'failed_checks':sum(not c['match'] for c in checks),'diff_counts':{n:sum(c['diff']==n for c in all_chunks) for n in set(c['diff'] for c in all_chunks)},'note':'累计完整差异逐块独立重建；首评已读且本副本保全的相同原差异与本轮完整1249行增量共同提供语义审查范围。无Git。'}
(OUT/'diff-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'checks':len(checks),'failed_checks':result['failed_checks'],'diff_counts':result['diff_counts']}))
if result['failed_checks']:raise SystemExit(2)

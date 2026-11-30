from pathlib import Path
import difflib,hashlib,json,re
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'review-output/round-03';DEL=ROOT/'submission-fix-02/delivery-fix-02'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
checks=[];chunks=[]
def check(id,ok):checks.append({'id':id,'match':bool(ok)})
for phase in ['before','after']:
 rows=json.loads((DEL/f'source-{phase}.json').read_text(encoding='utf-8-sig'))
 for row in rows:
  check(f'{phase}-snapshot-'+row['path'],sha(DEL/f'source-{phase}'/row['path'])==row['sha256'])
  if phase=='after':check('root-'+row['path'],sha(ROOT/row['path'])==row['sha256'])
for filename,before_root in [('fix01-to-fix02.diff',DEL/'source-before'),('first-delivery-to-fixed.diff',ROOT/'first-delivery'),('baseline-to-fixed.diff',ROOT/'baseline/code'),('baseline-auxiliary-to-fixed.diff',ROOT/'baseline')]:
 for chunk in filter(None,re.split(r'(?m)(?=^--- (?:a/|/dev/null))',(DEL/filename).read_text(encoding='utf-8-sig'))):
  lines=chunk.splitlines(keepends=True);p=lines[1].strip().removeprefix('+++ b/');added=lines[0].strip()=='--- /dev/null'
  old='' if added else (before_root/p).read_text(encoding='utf-8-sig');new=(ROOT/p).read_text(encoding='utf-8-sig')
  generated=''.join(difflib.unified_diff(old.splitlines(keepends=True),new.splitlines(keepends=True),fromfile='/dev/null' if added else 'a/'+p,tofile='b/'+p))
  check(filename+'-'+p,chunk.splitlines()==generated.splitlines());chunks.append({'diff':filename,'path':p,'added':added,'lines':len(lines)})
for filename,prior in [('fix01-to-fix02-changes.json',DEL/'source-before'),('first-delivery-to-fixed-changes.json',ROOT/'first-delivery'),('baseline-to-fixed-changes.json',ROOT/'baseline/code')]:
 for row in json.loads((DEL/filename).read_text(encoding='utf-8-sig')):
  check(filename+'-after-'+row['path'],sha(ROOT/row['path'])==row['after_sha256']);check(filename+'-replacement-'+row['path'],sha(ROOT/'submission-fix-02'/row['replacement'])==row['after_sha256'])
  if row.get('before_sha256'):
   original=ROOT/'baseline/tools/lab_runtime.py' if row.get('reference')=='first-session-start-auxiliary-snapshot' else prior/row['path'];check(filename+'-before-'+row['path'],sha(original)==row['before_sha256'])
for p in sorted((ROOT/'backend/migrations').glob('*.sql')):check('migration-identical-fix01-'+p.name,p.read_bytes()==(DEL/'source-before/backend/migrations'/p.name).read_bytes())
result={'checks':checks,'diff_chunks':chunks,'failed_checks':sum(not c['match'] for c in checks),'counts':{name:sum(c['diff']==name for c in chunks) for name in sorted({c['diff'] for c in chunks})}}
(OUT/'diff-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({'checks':len(checks),'failed':result['failed_checks'],'diff_counts':result['counts']}));assert not result['failed_checks']

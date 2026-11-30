"""按本地原件独立重建逐文件差异；只写评审证据，不使用Git。"""
from pathlib import Path
import csv, difflib, hashlib, json, re
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'review-output/round-01'
records=[]
for filename in ['baseline.diff','auxiliary.diff']:
    raw=(ROOT/'submission/delivery'/filename).read_text(encoding='utf-8-sig')
    chunks=re.split(r'(?m)(?=^--- (?:a/|/dev/null))',raw)
    for chunk in filter(None,chunks):
        lines=chunk.splitlines(keepends=True)
        added=lines[0].strip()=='--- /dev/null'
        target=lines[1].strip().removeprefix('+++ b/')
        current=ROOT/target
        assert current.resolve().is_relative_to(ROOT)
        original=ROOT/('baseline/tools/lab_runtime.py' if filename=='auxiliary.diff' else 'baseline/code/'+target)
        before='' if added else original.read_text(encoding='utf-8-sig')
        after=current.read_text(encoding='utf-8-sig')
        regenerated=''.join(difflib.unified_diff(before.splitlines(keepends=True),after.splitlines(keepends=True),fromfile='/dev/null' if added else 'a/'+target,tofile='b/'+target))
        records.append({'path':target,'diff':filename,'kind':'added' if added else 'modified',
            'same_diff':chunk.splitlines()==regenerated.splitlines(),
            'current_sha256':hashlib.sha256(current.read_bytes()).hexdigest(),
            'original_sha256':None if added else hashlib.sha256(original.read_bytes()).hexdigest()})
with (ROOT/'submission/delivery/source-files.csv').open(encoding='utf-8-sig',newline='') as f: declared=list(csv.DictReader(f))
protected=[]
for r in declared:
    expected=r['status'] in ['modified','modified-auxiliary','added']
    actual=any(x['path']==r['path'] for x in records)
    protected.append({'path':r['path'],'declared':r['status'],'diff_presence_matches':expected==actual})
result={'files':records,'count':len(records),'modified':sum(r['kind']=='modified' for r in records),
    'added':sum(r['kind']=='added' for r in records),'all_diff_chunks_reproduced':all(r['same_diff'] for r in records),
    'source_inventory_matches_diff':all(r['diff_presence_matches'] for r in protected),'inventory':protected,
    'note':'文本差异按原交付的统一差异规则重建；原始文件字节摘要另由input-verification核验，未用换行规范化代替字节核验。'}
(OUT/'diff-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k not in ['files','inventory','note']}))
if not result['all_diff_chunks_reproduced'] or not result['source_inventory_matches_diff']:raise SystemExit(2)

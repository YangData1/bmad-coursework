"""在评审目录内重新构造完整差异；核对范围和两个manifest的映射，不执行Git。"""
import csv
from datetime import datetime
import difflib
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
SUB=ROOT/'submission'
DELIVERY=SUB/'evidence/implementation/1.7/development-01'
def sha(data):return hashlib.sha256(data).hexdigest()
def local(path):
    path=path.resolve()
    assert path.is_relative_to(ROOT)
    return path
with (DELIVERY/'code-before-after.csv').open(encoding='utf-8-sig',newline='') as stream:changes=list(csv.DictReader(stream))
patches=[];errors=[];counts={};changed=[]
for row in changes:
    relative=row['path'];path=local(SUB/relative)
    previous=local(DELIVERY/'before'/relative)
    old=previous.read_bytes() if row['before_sha256'] else b''
    new=path.read_bytes() if row['after_sha256'] else b''
    if row['before_sha256'] and (sha(old)!=row['before_sha256'] or len(old)!=int(row['before_bytes'])):errors.append('before:'+relative)
    if row['after_sha256'] and (sha(new)!=row['after_sha256'] or len(new)!=int(row['after_bytes'])):errors.append('after:'+relative)
    counts[row['status']]=counts.get(row['status'],0)+1
    if row['status']=='unchanged':
        if old!=new:errors.append('unchanged:'+relative)
        continue
    changed.append(relative)
    section=''.join(difflib.unified_diff(old.decode('utf-8-sig').splitlines(keepends=True),new.decode('utf-8-sig').splitlines(keepends=True),fromfile='a/'+relative if row['before_sha256'] else '/dev/null',tofile='b/'+relative if row['after_sha256'] else '/dev/null'))
    if section and not section.endswith('\n'):section+='\n'
    patches.append(section)
actual=(DELIVERY/'complete-diff.patch').read_bytes()
reconstructed=''.join(patches).encode('utf-8')
if actual!=reconstructed:errors.append('complete-diff.patch')
inputs=json.loads((ROOT/'REVIEW-INPUTS.json').read_text(encoding='utf-8-sig'))
source=[e['path'] for e in inputs['files'] if e['path'].startswith(('backend/','frontend/src/','frontend/tests/','tools/'))]
if set(source)-{r['path'] for r in changes}:errors.append('source omitted from before-after inventory')
executable=[e for e in inputs['files'] if e['path'].startswith(('backend/','frontend/','tools/')) or e['path'] in {'.gitattributes','.python-version','pyproject.toml','uv.lock','README.md','RUN-BASELINE.txt','BASELINE-ID.txt'}]
copy_errors=[]
for entry in executable:
    copied=local(SUB/entry['path'])
    current=local(ROOT/entry['path'])
    if sha(copied.read_bytes())!=entry['sha256'] or sha(current.read_bytes())!=entry['sha256']:copy_errors.append(entry['path'])
result={'at':datetime.now().astimezone().isoformat(),'inventory_rows':len(changes),'change_counts':counts,'changed_files':changed,
        'source_scope':source,'source_files_all_in_inventory':not(set(source)-{r['path'] for r in changes}),
        'original_patch_bytes':len(actual),'original_patch_lines':len(actual.splitlines()),'original_patch_sha256':sha(actual),
        'reconstructed_patch_sha256':sha(reconstructed),'full_patch_matches':actual==reconstructed,
        'executable_mapping_files':len(executable),'declared_executable_mapping_files':inputs['executable_file_count'],
        'executable_mapping_errors':copy_errors,'errors':errors,
        'note':'初次verify-inputs.ps1的125项是backend/frontend/tools及三个锁/版本入口的子集；本次纳入.gitattributes、README、RUN-BASELINE、BASELINE-ID后完整129项。不是文件摘要差异。'}
(OUT/'diff-completeness.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k not in {'changed_files','source_scope'}},ensure_ascii=False,indent=2))
assert not errors and not copy_errors and len(executable)==inputs['executable_file_count']

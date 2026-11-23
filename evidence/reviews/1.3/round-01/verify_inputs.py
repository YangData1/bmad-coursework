"""Validate supplied patches against HEAD+actual files without generating a snapshot."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent
BASE='49c0d668d1ad6ad13bc99ae3f665d8616e708598'
def blob(path):return subprocess.check_output(['git','show',f'{BASE}:{path}'],cwd=ROOT,stderr=subprocess.PIPE)
def sha(raw):return hashlib.sha256(raw).hexdigest()

def patch_checks(name):
    patch=(ROOT/'evidence/reviews/1.3/delivery-01'/name).read_text(encoding='utf-8')
    checks=[]
    for section in re.split(r'^diff --git ',patch,flags=re.M)[1:]:
        lines=section.splitlines(keepends=True)
        header=lines[0].rstrip('\n')
        path=header.split(' b/',1)[1]
        is_new=any(line.startswith('new file mode') for line in lines[:4])
        original=[] if is_new else blob(path).decode('utf-8').splitlines(keepends=True)
        reconstructed=[]; cursor=0; added=0; removed=0
        i=0
        while i<len(lines):
            match=re.match(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@',lines[i])
            if not match:i+=1;continue
            start=int(match[1]); count=int(match[2] or '1')
            target=start-1 if count else start
            reconstructed.extend(original[cursor:target]);cursor=target;i+=1
            while i<len(lines) and not lines[i].startswith('@@ '):
                line=lines[i]; i+=1
                if line.startswith('\\ No newline'):continue
                if line.startswith(' '):
                    assert original[cursor].rstrip('\r\n')==line[1:].rstrip('\r\n'),path
                    reconstructed.append(line[1:]);cursor+=1
                elif line.startswith('-'):
                    assert original[cursor].rstrip('\r\n')==line[1:].rstrip('\r\n'),path
                    cursor+=1;removed+=1
                elif line.startswith('+'):reconstructed.append(line[1:]);added+=1
        reconstructed.extend(original[cursor:])
        actual=(ROOT/path).read_text(encoding='utf-8').replace('\r\n','\n')
        assert ''.join(reconstructed).replace('\r\n','\n')==actual,path
        checks.append({'path':path,'new_file':is_new,'added':added,'removed':removed,'matches_worktree_text':True})
    return {'name':name,'sha256':sha((ROOT/'evidence/reviews/1.3/delivery-01'/name).read_bytes()),'checks':checks,'files':len(checks),'added':sum(c['added'] for c in checks),'removed':sum(c['removed'] for c in checks)}

protected=['AGENTS.md','_bmad-output/project-context.md','backend/migrations/0001_schema_metadata.sql','backend/migrations/0002_registration.sql','.gitattributes','uv.lock','frontend/package-lock.json','frontend/src/auth.js','frontend/src/api.js','frontend/src/registration.js','backend/app/services/registration_inputs.py']
checks=[]
for path in protected:
    actual=(ROOT/path).read_bytes(); previous=blob(path)
    assert actual==previous,path
    checks.append({'path':path,'sha256':sha(actual),'raw_bytes_equal_to_HEAD':True})
result={'patches':[patch_checks('source.patch'),patch_checks('documents.patch')],'protected_files':checks,'sql':[]}
for path in sorted((ROOT/'backend/migrations').glob('*.sql')):
    raw=path.read_bytes()
    assert b'\r' not in raw
    result['sql'].append({'path':path.relative_to(ROOT).as_posix(),'sha256':sha(raw),'cr_bytes':raw.count(b'\r')})
(OUT/'input-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'patch_stats':[{k:p[k] for k in ('name','files','added','removed')} for p in result['patches']],'protected_files_equal':len(checks),'all_sql_lf':True},ensure_ascii=False))

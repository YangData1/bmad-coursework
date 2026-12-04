"""汇总逐项结果与源码差异，不修改原失败和评审结论。"""
import difflib
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[2]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=True,indent=2)+'\n',encoding='utf-8')

rows={}
for label in ['git-before-01','isolation-before-01','git-after-01','git-after-02','ordinary-after-01','ordinary-after-02']:
    tree=ET.parse(OUT/(label+'.xml'))
    rows[label]=[dict(name=c.attrib['name'],module=c.attrib['classname'],
        result='failed' if c.find('failure') is not None else 'error' if c.find('error') is not None else 'skipped' if c.find('skipped') is not None else 'passed')
        for c in tree.iter('testcase')]
save(OUT/'d22-results.json',rows)
files=['backend/tests/test_git_checkout.py','backend/tests/test_git_checkout_isolation.py']
patch=[]
for name in files:
    before=(OUT/'before'/Path(name).name)
    old=before.read_text(encoding='utf-8').splitlines(keepends=True) if before.exists() else []
    new=(ROOT/name).read_text(encoding='utf-8').splitlines(keepends=True)
    patch.append(f'diff --git a/{name} b/{name}\n')
    if not before.exists():patch.append('new file mode 100644\n')
    patch.extend(difflib.unified_diff(old,new,fromfile='a/'+name if before.exists() else '/dev/null',tofile='b/'+name))
(OUT/'d22-source.patch').write_text(''.join(patch),encoding='utf-8',newline='\n')
save(OUT/'d22-delivery.json',dict(baseline='bb6ef6a6c1e20128467847f933f063ac08599a96',
    independent_review=False,d22_status='open-awaiting-independent-review',
    files=[dict(path=n,size=(ROOT/n).stat().st_size,sha256=digest(ROOT/n)) for n in files],
    patch_sha256=digest(OUT/'d22-source.patch'),
    historical_before=[dict(path=str(p.relative_to(ROOT)),sha256=digest(p)) for p in sorted((OUT/'before').glob('*'))]))
print(json.dumps({k:dict(total=len(v),passed=sum(r['result']=='passed' for r in v)) for k,v in rows.items()}))

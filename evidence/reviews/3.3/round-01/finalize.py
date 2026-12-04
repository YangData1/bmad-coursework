"""Final read-only scope checks and review-directory manifest."""
from audit import ROOT,OUT,read,sha,git,save
from pathlib import Path
from datetime import datetime,timezone,timedelta
import json,re
delivery=read('evidence/acceptance/3.3/delivery/manifest.json')
assert not git('diff','--cached','--name-only').strip()
index=Path(git('rev-parse','--git-path','index').decode().strip())
if not index.is_absolute():index=ROOT/index
assert sha(index)==delivery['git_index_sha256']
for section in ['source_files','build_files','changes']:
    for entry in delivery[section]:assert sha(ROOT/entry['path'])==entry['sha256'],entry['path']
for p,h in delivery['protected_files'].items():assert sha(ROOT/p)==h,p
approval=read('evidence/acceptance/3.3/spec-approval.json')
text=(ROOT/approval['spec']).read_text(encoding='utf-8')
import hashlib
assert hashlib.sha256(re.search(r'<frozen-after-approval[\s\S]*?</frozen-after-approval>',text).group().encode()).hexdigest()==approval['frozen_block_sha256']
links=[]
for name in ['report.md','handoff.md','code-review-notes.md','tool-failures.md']:
    for target in re.findall(r'\]\(([^)]+)\)',(OUT/name).read_text(encoding='utf-8')):
        assert (OUT/target).is_file(),(name,target)
        links.append(dict(file=name,target=target))
v=json.loads((OUT/'verification.json').read_text(encoding='utf-8'))
assert v['backend']['actual_executed']==1099
for folder,count in [('transfer-runtime-01',19),('back-shared-01',4)]:
    data=json.loads((OUT/folder/'results.json').read_text(encoding='utf-8'))
    assert len(data['modes'])==2
    for mode in data['modes']:
        detail=mode.get('edge',mode)
        assert detail['passed'] and len(detail['checks'])==count and all(c['passed'] for c in detail['checks'])
race=json.loads((OUT/'navigation-race-01/results.json').read_text(encoding='utf-8'))
assert len(race['scenarios'])==4 and all(s['passed'] for s in race['scenarios'])
save('final-audit.json',dict(passed=True,observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),index_unchanged=True,delivery_source_build_documents_protected_unchanged=True,frozen_spec_intent_matches=True,relative_links_checked=len(links),human_acceptance=None,git_operations='read-only',review_only=True))
entries=[dict(path=p.relative_to(ROOT).as_posix(),size=p.stat().st_size,sha256=sha(p)) for p in sorted(OUT.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.name!='manifest.json']
save('manifest.json',dict(files=entries,includes_original_backend_gbk_and_decoded_utf8=True,does_not_copy_old_evidence=True))
print('Final audit passed; review evidence files:',len(entries))

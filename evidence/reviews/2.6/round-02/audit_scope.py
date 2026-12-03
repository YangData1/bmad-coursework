"""Independent raw-byte and full/increment patch audit; no index operations."""
import datetime
import difflib
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
REPAIR = ROOT / 'evidence/acceptance/2.6/repair-01'
DELIVERY = REPAIR / 'delivery'
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path): return path.read_text(encoding='utf-8')
def git(*args): return subprocess.check_output(['git','-c','core.quotepath=false',*args],cwd=ROOT,stderr=subprocess.PIPE)
def normalized(data): return data.decode('utf-8').replace('\r\n','\n').replace('\r','\n')

def apply(section, original):
    lines = section.splitlines(keepends=True)
    old = original.splitlines(keepends=True)
    result=[]; cursor=0; index=3
    while index < len(lines):
        match=re.match(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@',lines[index])
        assert match, lines[index]
        count=int(match[2]) if match[2] is not None else 1
        offset=int(match[1])-1 if count else int(match[1])
        result.extend(old[cursor:offset]);cursor=offset;index+=1
        while index < len(lines) and not lines[index].startswith('@@ '):
            line=lines[index];index+=1
            if line[0] in ' -':
                assert old[cursor]==line[1:]
                if line[0]==' ':result.append(old[cursor])
                cursor+=1
            elif line[0]=='+':result.append(line[1:])
            else:raise AssertionError(line)
    return ''.join(result+old[cursor:])

manifest=json.loads(read(DELIVERY/'manifest.json'))
pre=json.loads(read(REPAIR/'preflight.json'))
base=manifest['baseline']
assert git('cat-file','-t',base).strip()==b'commit'
assert git('rev-parse','HEAD').decode().strip()==base
assert git('branch','--show-current').strip()==b'main'
index=Path(git('rev-parse','--git-path','index').decode().strip())
if not index.is_absolute():index=ROOT/index
assert sha(index)==manifest['git_index_sha256']==pre['index_sha256']
assert not git('diff','--cached','--name-only').strip()
counts={}
for key in ['source_files','build_files','changes']:
    counts[key]=len(manifest[key])
    for entry in manifest[key]:
        path=ROOT/entry['path']
        assert path.stat().st_size==entry['size'] and sha(path)==entry['sha256'],entry['path']
repair_evidence=json.loads(read(DELIVERY/'evidence-manifest.json'))
for entry in repair_evidence:
    assert sha(ROOT/entry['path'])==entry['sha256'],entry['path']
for group in ['protected','original_evidence']:
    for name,digest in pre[group].items():assert sha(ROOT/name)==digest,name
oldmanifest=json.loads(read(ROOT/'evidence/acceptance/2.6/delivery/manifest.json'))
oldchanges={e['path']:e for e in oldmanifest['changes']}
first={}
for filename in ['source.patch','documents.patch']:
    for section in re.split(r'(?m)^diff --git ',read(ROOT/'evidence/acceptance/2.6/delivery'/filename))[1:]:
        name=section.splitlines()[0].split(' b/',1)[1]
        old='' if oldchanges[name]['new'] else normalized(git('show',base+':'+name))
        first[name]=apply(section,old)
oldsource={e['path']:e for e in oldmanifest['source_files']}
allchanges={e['path']:e for e in manifest['changes']}
patches={}
increments=[]
for filename,digest in manifest['patches'].items():
    assert sha(DELIVERY/filename)==digest
    text=read(DELIVERY/filename); rebuilt=[]; paths=[]
    for section in re.split(r'(?m)^diff --git ',text)[1:]:
        name=section.splitlines()[0].split(' b/',1)[1];paths.append(name)
        if '-increment' in filename:
            increments.append(name)
            if name in first:old=first[name]
            elif name not in oldsource:old=''
            else:
                raw=git('show',base+':'+name)
                assert hashlib.sha256(raw).hexdigest()==oldsource[name]['sha256']
                old=normalized(raw)
        else:old='' if allchanges[name]['new'] else normalized(git('show',base+':'+name))
        current=read(ROOT/name)
        assert apply(section,old)==current,name
        rebuilt.append('diff --git a/'+name+' b/'+name+'\n')
        rebuilt.extend(difflib.unified_diff(old.splitlines(keepends=True),current.splitlines(keepends=True),fromfile='a/'+name if old else '/dev/null',tofile='b/'+name,n=3))
    assert ''.join(rebuilt)==text,filename
    patches[filename]=dict(files=paths,lines=len(text.splitlines()),reconstructed=True)
assert sorted(increments)==manifest['repair_increment_paths']
changed_from_first=[e['path'] for e in manifest['source_files'] if e['path'] in oldsource and e['sha256']!=oldsource[e['path']]['sha256']]
backend=[e for e in manifest['source_files'] if e['path'].startswith('backend/')]
assert all(e['sha256']==oldsource[e['path']]['sha256'] for e in backend)
changed=set(git('diff','--name-only',base).decode('utf-8').splitlines())
untracked=set(git('ls-files','--others','--exclude-standard').decode('utf-8').splitlines())
unexpected=[p for p in changed|untracked if p not in allchanges and not p.startswith(('evidence/acceptance/2.6/','evidence/reviews/2.6/','evidence/reviews/2.4/round-01/empty-npm-config/cache/'))]
assert not unexpected,unexpected
with tempfile.NamedTemporaryFile(prefix='review-2-6-recheck-full-',suffix='.patch',delete=False) as f:
    f.write((DELIVERY/'source.patch').read_bytes()+(DELIVERY/'documents.patch').read_bytes());diff=f.name
result=dict(observed_at=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),baseline=base,branch='main',counts=counts,
            repair_evidence_files=len(repair_evidence),original_evidence_files=len(pre['original_evidence']),protected=len(pre['protected']),
            original_history_unchanged=True,backend_same_bytes=len(backend),changed_from_first=changed_from_first,
            patches=patches,index_sha256=sha(index),staged_changes=False,unexpected=unexpected,complete_diff=diff)
label=sys.argv[1] if len(sys.argv)>1 else 'scope-before'
destination=OUT/(label+'.json');assert not destination.exists()
destination.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))

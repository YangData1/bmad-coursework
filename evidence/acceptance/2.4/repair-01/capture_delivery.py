"""R24-01：保留首轮原件，新建修复交付及修前→修后增量，Git只读。"""
from datetime import datetime,timezone,timedelta
from pathlib import Path
import difflib
import hashlib
import json
import subprocess
import tempfile
ROOT=Path(__file__).resolve().parents[4]
REPAIR=Path(__file__).resolve().parent
OUTPUT=REPAIR/'delivery'
BASELINE='4c299d5c5f1a3f4710e2971e3ed19a4945df6ece'

def git(*args):return subprocess.check_output(['git','-c','core.quotepath=false',*args],cwd=ROOT,stderr=subprocess.PIPE)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def entry(name):
    p=ROOT/name
    return dict(path=name,size=p.stat().st_size,sha256=sha(p))

def main():
    before=json.loads((REPAIR/'preflight.json').read_text(encoding='utf-8'))
    assert git('rev-parse','HEAD').decode().strip()==BASELINE==before['head']
    index=Path(git('rev-parse','--git-path','index').decode().strip())
    if not index.is_absolute():index=ROOT/index
    assert sha(index)==before['index_sha256'] and not git('diff','--cached','--name-only').strip()
    for item in before['protected']+before['original_evidence']:
        assert sha(ROOT/item['path'])==item['sha256'],'原件变化：'+item['path']
    tracked=set(git('diff','--name-only',BASELINE).decode('utf-8').splitlines())
    untracked=set(git('ls-files','--others','--exclude-standard').decode('utf-8').splitlines())
    source=sorted(p for p in tracked|untracked if p.startswith(('backend/','frontend/','scripts/')))
    documents=sorted(p for p in tracked|untracked if p in ['README.md','evidence/sprints/sprint-2/progress.md'] or p.startswith('_bmad-output/implementation-artifacts/'))
    all_sources=sorted(set(git('ls-files','-co','--exclude-standard','--','backend','frontend','scripts','pyproject.toml','uv.lock',
        '.python-version','.gitattributes','config.example.toml','.env.example').decode('utf-8').splitlines()))
    source_before={p['path']:p['sha256'] for p in before['sources_before']}
    increment=sorted(p for p in all_sources if (ROOT/p).is_file() and sha(ROOT/p)!=source_before.get(p))
    # 每个修前既有源码都必须有精确快照，禁止从旧HEAD冒充评审时未提交版本。
    for p in increment:
        assert p not in source_before or (REPAIR/'before'/p).is_file(),'缺修前原字节：'+p
    document_before=json.loads((REPAIR/'documents-before.json').read_text(encoding='utf-8'))
    for item in document_before:
        assert sha(REPAIR/'before'/item['path'])==item['sha256']
    document_increment=[item['path'] for item in document_before if sha(ROOT/item['path'])!=item['sha256']]
    def patch(paths,incremental=False):
        result=[]
        for name in paths:
            if incremental:
                p=REPAIR/'before'/name
                old=p.read_text(encoding='utf-8') if p.is_file() else ''
                existed=p.is_file()
            else:
                old=git('show',BASELINE+':'+name).decode('utf-8').replace('\r\n','\n') if name in tracked else ''
                existed=name in tracked
            new=(ROOT/name).read_text(encoding='utf-8') if (ROOT/name).is_file() else ''
            result.append('diff --git a/'+name+' b/'+name+'\n')
            result.extend(difflib.unified_diff(old.splitlines(keepends=True),new.splitlines(keepends=True),
                fromfile='a/'+name if existed else '/dev/null',tofile='b/'+name,n=3))
        return ''.join(result)
    OUTPUT.mkdir(exist_ok=True)
    contents={'source.patch':patch(source),'documents.patch':patch(documents),
        'source-increment.patch':patch(increment,True),'documents-increment.patch':patch(document_increment,True)}
    for name,value in contents.items():(OUTPUT/name).write_text(value,encoding='utf-8',newline='\n')
    with tempfile.NamedTemporaryFile(prefix='story-2-4-repair-01-',suffix='.patch',delete=False) as stream:
        stream.write(contents['source.patch'].encode('utf-8'));temp=stream.name
    manifest=dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),baseline=BASELINE,head=BASELINE,
        branch=git('branch','--show-current').decode().strip(),git_index_sha256=sha(index),git_index_unchanged=True,
        source_files=[entry(p) for p in all_sources if (ROOT/p).is_file()],
        build_files=[entry(p.relative_to(ROOT).as_posix()) for p in sorted((ROOT/'frontend/dist').rglob('*')) if p.is_file()],
        changes=[entry(p)|dict(new=p in untracked) for p in source+documents],
        repair_source_changes=[entry(p)|dict(new_since_review=p not in source_before) for p in increment],
        repair_document_changes=[entry(p) for p in document_increment],
        protected=before['protected'],original_evidence_verified_count=len(before['original_evidence']),
        original_evidence_manifest='evidence/acceptance/2.4/repair-01/preflight.json',
        previous_delivery='evidence/acceptance/2.4/delivery/manifest.json',
        patches={name:sha(OUTPUT/name) for name in contents},temp_source_diff=temp,
        patch_scope='source含相对真实HEAD完整源码和新增全文；increment严格相对本次修前原字节，不覆盖首轮交付/评审',
        finding='R24-01',finding_status='已修复待原评审复验，未关闭',story_status='review',human_acceptance=None)
    (OUTPUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (OUTPUT/'status.txt').write_bytes(git('status','--short','--branch'))
    files=[entry(p.relative_to(ROOT).as_posix()) for p in sorted(REPAIR.rglob('*')) if p.is_file() and p!=OUTPUT/'evidence-manifest.json']
    (OUTPUT/'evidence-manifest.json').write_text(json.dumps(files,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(baseline=BASELINE,full_source_files=len(source),repair_source_files=increment,
        full_source_lines=len(contents['source.patch'].splitlines()),increment_lines=len(contents['source-increment.patch'].splitlines()),
        original_evidence_verified=len(before['original_evidence']),evidence_files=len(files),temp_source_diff=temp),ensure_ascii=False))

if __name__=='__main__':main()

"""R25-01只读封存：真实HEAD完整故事diff、修复增量、原字节/构建指纹；不覆盖首交付/首评。"""
from datetime import datetime, timezone, timedelta
import difflib
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent
BASELINE='a0b9dfd65b29c27b0bc6f30f90e53d8ab1331c0a'
def git(*args):return subprocess.check_output(['git','-c','core.quotepath=false',*args],cwd=ROOT,stderr=subprocess.PIPE)
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def entry(name):
    path=ROOT/name
    return dict(path=name,size=path.stat().st_size,sha256=digest(path))
def patch(names,old):
    result=[]
    for name in names:
        before=old(name);current=(ROOT/name).read_bytes() if (ROOT/name).exists() else b''
        a=before.decode('utf-8').replace('\r\n','\n');b=current.decode('utf-8').replace('\r\n','\n')
        result.append('diff --git a/'+name+' b/'+name+'\n')
        result.extend(difflib.unified_diff(a.splitlines(keepends=True),b.splitlines(keepends=True),fromfile='a/'+name if before else '/dev/null',tofile='b/'+name,n=3))
    return ''.join(result)
def main():
    pre=json.loads((OUT/'preflight.json').read_text(encoding='utf-8'))
    first=json.loads((ROOT/'evidence/acceptance/2.5/delivery/manifest.json').read_text(encoding='utf-8'))
    assert git('rev-parse','HEAD').decode().strip()==BASELINE==pre['head']
    index=Path(git('rev-parse','--git-path','index').decode().strip())
    if not index.is_absolute():index=ROOT/index
    assert digest(index)==pre['index_sha256'] and not git('diff','--cached','--name-only').strip()
    for name,value in pre['protected_evidence'].items():assert digest(ROOT/name)==value,name
    for item in first['protected']:assert digest(ROOT/item['path'])==item['sha256'],item['path']
    approval=json.loads((ROOT/'evidence/acceptance/2.5/spec-approval.json').read_text(encoding='utf-8'))
    frozen=re.search(r'<frozen-after-approval[\s\S]*?</frozen-after-approval>',(ROOT/approval['spec']).read_text(encoding='utf-8')).group()
    assert hashlib.sha256(frozen.encode()).hexdigest()==approval['frozen_block_sha256']
    tracked=set(git('diff','--name-only',BASELINE).decode('utf-8').splitlines())
    untracked=set(git('ls-files','--others','--exclude-standard').decode('utf-8').splitlines())
    names=tracked|untracked
    sources=sorted(n for n in names if n.startswith(('backend/','frontend/','scripts/')))
    documents=sorted(n for n in names if n in ['README.md','decision-log.md','evidence/sprints/sprint-2/progress.md'] or n.startswith('_bmad-output/implementation-artifacts/'))
    def old_head(n):return git('show',BASELINE+':'+n) if n in tracked else b''
    initial={i['path']:i['sha256'] for i in pre['initial_source_files']}
    increment=[n for n in sources if digest(ROOT/n)!=initial.get(n)]
    def old_repair(n):
        p=OUT/'before'/n
        if n in initial:
            assert p.is_file() and digest(p)==initial[n], '缺少可验证修前字节：'+n
            return p.read_bytes()
        return b''
    delivery=OUT/'delivery';delivery.mkdir(exist_ok=True)
    texts={'source.patch':patch(sources,old_head),'source-increment.patch':patch(increment,old_repair),'documents.patch':patch(documents,old_head)}
    before_docs=[n for n in documents if (OUT/'before'/n).exists()]
    texts['documents-increment.patch']=patch(before_docs,lambda n:(OUT/'before'/n).read_bytes())
    for name,value in texts.items():(delivery/name).write_text(value,encoding='utf-8',newline='\n')
    with tempfile.NamedTemporaryFile(prefix='story-2-5-r25-01-full-',suffix='.patch',delete=False) as stream:
        stream.write(texts['source.patch'].encode());temporary=stream.name
    source_names=git('ls-files','-co','--exclude-standard','--','backend','frontend','scripts','pyproject.toml','uv.lock','.python-version','.gitattributes','config.example.toml','.env.example').decode('utf-8').splitlines()
    result=dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),baseline=BASELINE,head=BASELINE,branch=git('branch','--show-current').decode().strip(),
        prior_delivery='evidence/acceptance/2.5/delivery/manifest.json',prior_review='evidence/reviews/2.5/round-01/report.md',
        git_index_sha256=digest(index),git_index_unchanged=True,prior_evidence_unchanged=True,protected=first['protected'],frozen_block_unchanged=True,
        source_files=[entry(n) for n in sorted(set(source_names)) if (ROOT/n).is_file()],build_files=[entry(p.relative_to(ROOT).as_posix()) for p in sorted((ROOT/'frontend/dist').rglob('*')) if p.is_file()],
        source_changes=[entry(n)|dict(new=n in untracked) for n in sources],repair_increment=[entry(n)|dict(new_in_repair=n not in initial) for n in increment],
        document_changes=[entry(n) for n in documents],patches={n:digest(delivery/n) for n in texts},temporary_full_source_diff=temporary,
        source_diff_lines=len(texts['source.patch'].splitlines()),increment_lines=len(texts['source-increment.patch'].splitlines()),
        patch_format='完整源码自真实HEAD；修复增量自首交付/修前原字节，新增全文；文本LF/摘要为磁盘原字节，无ZIP/旧封存树复制',
        excluded_existing_cache='evidence/reviews/2.4/round-01/empty-npm-config/cache/',review_issue='R25-01',review_issue_closed=False,human_acceptance=None)
    (delivery/'manifest.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (delivery/'status.txt').write_bytes(git('status','--short','--branch'))
    entries=[entry(p.relative_to(ROOT).as_posix()) for p in sorted(OUT.rglob('*')) if p.is_file() and p!=delivery/'evidence-manifest.json']
    (delivery/'evidence-manifest.json').write_text(json.dumps(entries,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(source_files_changed=len(sources),increment_files=len(increment),source_lines=result['source_diff_lines'],increment_lines=result['increment_lines'],temporary_full_source_diff=temporary,evidence_files=len(entries)),ensure_ascii=False))
if __name__=='__main__':main()

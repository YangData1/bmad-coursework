"""R32-01修复：原证据原字节保护、完整3.2差异和修前增量；无Git写入或ZIP。"""
from datetime import datetime,timezone,timedelta
import difflib,hashlib,json,re,subprocess,sys,tempfile
from pathlib import Path
from verify_runtime import ROOT
FIX=ROOT/'evidence/reviews/3.2/fix-001';OUT=FIX/'delivery'
def git(*a):return subprocess.check_output(['git','-c','core.quotepath=false',*a],cwd=ROOT,stderr=subprocess.PIPE)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def text(raw):return raw.decode('utf-8').replace('\r\n','\n').replace('\r','\n')


def main():
    sys.stdout.reconfigure(encoding='utf-8');before=json.loads((FIX/'before-state.json').read_text(encoding='utf-8'))
    assert git('rev-parse','HEAD').decode().strip()==before['head']
    assert git('branch','--show-current').decode().strip()==before['branch']
    index=Path(git('rev-parse','--git-path','index').decode().strip());index=index if index.is_absolute() else ROOT/index
    assert sha(index)==before['git_index_sha256'] and not git('diff','--cached','--name-only').strip()
    for name,digest in before['protected_files'].items():assert sha(ROOT/name)==digest,name
    approval=json.loads((ROOT/'evidence/acceptance/3.2/spec-approval.json').read_text(encoding='utf-8'))
    frozen=re.search(r'<frozen-after-approval[\s\S]*?</frozen-after-approval>',(ROOT/approval['spec']).read_text(encoding='utf-8')).group()
    assert hashlib.sha256(frozen.encode()).hexdigest()==approval['frozen_block_sha256']
    tracked=set(text(git('diff','--name-only',before['head'])).splitlines())
    untracked=set(text(git('ls-files','--others','--exclude-standard')).splitlines());changed=tracked|untracked
    sources=sorted(p for p in changed if p.startswith(('backend/','frontend/','scripts/')))
    documents=sorted(p for p in changed if p in ['README.md','decision-log.md','evidence/sprints/sprint-2/progress.md'] or p.startswith('_bmad-output/implementation-artifacts/'))
    fix_sources=[p for p in sources if sha(ROOT/p)!=before['source_fingerprints'].get(p)]
    fix_documents=[p for p in documents if sha(ROOT/p)!=before['source_fingerprints'].get(p)]
    def patch(paths,fix=False):
        chunks=[]
        for name in paths:
            exists=name in (before['source_fingerprints'] if fix else tracked)
            if fix and exists:
                raw=(FIX/'before-source'/name).read_bytes();assert hashlib.sha256(raw).hexdigest()==before['source_fingerprints'][name]
                old=text(raw)
            else:old=text(git('show',before['head']+':'+name)) if exists else ''
            chunks.append('diff --git a/'+name+' b/'+name+'\n')
            chunks.extend(difflib.unified_diff(old.splitlines(keepends=True),text((ROOT/name).read_bytes()).splitlines(keepends=True),fromfile='a/'+name if exists else '/dev/null',tofile='b/'+name,n=3))
        return ''.join(chunks)
    OUT.mkdir(exist_ok=True)
    outputs={'source.patch':patch(sources),'documents.patch':patch(documents),'fix-only.patch':patch(fix_sources,True),'fix-documents.patch':patch(fix_documents,True)}
    for name,value in outputs.items():(OUT/name).write_text(value,encoding='utf-8',newline='\n')
    with tempfile.NamedTemporaryFile(prefix='story-3-2-r32-fix-',suffix='.patch',delete=False) as stream:
        stream.write((outputs['source.patch']+outputs['documents.patch']).encode());diff=stream.name
    def entry(name):
        p=ROOT/name;return dict(path=name,size=p.stat().st_size,sha256=sha(p))
    all_sources=set(text(git('ls-files','-co','--exclude-standard','--','backend','frontend','scripts','pyproject.toml','uv.lock','.python-version','.gitattributes')).splitlines())
    baseline=json.loads((ROOT/'evidence/acceptance/3.2/before-state.json').read_text(encoding='utf-8'))
    manifest=dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),baseline=before['head'],head=before['head'],branch=before['branch'],
        git_index_sha256=sha(index),git_index_unchanged=True,before_state_sha256=sha(FIX/'before-state.json'),
        source_files=[entry(p) for p in sorted(all_sources) if (ROOT/p).is_file()],
        build_files=[entry(p.relative_to(ROOT).as_posix()) for p in sorted((ROOT/'frontend/dist').rglob('*')) if p.is_file()],
        changes=[entry(p)|dict(new=p in untracked) for p in sources+documents],fix_sources=[entry(p) for p in fix_sources],fix_documents=[entry(p) for p in fix_documents],
        patches={name:sha(OUT/name) for name in outputs},temp_complete_diff=diff,
        preserved_prior_files=before['protected_files'],excluded_existing_untracked=baseline['exclusions'],
        first_review='需修改',issue='R32-01',issue_status='open，开发修复待原评审独立复验',independent_issue_closure=False,human_acceptance=None,
        format='完整差异含全部新增源码全文；修复增量相对已核对修前工作区；指纹按原字节；无Git暂存/ZIP或复制旧证据')
    (OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    entries=[entry(p.relative_to(ROOT).as_posix()) for p in sorted(FIX.rglob('*')) if p.is_file() and p!=OUT/'evidence-manifest.json']
    (OUT/'evidence-manifest.json').write_text(json.dumps(entries,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(sources=len(sources),fix_sources=len(fix_sources),fix_documents=len(fix_documents),complete_diff=diff,evidence_files=len(entries)),ensure_ascii=False))


if __name__=='__main__':main()

"""R31-01：保留原交付/首评，生成真实基线完整差异、修复增量及原字节指纹。"""
from datetime import datetime,timezone,timedelta
import difflib,hashlib,json,re,subprocess,sys,tempfile
from pathlib import Path
from verify_runtime import ROOT

FIX=ROOT/'evidence/reviews/3.1/fix-001'
OUT=FIX/'delivery'


def git(*args):return subprocess.check_output(['git','-c','core.quotepath=false',*args],cwd=ROOT)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def text(raw):return raw.decode('utf-8').replace('\r\n','\n').replace('\r','\n')


def main():
    sys.stdout.reconfigure(encoding='utf-8');before=json.loads((FIX/'before-state.json').read_text(encoding='utf-8'))
    assert git('rev-parse','HEAD').decode().strip()==before['head']
    assert git('branch','--show-current').decode().strip()==before['branch']
    index=Path(git('rev-parse','--git-path','index').decode().strip());index=index if index.is_absolute() else ROOT/index
    assert sha(index)==before['git_index_sha256'] and not git('diff','--cached','--name-only').strip()
    for name,digest in before['protected_files'].items():assert sha(ROOT/name)==digest,name
    approval=json.loads((ROOT/'evidence/acceptance/3.1/spec-approval.json').read_text(encoding='utf-8'))
    frozen=re.search(r'<frozen-after-approval[\s\S]*?</frozen-after-approval>',(ROOT/approval['spec']).read_text(encoding='utf-8')).group()
    assert hashlib.sha256(frozen.encode()).hexdigest()==approval['frozen_block_sha256']
    tracked=set(text(git('diff','--name-only',before['head'])).splitlines())
    untracked=set(text(git('ls-files','--others','--exclude-standard')).splitlines());changed=tracked|untracked
    sources=sorted(p for p in changed if p.startswith(('backend/','frontend/','scripts/')))
    documents=sorted(p for p in changed if p in ['README.md','decision-log.md','evidence/sprints/sprint-2/progress.md'] or p.startswith('_bmad-output/implementation-artifacts/'))
    fix_sources=[p for p in sources if sha(ROOT/p)!=before['source_fingerprints'].get(p)]
    fix_documents=[p for p in documents if sha(ROOT/p)!=before['source_fingerprints'].get(p)]
    document_prefixes=json.loads((FIX/'before-document-prefixes.json').read_text(encoding='utf-8'))
    def patch(paths,fix_only=False):
        parts=[]
        for name in paths:
            if fix_only:
                original=FIX/'before-source'/name
                if name in before['source_fingerprints']:
                    if original.is_file():raw=original.read_bytes()
                    else:raw=(ROOT/name).read_bytes()[:document_prefixes[name]['size']]
                    assert hashlib.sha256(raw).hexdigest()==before['source_fingerprints'][name],name
                    old=text(raw);exists=True
                else:old='';exists=False
            else:old=text(git('show',before['head']+':'+name)) if name in tracked else '';exists=name in tracked
            parts.append('diff --git a/'+name+' b/'+name+'\n')
            parts.extend(difflib.unified_diff(old.splitlines(keepends=True),text((ROOT/name).read_bytes()).splitlines(keepends=True),
                         fromfile='a/'+name if exists else '/dev/null',tofile='b/'+name,n=3))
        return ''.join(parts)
    OUT.mkdir(exist_ok=True)
    outputs={'source.patch':patch(sources),'documents.patch':patch(documents),
             'fix-only.patch':patch(fix_sources,True),'fix-documents.patch':patch(fix_documents,True)}
    for name,value in outputs.items():(OUT/name).write_text(value,encoding='utf-8',newline='\n')
    with tempfile.NamedTemporaryFile(prefix='story-3-1-r31-fix-',suffix='.patch',delete=False) as stream:
        stream.write((outputs['source.patch']+outputs['documents.patch']).encode());diff_file=stream.name
    def entry(name):
        p=ROOT/name;return dict(path=name,size=p.stat().st_size,sha256=sha(p))
    all_sources=set(text(git('ls-files','-co','--exclude-standard','--','backend','frontend','scripts','pyproject.toml','uv.lock','.python-version','.gitattributes')).splitlines())
    baseline=json.loads((ROOT/'evidence/acceptance/3.1/baseline.json').read_text(encoding='utf-8'))
    for name,digest in baseline['existing_untracked_sha256'].items():assert sha(ROOT/name)==digest,name
    manifest=dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),baseline=before['head'],head=before['head'],branch=before['branch'],
        before_state_sha256=sha(FIX/'before-state.json'),git_index_sha256=sha(index),git_index_unchanged=True,
        source_files=[entry(p) for p in sorted(all_sources) if (ROOT/p).is_file()],
        build_files=[entry(p.relative_to(ROOT).as_posix()) for p in sorted((ROOT/'frontend/dist').rglob('*')) if p.is_file()],
        changes=[entry(p)|dict(new=p in untracked) for p in sources+documents],fix_sources=[entry(p) for p in fix_sources],fix_documents=[entry(p) for p in fix_documents],
        patches={name:sha(OUT/name) for name in outputs},temp_complete_diff=diff_file,
        preserved_prior_evidence=before['protected_files'],excluded_existing_untracked=baseline['exclusions'],
        first_review='需修改',issue='R31-01',issue_status='open，开发修复待原评审复验',independent_issue_closure=False,human_acceptance=None,
        format='完整源码含新增全文；fix-only相对修前工作区；文本LF/指纹原字节；无Git暂存/ZIP或旧交付复制')
    (OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    evidence=[entry(p.relative_to(ROOT).as_posix()) for p in sorted(FIX.rglob('*')) if p.is_file() and p!=OUT/'evidence-manifest.json']
    (OUT/'evidence-manifest.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps(dict(source_files=len(sources),fix_sources=len(fix_sources),fix_documents=len(fix_documents),complete_diff=diff_file,evidence_files=len(evidence)),ensure_ascii=False))


if __name__=='__main__':main()

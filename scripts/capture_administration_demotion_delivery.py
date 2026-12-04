"""3.2完整差异含新增源码全文，原字节SHA-256及基线/索引保护；不暂存、不生成ZIP。"""
from datetime import datetime,timezone,timedelta
import difflib,hashlib,json,re,sqlite3,subprocess,sys,tempfile
from pathlib import Path
from verify_runtime import ROOT

BASELINE='323820e704002d5b372215d0295cd0c61606a21c'
EVIDENCE=ROOT/'evidence/acceptance/3.2'
OUTPUT=EVIDENCE/'delivery'


def git(*args):return subprocess.check_output(['git','-c','core.quotepath=false',*args],cwd=ROOT,stderr=subprocess.PIPE)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def text(raw):return raw.decode('utf-8').replace('\r\n','\n').replace('\r','\n')


def main():
    sys.stdout.reconfigure(encoding='utf-8');initial=json.loads((EVIDENCE/'before-state.json').read_text(encoding='utf-8'))
    assert git('rev-parse','HEAD').decode().strip()==BASELINE and git('branch','--show-current').decode().strip()==initial['branch']
    index=Path(git('rev-parse','--git-path','index').decode().strip());index=index if index.is_absolute() else ROOT/index
    assert sha(index)==initial['index_sha256'] and not git('diff','--cached','--name-only').strip()
    for name,digest in (initial['protected_files']|initial['existing_untracked_sha256']).items():assert sha(ROOT/name)==digest,name
    approval=json.loads((EVIDENCE/'spec-approval.json').read_text(encoding='utf-8'))
    frozen=re.search(r'<frozen-after-approval[\s\S]*?</frozen-after-approval>',(ROOT/approval['spec']).read_text(encoding='utf-8')).group()
    assert hashlib.sha256(frozen.encode()).hexdigest()==approval['frozen_block_sha256']
    tracked=set(text(git('diff','--name-only',BASELINE)).splitlines());untracked=set(text(git('ls-files','--others','--exclude-standard')).splitlines())
    changed=tracked|untracked
    sources=sorted(p for p in changed if p.startswith(('backend/','frontend/','scripts/')))
    documents=sorted(p for p in changed if p in ['README.md','decision-log.md','evidence/sprints/sprint-2/progress.md'] or p.startswith('_bmad-output/implementation-artifacts/'))
    def patch(paths):
        result=[]
        for name in paths:
            old=text(git('show',BASELINE+':'+name)) if name in tracked else ''
            current=text((ROOT/name).read_bytes()) if (ROOT/name).exists() else ''
            result.append('diff --git a/'+name+' b/'+name+'\n')
            result.extend(difflib.unified_diff(old.splitlines(keepends=True),current.splitlines(keepends=True),fromfile='a/'+name if name in tracked else '/dev/null',tofile='b/'+name,n=3))
        return ''.join(result)
    OUTPUT.mkdir(parents=True,exist_ok=True)
    source_patch,document_patch=patch(sources),patch(documents)
    (OUTPUT/'source.patch').write_text(source_patch,encoding='utf-8',newline='\n');(OUTPUT/'documents.patch').write_text(document_patch,encoding='utf-8',newline='\n')
    with tempfile.NamedTemporaryFile(prefix='story-3-2-complete-',suffix='.patch',delete=False) as stream:stream.write((source_patch+document_patch).encode());diff_file=stream.name
    def entry(name):
        p=ROOT/name;return dict(path=name,size=p.stat().st_size,sha256=sha(p))
    all_sources=set(text(git('ls-files','-co','--exclude-standard','--','backend','frontend','scripts','pyproject.toml','uv.lock','.python-version','.gitattributes')).splitlines())
    manifest=dict(baseline=BASELINE,head=BASELINE,branch=initial['branch'],observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
        git_index_sha256=sha(index),git_index_unchanged=True,protected_files=initial['protected_files'],excluded_existing_untracked=initial['exclusions'],
        source_files=[entry(p) for p in sorted(all_sources) if (ROOT/p).is_file()],
        build_files=[entry(p.relative_to(ROOT).as_posix()) for p in sorted((ROOT/'frontend/dist').rglob('*')) if p.is_file()],
        changes=[entry(p)|dict(new=p in untracked) for p in sources+documents],
        patches={name:sha(OUTPUT/name) for name in ['source.patch','documents.patch']},temp_complete_diff=diff_file,
        patch_format='完整源码差异含全部新增源码全文；文本LF，SHA-256按原字节；不暂存/ZIP/复制旧证据',
        python=sys.version,sqlite=sqlite3.sqlite_version,independent_review=None,human_acceptance=None)
    (OUTPUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (OUTPUT/'status.txt').write_bytes(git('status','--short','--branch','--untracked-files=normal'))
    entries=[entry(p.relative_to(ROOT).as_posix()) for p in sorted(EVIDENCE.rglob('*')) if p.is_file() and p!=OUTPUT/'evidence-manifest.json']
    (OUTPUT/'evidence-manifest.json').write_text(json.dumps(entries,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(baseline=BASELINE,changed_sources=len(sources),new_sources=sum(p in untracked for p in sources),source_lines=len(source_patch.splitlines()),complete_diff=diff_file,evidence_files=len(entries)),ensure_ascii=False))


if __name__=='__main__':main()

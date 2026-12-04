"""2.8真实基线完整差异/新增全文/原字节指纹，不暂存、不复制旧证据或递归封存。"""
from datetime import datetime, timezone, timedelta
import difflib
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import tempfile
from verify_runtime import ROOT

BASELINE='f0019481dfc9ce5ebce3a5e920138982357058c4'
EVIDENCE=ROOT/'evidence/acceptance/2.8'
OUTPUT=EVIDENCE/'delivery'


def git(*args):
    return subprocess.check_output(['git','-c','core.quotepath=false',*args],cwd=ROOT,stderr=subprocess.PIPE)


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def text(raw):return raw.decode('utf-8').replace('\r\n','\n').replace('\r','\n')


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    initial=json.loads((EVIDENCE/'baseline.json').read_text(encoding='utf-8'))
    assert git('rev-parse','HEAD').decode().strip()==BASELINE
    assert git('branch','--show-current').decode().strip()==initial['branch']
    index=Path(git('rev-parse','--git-path','index').decode().strip())
    if not index.is_absolute():index=ROOT/index
    assert sha(index)==initial['git_index_sha256'] and not git('diff','--cached','--name-only').strip()
    for name,value in initial['protected_files'].items():assert sha(ROOT/name)==value,name
    approval=json.loads((EVIDENCE/'spec-approval.json').read_text(encoding='utf-8'))
    frozen=re.search(r'<frozen-after-approval[\s\S]*?</frozen-after-approval>',(ROOT/approval['spec']).read_text(encoding='utf-8')).group()
    assert hashlib.sha256(frozen.encode()).hexdigest()==approval['frozen_block_sha256']
    tracked=set(text(git('diff','--name-only',BASELINE)).splitlines())
    untracked=set(text(git('ls-files','--others','--exclude-standard')).splitlines())
    changed=tracked|untracked
    sources=sorted(p for p in changed if p.startswith(('backend/','frontend/','scripts/')))
    documents=sorted(p for p in changed if p in ['README.md','decision-log.md','evidence/sprints/sprint-2/progress.md'] or p.startswith('_bmad-output/implementation-artifacts/'))
    def patch(paths):
        parts=[]
        for name in paths:
            old=text(git('show',BASELINE+':'+name)) if name in tracked else ''
            current=text((ROOT/name).read_bytes()) if (ROOT/name).exists() else ''
            parts.append('diff --git a/'+name+' b/'+name+'\n')
            parts.extend(difflib.unified_diff(old.splitlines(keepends=True),current.splitlines(keepends=True),
                fromfile='a/'+name if name in tracked else '/dev/null',tofile='b/'+name,n=3))
        return ''.join(parts)
    OUTPUT.mkdir(parents=True,exist_ok=True)
    source_patch=patch(sources);document_patch=patch(documents)
    (OUTPUT/'source.patch').write_text(source_patch,encoding='utf-8',newline='\n')
    (OUTPUT/'documents.patch').write_text(document_patch,encoding='utf-8',newline='\n')
    with tempfile.NamedTemporaryFile(prefix='story-2-8-complete-',suffix='.patch',delete=False) as stream:
        stream.write((source_patch+document_patch).encode());diff_file=stream.name
    def entry(name):
        p=ROOT/name
        return dict(path=name,size=p.stat().st_size,sha256=sha(p))
    all_sources=set(text(git('ls-files','-co','--exclude-standard','--','backend','frontend','scripts','pyproject.toml','uv.lock','.python-version','.gitattributes')).splitlines())
    manifest=dict(baseline=BASELINE,head=BASELINE,branch=initial['branch'],observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
        git_index_sha256=sha(index),git_index_unchanged=True,protected_files=initial['protected_files'],excluded_existing_untracked=initial['exclusions'],
        source_files=[entry(p) for p in sorted(all_sources) if (ROOT/p).is_file()],
        build_files=[entry(p.relative_to(ROOT).as_posix()) for p in sorted((ROOT/'frontend/dist').rglob('*')) if p.is_file()],
        changes=[entry(p)|dict(new=p in untracked) for p in sources+documents],
        patches={name:sha(OUTPUT/name) for name in ['source.patch','documents.patch']},temp_complete_diff=diff_file,
        patch_format='完整源码差异含全部新增源码全文；文本统一LF，SHA-256按磁盘原字节；无Git暂存/ZIP/旧证据复制',
        python=sys.version,sqlite=sqlite3.sqlite_version,independent_review=None,human_acceptance=None)
    (OUTPUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (OUTPUT/'status.txt').write_bytes(git('status','--short','--branch','--untracked-files=normal'))
    entries=[entry(p.relative_to(ROOT).as_posix()) for p in sorted(EVIDENCE.rglob('*')) if p.is_file() and p!=OUTPUT/'evidence-manifest.json']
    (OUTPUT/'evidence-manifest.json').write_text(json.dumps(entries,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(baseline=BASELINE,changed_sources=len(sources),new_sources=sum(p in untracked for p in sources),source_lines=len(source_patch.splitlines()),complete_diff=diff_file,evidence_files=len(entries)),ensure_ascii=False))


if __name__=='__main__':main()

"""R26-01：完整故事差异和相对首交付的修复增量，保留原封存/评审不覆盖。"""
from datetime import datetime,timezone,timedelta
import difflib
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from verify_runtime import ROOT

BASELINE='4770e726599a96be39b43f61b5913d10b08fc8db'
REPAIR=ROOT/'evidence/acceptance/2.6/repair-01'
OUTPUT=REPAIR/'delivery'


def git(*args):return subprocess.check_output(['git','-c','core.quotepath=false',*args],cwd=ROOT,stderr=subprocess.PIPE)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def normalize(value):return value.decode('utf-8').replace('\r\n','\n').replace('\r','\n')


def reconstruct(section,old):
    # 仅内存应用原补丁，不操作Git索引或检出/替换文件。
    lines=section.splitlines(keepends=True);original=old.splitlines(keepends=True);result=[];cursor=0;i=3
    while i<len(lines):
        match=re.match(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@',lines[i]);assert match,lines[i]
        start=int(match[1]);count=int(match[2]) if match[2] is not None else 1;offset=start-1 if count else start
        result+=original[cursor:offset];cursor=offset;i+=1
        while i<len(lines) and not lines[i].startswith('@@ '):
            line=lines[i];i+=1
            if line.startswith(' '):assert original[cursor]==line[1:];result.append(original[cursor]);cursor+=1
            elif line.startswith('-'):assert original[cursor]==line[1:];cursor+=1
            elif line.startswith('+'):result.append(line[1:])
            else:raise AssertionError(line)
    result+=original[cursor:];return ''.join(result)


def main():
    sys.stdout.reconfigure(encoding='utf-8');preflight=json.loads((REPAIR/'preflight.json').read_text(encoding='utf-8'))
    assert git('rev-parse','HEAD').decode().strip()==BASELINE
    assert git('branch','--show-current').decode().strip()==preflight['branch']
    index=Path(git('rev-parse','--git-path','index').decode().strip())
    if not index.is_absolute():index=ROOT/index
    assert sha(index)==preflight['index_sha256'] and not git('diff','--cached','--name-only').strip()
    for name,value in preflight['protected'].items():assert sha(ROOT/name)==value,name
    for name,value in preflight['original_evidence'].items():assert sha(ROOT/name)==value,name
    approval=json.loads((ROOT/'evidence/acceptance/2.6/spec-approval.json').read_text(encoding='utf-8'))
    frozen=re.search(r'<frozen-after-approval[\s\S]*?</frozen-after-approval>',(ROOT/approval['spec']).read_text(encoding='utf-8')).group()
    assert hashlib.sha256(frozen.encode()).hexdigest()==approval['frozen_block_sha256']
    original_manifest=json.loads((ROOT/'evidence/acceptance/2.6/delivery/manifest.json').read_text(encoding='utf-8'))
    old_new={r['path']:r['new'] for r in original_manifest['changes']}
    first={}
    for filename in ['source.patch','documents.patch']:
        text=(ROOT/'evidence/acceptance/2.6/delivery'/filename).read_text(encoding='utf-8')
        for section in re.split(r'(?m)^diff --git ',text)[1:]:
            name=section.splitlines()[0].split(' b/',1)[1]
            old='' if old_new[name] else normalize(git('show',BASELINE+':'+name))
            first[name]=reconstruct(section,old)
    tracked=set(git('diff','--name-only',BASELINE).decode('utf-8').splitlines());untracked=set(git('ls-files','--others','--exclude-standard').decode('utf-8').splitlines())
    changed=tracked|untracked
    sources=sorted(p for p in changed if p.startswith(('backend/','frontend/','scripts/')))
    documents=sorted(p for p in changed if p in ['README.md','decision-log.md','evidence/sprints/sprint-2/progress.md'] or p.startswith('_bmad-output/implementation-artifacts/'))
    original_paths={r['path'] for r in preflight['original_source_files']}|set(first)
    increments=[]
    def old_text(name,increment):
        if increment:
            if name in first:return first[name]
            snapshot=Path(preflight['before_snapshot'])/name
            if snapshot.exists():return snapshot.read_text(encoding='utf-8')
            if name not in original_paths:return ''
        return normalize(git('show',BASELINE+':'+name)) if name in tracked else ''
    def patch(paths,increment=False):
        result=[]
        for name in paths:
            old=old_text(name,increment);current=(ROOT/name).read_text(encoding='utf-8')
            if old==current:continue
            if increment:increments.append(name)
            result.append('diff --git a/'+name+' b/'+name+'\n')
            result.extend(difflib.unified_diff(old.splitlines(keepends=True),current.splitlines(keepends=True),fromfile='a/'+name if old else '/dev/null',tofile='b/'+name,n=3))
        return ''.join(result)
    OUTPUT.mkdir(parents=True,exist_ok=True)
    for name,paths,increment in [('source.patch',sources,False),('source-increment.patch',sources,True),('documents.patch',documents,False),('documents-increment.patch',documents,True)]:
        text=patch(paths,increment);(OUTPUT/name).write_text(text,encoding='utf-8',newline='\n')
        for section in re.split(r'(?m)^diff --git ',text)[1:]:
            file=section.splitlines()[0].split(' b/',1)[1]
            assert reconstruct(section,old_text(file,increment))==(ROOT/file).read_text(encoding='utf-8'),file
    with tempfile.NamedTemporaryFile(prefix='story-2-6-repair-complete-',suffix='.patch',delete=False) as f:
        f.write((OUTPUT/'source.patch').read_bytes()+(OUTPUT/'documents.patch').read_bytes());complete=f.name
    with tempfile.NamedTemporaryFile(prefix='story-2-6-repair-increment-',suffix='.patch',delete=False) as f:
        f.write((OUTPUT/'source-increment.patch').read_bytes()+(OUTPUT/'documents-increment.patch').read_bytes());increment=f.name
    def entry(name):
        p=ROOT/name;return dict(path=name,size=p.stat().st_size,sha256=sha(p))
    all_sources=set(git('ls-files','-co','--exclude-standard','--','backend','frontend','scripts','pyproject.toml','uv.lock','.python-version','.gitattributes','config.example.toml','.env.example').decode('utf-8').splitlines())
    manifest=dict(baseline=BASELINE,head=BASELINE,branch=preflight['branch'],observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
        source_files=[entry(p) for p in sorted(all_sources) if (ROOT/p).is_file()],build_files=[entry(p.relative_to(ROOT).as_posix()) for p in sorted((ROOT/'frontend/dist').rglob('*')) if p.is_file()],
        changes=[entry(p)|dict(new=p in untracked) for p in sources+documents],repair_increment_paths=sorted(set(increments)),
        patches={p.name:sha(p) for p in OUTPUT.glob('*.patch')},temp_complete_diff=complete,temp_increment_diff=increment,
        git_index_unchanged=True,git_index_sha256=sha(index),protected_files_unchanged=True,original_evidence_and_round01_unchanged=True,
        patch_reconstruction_passed=True,patch_format='文本LF，原字节SHA-256独立核对；完整故事及相对首交付修复增量，所有新增全文；无索引/ZIP/历史树复制',
        R26_01='开发修复自检完成，待原评审独立复验，不自行关闭',O26_01='open/root-cause-unknown',human_acceptance=None)
    (OUTPUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (OUTPUT/'status.txt').write_bytes(git('status','--short','--branch'))
    evidence=[entry(p.relative_to(ROOT).as_posix()) for p in sorted(REPAIR.rglob('*')) if p.is_file() and p!=OUTPUT/'evidence-manifest.json']
    (OUTPUT/'evidence-manifest.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(complete_diff=complete,increment_diff=increment,source_lines=len((OUTPUT/'source.patch').read_text(encoding='utf-8').splitlines()),increment_source_lines=len((OUTPUT/'source-increment.patch').read_text(encoding='utf-8').splitlines()),increment_paths=sorted(set(increments)),reconstruction_passed=True),ensure_ascii=False))


if __name__=='__main__':main()

"""1.5精简交付：完整源码差异含新文件、文件清单和SHA-256；不操作Git索引。"""

import argparse
from datetime import datetime, timezone
import difflib
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]
BASELINE='1b308e229b64fdb455021b406a01905947ecf6f4'
GENERATED=['source.patch','files.txt','manifest.json']


def git(*args):
    return subprocess.check_output(['git','-c','core.quotePath=false',*args],cwd=ROOT,stderr=subprocess.PIPE)


def paths(raw): return [p.decode('utf-8') for p in raw.split(b'\0') if p]
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def capture(destination):
    if destination.exists(): raise RuntimeError('新轮必须使用新输出目录。')
    if git('rev-parse','HEAD').decode().strip()!=BASELINE: raise RuntimeError('当前HEAD与故事基线不符。')
    if git('diff','--cached','--name-only').strip(): raise RuntimeError('存在暂存内容；本工具不修改索引。')
    tracked=set(paths(git('diff','--name-only','-z',BASELINE)))
    untracked=set(paths(git('ls-files','--others','--exclude-standard','-z')))
    prefix=destination.relative_to(ROOT).as_posix()+'/'
    changed=sorted(p for p in tracked|untracked if not p.startswith(prefix))
    for p in changed:
        if p in {'AGENTS.md','_bmad-output/project-context.md','uv.lock','frontend/package-lock.json','.gitattributes'} or p.startswith('backend/migrations/'):
            raise RuntimeError('保护文件意外修改：'+p)
        if p.startswith('evidence/') and p not in {'evidence/metrics.csv','evidence/issues.csv','evidence/work-sessions.csv','evidence/worklog.csv'} and not p.startswith(('evidence/acceptance/1.5/','evidence/reviews/1.5/')):
            raise RuntimeError('旧故事证据意外修改：'+p)
    entries=[dict(path=p,bytes=(ROOT/p).stat().st_size,sha256=digest(ROOT/p),git_state='modified' if p in tracked else 'untracked-new') for p in changed]
    source_paths=[p for p in changed if p.startswith(('backend/','frontend/','scripts/')) or Path(p).suffix in {'.py','.mjs','.js','.vue'}]
    existing=[p for p in source_paths if p in tracked]
    patch=git('diff','--no-ext-diff','--no-color','--unified=3',BASELINE,'--',*existing) if existing else b''
    for p in source_paths:
        if p in untracked:
            lines=(ROOT/p).read_text(encoding='utf-8').splitlines(keepends=True)
            patch+=('diff --git a/'+p+' b/'+p+'\nnew file mode 100644\n'+''.join(difflib.unified_diff([],lines,fromfile='/dev/null',tofile='b/'+p))).encode('utf-8')
    destination.mkdir(parents=True)
    (destination/'source.patch').write_bytes(patch)
    # 仅在临时目录重放，不对本仓库暂存/checkout/commit。
    with TemporaryDirectory(prefix='lookup15-patch-') as temporary:
        temp=Path(temporary)
        for p in existing:
            target=temp/p; target.parent.mkdir(parents=True,exist_ok=True); target.write_bytes(git('show',BASELINE+':'+p))
        subprocess.run(['git','apply','--whitespace=error',str(destination/'source.patch')],cwd=temp,check=True,capture_output=True)
        for p in source_paths:
            assert (temp/p).read_bytes().replace(b'\r\n',b'\n') == (ROOT/p).read_bytes().replace(b'\r\n',b'\n'),p
    all_paths=sorted(changed+[prefix+p for p in GENERATED])
    (destination/'files.txt').write_text('\n'.join(all_paths)+'\n',encoding='utf-8')
    manifest=dict(recorded_at=datetime.now(timezone.utc).isoformat(),baseline_commit=BASELINE,head=BASELINE,branch=git('branch','--show-current').decode().strip(),
                  code_state='未提交工作区，含未跟踪新增；未暂存/提交/推送',files=entries,source_paths=source_paths,source_patch_replayed=True,
                  derived=[dict(path=prefix+p,bytes=(destination/p).stat().st_size,sha256=digest(destination/p)) for p in GENERATED if p!='manifest.json'],
                  self_hash_exclusion=prefix+'manifest.json',input_bytes=sum(e['bytes'] for e in entries),archives_created=0,
                  exclusions=['.analysis生成库/口令/浏览器配置/临时helper','个人instance及凭据','依赖/构建/缓存','旧故事递归复制'])
    (destination/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    git('diff','--check')
    print(json.dumps(dict(files=len(all_paths),source_files=len(source_paths),source_patch_bytes=len(patch),input_bytes=manifest['input_bytes'],archives_created=0,source_patch_replayed=True),ensure_ascii=False))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--output',default='evidence/reviews/1.5/delivery-01')
    destination=Path(parser.parse_args().output).resolve()
    if not destination.is_relative_to(ROOT/'evidence/reviews/1.5'): raise RuntimeError('只允许本故事评审目录。')
    capture(destination)

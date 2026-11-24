"""1.6送审指纹及完整含新增源码差异；只读Git，不操作索引，不复制旧故事。"""

import argparse
from datetime import datetime, timezone
import difflib
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]
BASELINE='76cf4af5427a282fb740bb420bf9099ba765e293'


def git(*args):
    return subprocess.check_output(['git','-c','core.quotePath=false',*args],cwd=ROOT,stderr=subprocess.PIPE)


def paths(raw): return [p.decode('utf-8') for p in raw.split(b'\0') if p]
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def capture(output):
    if output.exists() or not output.is_relative_to(ROOT/'evidence/reviews/1.6'):
        raise RuntimeError('只允许本故事新评审目录，不覆盖历史轮次。')
    assert git('rev-parse','HEAD').decode().strip()==BASELINE
    assert not git('diff','--cached','--name-only').strip()
    tracked=set(paths(git('diff','--name-only','-z',BASELINE)))
    new=set(paths(git('ls-files','--others','--exclude-standard','-z')))
    prefix=output.relative_to(ROOT).as_posix()+'/'
    changed=sorted(p for p in tracked|new if not p.startswith(prefix))
    protected=json.loads((ROOT/'evidence/acceptance/1.6/preflight.json').read_text(encoding='utf-8'))['protected_files']
    assert all(digest(ROOT/e['path'])==e['sha256'] for e in protected)
    for p in changed:
        if p.startswith('evidence/'):
            assert p.startswith(('evidence/acceptance/1.6/','evidence/reviews/1.6/')) or p in {
                'evidence/metrics.csv','evidence/work-sessions.csv','evidence/worklog.csv','evidence/issues.csv'},p
        assert not p.startswith(('instance/','.analysis/')),p
    source=[p for p in changed if p.startswith(('backend/','frontend/','scripts/'))]
    existing=[p for p in source if p in tracked]
    patch=git('diff','--no-ext-diff','--no-color','--unified=3',BASELINE,'--',*existing) if existing else b''
    for p in source:
        if p in new:
            current=(ROOT/p).read_text(encoding='utf-8').splitlines(keepends=True)
            patch+=('diff --git a/'+p+' b/'+p+'\nnew file mode 100644\n'+''.join(difflib.unified_diff([],current,fromfile='/dev/null',tofile='b/'+p))).encode('utf-8')
    output.mkdir(parents=True)
    (output/'source.patch').write_bytes(patch)
    with TemporaryDirectory(prefix='revocation16-replay-') as directory:
        temporary=Path(directory).resolve()
        for p in existing:
            destination=temporary/p;assert destination.resolve().is_relative_to(temporary)
            destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(git('show',BASELINE+':'+p))
        subprocess.run(['git','apply','--whitespace=error',str(output/'source.patch')],cwd=temporary,check=True,capture_output=True)
        assert all((temporary/p).read_bytes().replace(b'\r\n',b'\n')==(ROOT/p).read_bytes().replace(b'\r\n',b'\n') for p in source)
    derived=['files.txt','source.patch','manifest.json']
    (output/'files.txt').write_text('\n'.join(changed+[prefix+p for p in derived])+'\n',encoding='utf-8')
    entries=[dict(path=p,bytes=(ROOT/p).stat().st_size,sha256=digest(ROOT/p),git_state='modified' if p in tracked else 'untracked-new') for p in changed]
    manifest=dict(recorded_at=datetime.now(timezone.utc).isoformat(),baseline_commit=BASELINE,head=BASELINE,
        branch=git('branch','--show-current').decode().strip(),code_state='未提交工作区；含全部新增源码；索引未改，未提交/推送',
        files=entries,source_paths=source,source_patch_replayed=True,replay_comparison='Git规范化LF内容；逐文件SHA-256记录当前原始字节',
        protected_files_unchanged=True,derived=[dict(path=prefix+p,bytes=(output/p).stat().st_size,sha256=digest(output/p)) for p in derived if p!='manifest.json'],
        self_hash_exclusion=prefix+'manifest.json',archives_created=0,input_bytes=sum(e['bytes'] for e in entries),
        exclusions=['个人配置/库/既有凭据','隔离库及随机工具口令/Edge配置','依赖/构建/缓存','旧故事材料复制/递归ZIP'])
    (output/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    git('diff','--check')
    print(json.dumps(dict(baseline_commit=BASELINE,source_files=len(source),files=len(entries),source_patch_bytes=len(patch),source_patch_replayed=True,archives_created=0)))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',default='evidence/reviews/1.6/delivery-01')
    capture(Path(p.parse_args().output).resolve())

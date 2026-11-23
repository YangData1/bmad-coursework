"""故事1.4精简交付：当前源码差异、全部文件及原字节指纹，不打包历史证据。"""

import argparse
from datetime import datetime, timezone, timedelta
import difflib
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]
BASELINE='289a9a443a31e95a308a2eacaad70b3f2e02b939'
GENERATED=['source.patch','documents.patch','process.patch','files.txt','evidence-index.md','manifest.json']


def git(*args):
    return subprocess.check_output(['git','-c','core.quotePath=false',*args],cwd=ROOT,stderr=subprocess.PIPE)


def paths(raw): return [p.decode('utf-8') for p in raw.split(b'\0') if p]
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def category(path):
    if path.startswith(('backend/','frontend/','scripts/')): return 'source'
    if path in {'evidence/metrics.csv','evidence/issues.csv','evidence/work-sessions.csv','evidence/worklog.csv'}: return 'process'
    if path.startswith('evidence/'): return 'evidence'
    return 'documents'


def capture(destination):
    if destination.exists(): raise RuntimeError('输出已存在，必须另存新轮。')
    if git('rev-parse','HEAD').decode().strip()!=BASELINE: raise RuntimeError('真实HEAD与故事基线不符。')
    if git('diff','--cached','--name-only').strip(): raise RuntimeError('存在暂存内容；本工具不修改索引。')
    tracked=set(paths(git('diff','--name-only','-z',BASELINE)))
    untracked=set(paths(git('ls-files','--others','--exclude-standard','-z')))
    prefix=destination.relative_to(ROOT).as_posix()+'/'
    changed=sorted(p for p in tracked|untracked if not p.startswith(prefix))
    for p in changed:
        if p in {'AGENTS.md','_bmad-output/project-context.md','uv.lock','frontend/package-lock.json','.gitattributes'} or p.startswith('backend/migrations/'):
            raise RuntimeError('本故事保护项意外变化：'+p)
        if p.startswith('evidence/') and category(p)!='process' and not p.startswith(('evidence/acceptance/1.4/','evidence/reviews/1.4/')):
            raise RuntimeError('历史证据意外变化：'+p)
        if not (ROOT/p).is_file(): raise RuntimeError('文件缺失：'+p)
    entries=[dict(path=p,kind=category(p),git_state='tracked-modified' if p in tracked else 'untracked-new',bytes=(ROOT/p).stat().st_size,sha256=digest(ROOT/p)) for p in changed]
    if sum(e['bytes'] for e in entries)>25*1024*1024: raise RuntimeError('当期输入超过25MiB检查阈值，先核对范围。')
    destination.mkdir(parents=True)
    for kind in ['source','documents','process']:
        existing=[e['path'] for e in entries if e['kind']==kind and e['path'] in tracked]
        output=git('diff','--no-ext-diff','--no-color','--unified=3',BASELINE,'--',*existing) if existing else b''
        for e in entries:
            p=e['path']
            if e['kind']!=kind or p not in untracked: continue
            body=(ROOT/p).read_text(encoding='utf-8').splitlines(keepends=True)
            output+=('diff --git a/'+p+' b/'+p+'\nnew file mode 100644\n'+''.join(difflib.unified_diff([],body,fromfile='/dev/null',tofile='b/'+p))).encode('utf-8')
        (destination/(kind+'.patch')).write_bytes(output)
    evidence=[e for e in entries if e['kind']=='evidence']
    total=sum(e['bytes'] for e in evidence)
    index=['# 故事1.4当期证据清单','',f'真实基线：`{BASELINE}`。全部为当前未提交工作区，含未跟踪新增文件。',
        '','历史只按原路径和该提交引用；无新ZIP、源码快照或分片。源码/文档/CSV分别生成差异，证据正文按下表列出，不递归嵌入旧补丁。',
        '','| 文件 | 字节 | SHA-256 |','| --- | ---: | --- |']
    index += [f"| `{e['path']}` | {e['bytes']} | `{e['sha256']}` |" for e in evidence]
    index += ['',f'当期证据载荷：{total:,}字节（{total/1024/1024:.3f}MiB），不含本目录派生输出。',
        '','manifest不散列自身；files.txt包含本目录全部六份输出。其余输入和派生文件均列大小/摘要。重捕获另存新轮，原轮不覆盖。']
    (destination/'evidence-index.md').write_text('\n'.join(index)+'\n',encoding='utf-8')
    all_paths=sorted(changed+[prefix+p for p in GENERATED])
    (destination/'files.txt').write_text('\n'.join(all_paths)+'\n',encoding='utf-8')
    # 在临时目录从真实Git基线重建源码，再实际应用差异；不对主工作区暂存或修改。
    with TemporaryDirectory(prefix='review14-patch-') as temp:
        temp=Path(temp)
        sources=[e['path'] for e in entries if e['kind']=='source']
        for p in sources:
            if p not in tracked: continue
            target=temp/p;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(git('show',BASELINE+':'+p))
        subprocess.run(['git','apply','--whitespace=error',str(destination/'source.patch')],cwd=temp,check=True,capture_output=True)
        for p in sources:
            if (temp/p).read_bytes().replace(b'\r\n',b'\n')!=(ROOT/p).read_bytes().replace(b'\r\n',b'\n'):
                raise RuntimeError('源码差异重放不一致：'+p)
    derived=[dict(path=prefix+p,bytes=(destination/p).stat().st_size,sha256=digest(destination/p)) for p in GENERATED if p!='manifest.json']
    manifest=dict(recorded_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),baseline_commit=BASELINE,head=BASELINE,
        code_state='main未提交工作区；无暂存/提交/推送',files=entries,derived=derived,source_paths=sources,
        self_hash_exclusion=prefix+'manifest.json',source_patch_replayed=True,source_patch_bytes=(destination/'source.patch').stat().st_size,
        evidence_payload_bytes=total,input_bytes=sum(e['bytes'] for e in entries),archives_created=0,
        changed_file_count=len(all_paths),source_file_count=len(sources),total_changed_bytes=0,delivery_directory_bytes=0,
        excluded=['.analysis临时库/浏览器配置/随机口令/派生helper','个人instance配置/数据库/备份','.venv/node_modules/dist/缓存','历史归档递归复制'])
    # 记录实际总字节（含manifest本身），无自身摘要；数字长度稳定后保存。
    derived_bytes=sum(e['bytes'] for e in derived)
    for _ in range(10):
        rendered=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
        delivery_bytes=derived_bytes+len(rendered)
        total_bytes=manifest['input_bytes']+delivery_bytes
        if manifest['total_changed_bytes']==total_bytes and manifest['delivery_directory_bytes']==delivery_bytes: break
        manifest.update(total_changed_bytes=total_bytes,delivery_directory_bytes=delivery_bytes)
    else: raise RuntimeError('总大小未稳定。')
    (destination/'manifest.json').write_bytes(rendered)
    git('diff','--check')
    result=dict(changed_files=len(all_paths),source_files=len(sources),source_patch_bytes=manifest['source_patch_bytes'],
        evidence_payload_bytes=total,delivery_directory_bytes=sum(p.stat().st_size for p in destination.iterdir()),
        total_changed_bytes=sum((ROOT/p).stat().st_size for p in all_paths),source_patch_replayed=True,archives_created=0)
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',default='evidence/reviews/1.4/delivery-01')
    destination=Path(parser.parse_args().output).resolve()
    if not destination.is_relative_to(ROOT/'evidence/reviews/1.4'): raise RuntimeError('输出只允许本故事评审目录。')
    capture(destination)

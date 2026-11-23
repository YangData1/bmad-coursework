"""准备任务T-02精简评审输入：完整源码差异/新文件/证据指纹，不递归复制历史证据。"""
import argparse
from datetime import datetime, timezone, timedelta
import difflib
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
BASELINE='c448a20bbc70f538f0e40d687d1456eaa6aa5fde'
DESTINATION=ROOT/'evidence/reviews/T-02/delivery-01'
GENERATED=['source.patch','documents.patch','evidence-index.md','files.txt','manifest.json']


def git(*args):
    return subprocess.check_output(['git','-c','core.quotePath=false',*args],cwd=ROOT,stderr=subprocess.PIPE)


def paths(raw):
    return [p.decode('utf-8') for p in raw.split(b'\0') if p]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def category(path):
    if path.startswith(('backend/','frontend/','scripts/')) or path in {'pyproject.toml','uv.lock','.python-version','.gitattributes','frontend/package-lock.json'}:
        return 'source'
    if path.startswith('evidence/'): return 'evidence'
    return 'documents'


def capture():
    if DESTINATION.exists(): raise RuntimeError('输出目录已存在；请使用--output指定新轮次，保留原捕获。')
    if git('rev-parse','HEAD').decode().strip()!=BASELINE: raise RuntimeError('HEAD与故事真实基线不一致。')
    if git('diff','--cached','--name-only').strip(): raise RuntimeError('存在已暂存内容；不修改索引，请先核对。')
    tracked=set(paths(git('diff','--name-only','-z',BASELINE)))
    untracked=set(paths(git('ls-files','--others','--exclude-standard','-z')))
    prefix=DESTINATION.relative_to(ROOT).as_posix()+'/'
    changed=sorted(p for p in tracked|untracked if not p.startswith(prefix))
    allowed_csv={'evidence/metrics.csv','evidence/issues.csv','evidence/work-sessions.csv','evidence/worklog.csv'}
    for p in changed:
        if p.startswith('evidence/') and not p.startswith(('evidence/acceptance/T-02/','evidence/reviews/T-02/')) and p not in allowed_csv:
            raise RuntimeError('检测到历史证据变化，停止捕获：'+p)
        if not (ROOT/p).resolve().is_relative_to(ROOT) or not (ROOT/p).is_file():
            raise RuntimeError('输入不是当前工作区文件：'+p)
    entries=[dict(path=p,kind=category(p),git_state='tracked-modified' if p in tracked else 'untracked-new',bytes=(ROOT/p).stat().st_size,sha256=digest(ROOT/p)) for p in changed]
    if sum(e['bytes'] for e in entries)>25*1024*1024:
        raise RuntimeError('当期输入超过工具25MiB检查阈值；先检查范围，不能递归打包或分片掩盖。')
    DESTINATION.mkdir(parents=True,exist_ok=True)
    for kind,name in [('source','source.patch'),('documents','documents.patch')]:
        selected=[e['path'] for e in entries if e['kind']==kind]
        existing=[p for p in selected if p in tracked]
        output=git('diff','--no-ext-diff','--no-color','--unified='+('3' if kind=='source' else '0'),BASELINE,'--',*existing) if existing else b''
        for p in selected:
            if p not in untracked: continue
            body=(ROOT/p).read_text(encoding='utf-8').splitlines(keepends=True)
            patch='diff --git a/'+p+' b/'+p+'\nnew file mode 100644\n'+''.join(difflib.unified_diff([],body,fromfile='/dev/null',tofile='b/'+p))
            output+=patch.encode('utf-8')
        (DESTINATION/name).write_bytes(output)
    evidence=[e for e in entries if e['kind']=='evidence']
    index=['# 准备任务T-02证据文件清单及大小','',f'真实基线：`{BASELINE}`。代码尚未提交。','',
           '只列当期新增/修改证据；历史资料在该Git基线和原路径中保留。没有新建ZIP、源码快照包或分片。源码差异不包含历史证据正文。',
           '','| 文件 | 字节 | SHA-256 |','| --- | ---: | --- |']
    index += [f"| `{e['path']}` | {e['bytes']} | `{e['sha256']}` |" for e in evidence]
    total=sum(e['bytes'] for e in evidence)
    index += ['',f'当期证据载荷合计：{total:,}字节（{total/1024/1024:.3f}MiB），不含本delivery目录的派生索引/差异。',
              '','本目录的source.patch含全部新增和已跟踪源码；documents.patch为当期文档差异；CSV及证据变化按本表列大小/指纹，原文在真实路径，不嵌入历史报告、ZIP或完整补丁。',
              '','派生自哈希边界：manifest.json不散列自身；files.txt包含这五个输出的路径。源输入和其余派生文件均有原字节指纹，输出目录存在即拒绝；重新捕获须使用新目录，不改变任何原始报告。',
              '','历史引用：evidence/acceptance/T-01/closeout.md、evidence/acceptance/1.1/closeout.md、1.2/closeout.md、1.3/closeout.md及各自reviews均由上述基线提供。']
    (DESTINATION/'evidence-index.md').write_text('\n'.join(index)+'\n',encoding='utf-8')
    all_paths=sorted(changed+[prefix+p for p in GENERATED])
    (DESTINATION/'files.txt').write_text('\n'.join(all_paths)+'\n',encoding='utf-8')
    derived=[dict(path=prefix+p,bytes=(DESTINATION/p).stat().st_size,sha256=digest(DESTINATION/p)) for p in GENERATED if p!='manifest.json']
    manifest=dict(recorded_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),baseline_commit=BASELINE,
                  code_state='main未提交工作区；未暂存/提交/推送',files=entries,derived=derived,
                  source_paths=[e['path'] for e in entries if e['kind']=='source'],
                  self_hash_exclusion=prefix+'manifest.json',
                  archive='未创建ZIP/源码快照/分片；只生成完整源码差异、针对性文档差异和证据清单/指纹',
                  excluded=['.analysis临时数据库/浏览器配置/随机口令及派生helper','个人instance配置/数据库/备份','.venv/node_modules/dist/缓存','既有历史ZIP/补丁/证据目录递归复制'],
                  source_patch_bytes=(DESTINATION/'source.patch').stat().st_size,evidence_payload_bytes=total)
    (DESTINATION/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    # 覆盖核对使用Git候选集，不能漏掉未跟踪新增源码。
    source=(DESTINATION/'source.patch').read_text(encoding='utf-8')
    missing=[p for p in manifest['source_paths'] if ('diff --git a/'+p+' b/'+p) not in source]
    if missing: raise RuntimeError('源码差异遗漏：'+repr(missing))
    git('diff','--check')
    result=dict(changed_files=len(all_paths),source_files=len(manifest['source_paths']),source_patch_bytes=manifest['source_patch_bytes'],
                evidence_payload_bytes=total,delivery_bytes=sum(p.stat().st_size for p in DESTINATION.iterdir() if p.is_file()),archives_created=0,missing_sources=missing)
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',default=str(DESTINATION))
    args=parser.parse_args()
    DESTINATION=Path(args.output).resolve()
    if not DESTINATION.is_relative_to(ROOT/'evidence/reviews/T-02'):
        raise RuntimeError('捕获输出必须在本故事评审目录内。')
    try:capture()
    except Exception as error:
        print(str(error),file=sys.stderr);raise

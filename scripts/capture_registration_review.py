"""封存1.1完整未提交差异（含未跟踪输入），不暂存/提交；拒绝覆盖旧封存。"""

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

ROOT=Path(__file__).resolve().parents[1]
BASELINE='8c3177de7754025502783871d8eae2a6eae4944c'
EXACT={'README.md','decision-log.md','pyproject.toml','uv.lock','config.example.toml','.env.example'}
PREFIXES=('backend/','frontend/','scripts/','_bmad-output/implementation-artifacts/','evidence/acceptance/1.1/','evidence/reviews/1.1/','evidence/metrics.csv','evidence/issues.csv','evidence/work-sessions.csv','evidence/worklog.csv')
DERIVED={'complete.patch','manifest.json','files.txt','review-input.zip'}


def git(*args):
    return subprocess.check_output(['git','-c','core.quotepath=false',*args],cwd=ROOT,stderr=subprocess.PIPE)


def digest(raw): return hashlib.sha256(raw).hexdigest()


def capture(destination):
    destination.mkdir(parents=True,exist_ok=True)
    if any((destination/p).exists() for p in DERIVED):
        raise RuntimeError('此封存已存在；请用--output指定新目录，保留原输入。')
    untracked=set(git('ls-files','--others','--exclude-standard','-z').decode().split('\0'))-{''}
    changed=set(git('diff','--name-only','-z',BASELINE).decode().split('\0'))-{''}
    selected=[];excluded=[]
    for name in sorted(changed|untracked):
        # 新轮目录中的旧封存文件不嵌入新封存，避免循环；旧证据原样保留。
        if name.startswith('evidence/reviews/1.1/') and Path(name).name in DERIVED:
            continue
        (selected if name in EXACT or name.startswith(PREFIXES) else excluded).append(name)
    tracked=[p for p in selected if p not in untracked]
    patch=bytearray(git('diff','--binary',BASELINE,'--',*tracked))
    for name in selected:
        if name in untracked:
            result=subprocess.run(['git','diff','--no-index','--binary','--','/dev/null',name],cwd=ROOT,capture_output=True)
            if result.returncode not in (0,1): raise RuntimeError('新增文件差异生成失败')
            patch.extend(result.stdout)
    protected=['AGENTS.md','_bmad-output/project-context.md','.gitattributes','backend/migrations/0001_schema_metadata.sql','_bmad-output/planning-artifacts/epics.md','_bmad-output/implementation-artifacts/sprint-plan-v1-baseline.md']
    checks={}
    for name in protected:
        before=git('show',f'{BASELINE}:{name}')
        current=(ROOT/name).read_bytes()
        # 普通文本Git可能规范换行；SQL和属性必须原始字节一致。
        equal=(before==current) if name in {'.gitattributes','backend/migrations/0001_schema_metadata.sql'} else before.replace(b'\r\n',b'\n')==current.replace(b'\r\n',b'\n')
        if not equal: raise RuntimeError(f'受保护文件发生变化：{name}')
        checks[name]={'sha256':digest(current),'unchanged_from_baseline':True}
    assert git('diff','--cached','--name-only')==b'', '主索引有暂存变化，先核对而不是自动处理'
    manifest={'recorded_at':datetime.now(timezone(timedelta(hours=8))).isoformat(),'baseline_commit':BASELINE,'current_head':git('rev-parse','HEAD').decode().strip(),'code_state':'完整未提交工作区；没有暂存/提交/推送','thread_id':__import__('os').environ.get('CODEX_THREAD_ID'),'patch_sha256':digest(patch),'input_file_count':len(selected),'files':{name:digest((ROOT/name).read_bytes()) for name in selected},'protected':checks,'excluded_unrelated':{name:digest((ROOT/name).read_bytes()) for name in excluded},'derived_artifacts':'complete.patch、manifest.json、files.txt、review-input.zip为此次派生封存，不循环自包含/自哈希；全部源码和文档证据输入逐文件纳入。'}
    (destination/'complete.patch').write_bytes(patch)
    (destination/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    outputs=[str((destination/name).relative_to(ROOT)).replace('\\','/') for name in sorted(DERIVED)]
    (destination/'files.txt').write_text('\n'.join(selected+outputs)+'\n',encoding='utf-8')
    with zipfile.ZipFile(destination/'review-input.zip','w',zipfile.ZIP_DEFLATED) as archive:
        for name in selected: archive.write(ROOT/name,'current/'+name)
        for name in ('complete.patch','manifest.json','files.txt'): archive.write(destination/name,name)
    print(json.dumps({'input_files':len(selected),'patch_bytes':len(patch),'patch_sha256':digest(patch),'destination':str(destination),'excluded_unrelated_count':len(excluded)},ensure_ascii=False))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',default='evidence/reviews/1.1')
    capture(Path(parser.parse_args().output).resolve())

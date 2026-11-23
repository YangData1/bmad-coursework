"""1.2完整工作区封存：含未跟踪新文件，拒绝覆盖，无主仓库暂存/提交。"""

import argparse
from datetime import datetime, timezone, timedelta
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BASELINE = 'ff10927b0a1a5063864b91fe88a4106eacad82e3'
DERIVED = {'complete.patch', 'manifest.json', 'files.txt', 'review-input.zip'}
EXACT = {'README.md', 'decision-log.md', 'evidence/metrics.csv', 'evidence/work-sessions.csv', 'evidence/worklog.csv', 'evidence/issues.csv'}
PREFIXES = ('backend/', 'frontend/', 'scripts/', '_bmad-output/implementation-artifacts/', 'evidence/acceptance/1.2/', 'evidence/reviews/1.2/')


def git(*args):
    return subprocess.check_output(['git','-c','core.quotepath=false',*args], cwd=ROOT, stderr=subprocess.PIPE)


def sha(raw): return hashlib.sha256(raw).hexdigest()


def capture(destination):
    if destination.exists(): raise RuntimeError('封存目录已存在，请另用新轮次。')
    assert git('rev-parse','HEAD').decode().strip() == BASELINE
    assert not git('diff','--cached','--name-only'), '主索引不为空，先核对而非自动修改。'
    untracked = set(git('ls-files','--others','--exclude-standard','-z').decode().split('\0')) - {''}
    changed = set(git('diff','--name-only','-z',BASELINE).decode().split('\0')) - {''}
    selected, excluded = [], []
    for name in sorted(changed | untracked):
        (selected if name in EXACT or name.startswith(PREFIXES) else excluded).append(name)
    protected = ['AGENTS.md','_bmad-output/project-context.md','.gitattributes',
        'backend/migrations/0001_schema_metadata.sql','backend/migrations/0002_registration.sql',
        'uv.lock','frontend/package-lock.json','pyproject.toml','frontend/package.json',
        '_bmad-output/planning-artifacts/epics.md','_bmad-output/implementation-artifacts/sprint-plan-v1-baseline.md']
    checks = {}
    for name in protected:
        before, after = git('show',f'{BASELINE}:{name}'), (ROOT/name).read_bytes()
        exact = name.endswith('.sql') or name == '.gitattributes'
        assert (before == after if exact else before.replace(b'\r\n',b'\n') == after.replace(b'\r\n',b'\n')), name
        checks[name] = dict(sha256=sha(after), unchanged=True, comparison='原始字节' if exact else 'Git文本换行规范化')
    tracked = [n for n in selected if n not in untracked]
    patch = bytearray(git('diff','--binary',BASELINE,'--',*tracked)) if tracked else bytearray()
    for name in selected:
        if name in untracked:
            result = subprocess.run(['git','diff','--no-index','--binary','--','/dev/null',name],cwd=ROOT,capture_output=True)
            if result.returncode not in (0,1): raise RuntimeError('新增文件差异失败：'+name)
            patch.extend(result.stdout)
    destination.mkdir(parents=True)
    temp_path = Path(tempfile.mkdtemp(prefix='story-1.2-diff-'))/'complete.patch'
    temp_path.write_bytes(patch)
    manifest = dict(recorded_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
        baseline_commit=BASELINE,current_head=git('rev-parse','HEAD').decode().strip(),
        thread_id=os.environ.get('CODEX_THREAD_ID'),code_state='未提交完整工作区；未暂存/提交/推送',
        patch_sha256=sha(patch),input_file_count=len(selected),
        files={n:sha((ROOT/n).read_bytes()) for n in selected},
        new_untracked_inputs=[n for n in selected if n in untracked],
        excluded_unrelated={n:sha((ROOT/n).read_bytes()) for n in excluded},protected=checks,
        self_exclusion='本次四个输出在捕获输入时尚未创建，不递归自包含；旧轮次封存也作为输入纳入。源码、测试、文档、原始证据及旧封存全部纳入。',
        temp_diff_for_developer_self_check=str(temp_path))
    (destination/'complete.patch').write_bytes(patch)
    (destination/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    outputs=[str((destination/n).relative_to(ROOT)).replace('\\','/') for n in sorted(DERIVED)]
    (destination/'files.txt').write_text('\n'.join(selected+outputs)+'\n',encoding='utf-8')
    with zipfile.ZipFile(destination/'review-input.zip','w',zipfile.ZIP_DEFLATED) as archive:
        for name in selected: archive.write(ROOT/name,'current/'+name)
        for name in ['complete.patch','manifest.json','files.txt']: archive.write(destination/name,name)
    print(json.dumps(dict(input_files=len(selected),new_inputs=len(manifest['new_untracked_inputs']),patch_bytes=len(patch),patch_sha256=sha(patch),temp_diff=str(temp_path),destination=str(destination),unrelated_preserved=len(excluded)),ensure_ascii=False))


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True)
    capture(Path(parser.parse_args().output).resolve())

"""2.5只读交付：固定完整HEAD、源码差异/新增全文及原字节指纹，不复制历史树。"""
from datetime import datetime, timezone, timedelta
import difflib
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import re
import tempfile
ROOT = Path(__file__).resolve().parents[1]
BASELINE = 'a0b9dfd65b29c27b0bc6f30f90e53d8ab1331c0a'
OUTPUT = ROOT/'evidence/acceptance/2.5/delivery'


def git(*args):
    return subprocess.check_output(['git', '-c', 'core.quotepath=false', *args], cwd=ROOT, stderr=subprocess.PIPE)


def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    approval = json.loads((ROOT/'evidence/acceptance/2.5/spec-approval.json').read_text(encoding='utf-8'))
    frozen = re.search(r'<frozen-after-approval[\s\S]*?</frozen-after-approval>', (ROOT/approval['spec']).read_text(encoding='utf-8')).group()
    assert hashlib.sha256(frozen.encode('utf-8')).hexdigest() == approval['frozen_block_sha256'], '批准冻结块变化'
    assert git('rev-parse', 'HEAD').decode().strip() == BASELINE, 'HEAD变化，拒绝替换真实基线'
    baseline = json.loads((ROOT/'evidence/acceptance/2.5/preflight-baseline.json').read_text(encoding='utf-8'))
    index = Path(git('rev-parse', '--git-path', 'index').decode().strip())
    if not index.is_absolute(): index = ROOT/index
    assert digest(index) == baseline['git_index_sha256'] and not git('diff', '--cached', '--name-only').strip(), '索引变化，拒绝冒称未暂存'
    for item in baseline['protected']:
        assert digest(ROOT/item['path']) == item['sha256'], '保护文件变化：'+item['path']
    tracked = set(git('diff', '--name-only', BASELINE).decode('utf-8').splitlines())
    untracked = set(git('ls-files', '--others', '--exclude-standard').decode('utf-8').splitlines())
    changed = tracked | untracked
    sources = sorted(p for p in changed if p.startswith(('backend/', 'frontend/', 'scripts/')))
    documents = sorted(p for p in changed if p in ['README.md', 'decision-log.md', 'evidence/sprints/sprint-2/progress.md'] or p.startswith('_bmad-output/implementation-artifacts/'))
    def patch(paths):
        result = []
        for name in paths:
            old = git('show', BASELINE+':'+name).decode('utf-8').replace('\r\n','\n') if name in tracked else ''
            current = (ROOT/name).read_text(encoding='utf-8') if (ROOT/name).exists() else ''
            result.append('diff --git a/'+name+' b/'+name+'\n')
            result.extend(difflib.unified_diff(old.splitlines(keepends=True), current.splitlines(keepends=True),
                fromfile='a/'+name if name in tracked else '/dev/null', tofile='b/'+name, n=3))
        return ''.join(result)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    source_patch = patch(sources)
    (OUTPUT/'source.patch').write_text(source_patch, encoding='utf-8', newline='\n')
    (OUTPUT/'documents.patch').write_text(patch(documents), encoding='utf-8', newline='\n')
    with tempfile.NamedTemporaryFile(prefix='story-2-5-full-source-', suffix='.patch', delete=False) as stream:
        stream.write(source_patch.encode('utf-8')); temporary = stream.name
    def entry(name):
        path = ROOT/name
        return dict(path=name, size=path.stat().st_size, sha256=digest(path))
    all_sources = set(git('ls-files', '-co', '--exclude-standard', '--', 'backend', 'frontend', 'scripts', 'pyproject.toml', 'uv.lock',
        '.python-version', '.gitattributes', 'config.example.toml', '.env.example').decode('utf-8').splitlines())
    manifest = dict(baseline=BASELINE, head=BASELINE, branch=git('branch', '--show-current').decode().strip(),
        observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(), git_index_sha256=digest(index), git_index_unchanged=True,
        excluded_existing_untracked='evidence/reviews/2.4/round-01/empty-npm-config/cache/',
        source_files=[entry(p) for p in sorted(all_sources) if (ROOT/p).is_file()],
        build_files=[entry(p.relative_to(ROOT).as_posix()) for p in sorted((ROOT/'frontend/dist').rglob('*')) if p.is_file()],
        changes=[entry(p)|dict(new=p in untracked) for p in sources+documents], protected=baseline['protected'],
        patches={name:digest(OUTPUT/name) for name in ['source.patch','documents.patch']}, temp_source_diff=temporary,
        patch_format='完整源码差异含新增文件全文；文本差异LF，指纹为磁盘原字节；无ZIP/历史树副本',
        python=sys.version, sqlite=sqlite3.sqlite_version, independent_review=None, human_acceptance=None)
    (OUTPUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n', encoding='utf-8')
    (OUTPUT/'status.txt').write_bytes(git('status','--short','--branch'))
    evidence = ROOT/'evidence/acceptance/2.5'
    entries = [entry(p.relative_to(ROOT).as_posix()) for p in sorted(evidence.rglob('*')) if p.is_file() and p != OUTPUT/'evidence-manifest.json']
    (OUTPUT/'evidence-manifest.json').write_text(json.dumps(entries,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(baseline=BASELINE, changed_sources=len(sources), new_sources=sum(p in untracked for p in sources),
        source_lines=len(source_patch.splitlines()), source_diff=temporary, evidence_files=len(entries)),ensure_ascii=False))


if __name__ == '__main__': main()

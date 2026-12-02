"""2.3只读Git捕获：真实基线、完整源码/新增全文差异和文件指纹，不复制旧证据树。"""
from datetime import datetime, timezone, timedelta
import difflib
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BASELINE = 'dbc6d5b4e0498a600113b1c04c5bdac232155707'
OUTPUT = ROOT / 'evidence/acceptance/2.3/delivery'


def git(*args):
    return subprocess.check_output(['git', '-c', 'core.quotepath=false', *args], cwd=ROOT, stderr=subprocess.PIPE)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    if git('rev-parse', 'HEAD').decode().strip() != BASELINE:
        raise RuntimeError('HEAD已改变，请先核对基线，不自动换基线')
    baseline = json.loads((ROOT / 'evidence/acceptance/2.3/preflight-baseline.json').read_text(encoding='utf-8'))
    index = Path(git('rev-parse', '--git-path', 'index').decode().strip())
    if not index.is_absolute(): index = ROOT / index
    if digest(index) != baseline['git_index_sha256'] or git('diff', '--cached', '--name-only').strip():
        raise RuntimeError('索引与开工不一致，请核对；工具不操作索引')
    for item in baseline['protected']:
        if digest(ROOT / item['path']) != item['sha256']:
            raise RuntimeError('保护文件改变：' + item['path'])
    OUTPUT.mkdir(parents=True, exist_ok=True)
    tracked = set(git('diff', '--name-only', BASELINE).decode('utf-8').splitlines())
    untracked = set(git('ls-files', '--others', '--exclude-standard').decode('utf-8').splitlines())
    paths = tracked | untracked
    source = sorted(p for p in paths if p.startswith(('backend/', 'frontend/', 'scripts/')) or p in ['pyproject.toml', 'uv.lock', '.gitattributes', '.python-version'])
    documents = sorted(p for p in paths if p in ['README.md', 'decision-log.md'] or p.startswith('_bmad-output/implementation-artifacts/'))

    def patch(names):
        chunks = []
        for name in names:
            old = git('show', BASELINE + ':' + name).decode('utf-8').replace('\r\n', '\n') if name in tracked else ''
            current = (ROOT / name).read_text(encoding='utf-8') if (ROOT / name).exists() else ''
            chunks.append('diff --git a/' + name + ' b/' + name + '\n')
            chunks.extend(difflib.unified_diff(old.splitlines(keepends=True), current.splitlines(keepends=True),
                fromfile='a/' + name if name in tracked else '/dev/null', tofile='b/' + name, n=3))
        return ''.join(chunks)

    source_patch = patch(source)
    (OUTPUT / 'source.patch').write_text(source_patch, encoding='utf-8', newline='\n')
    (OUTPUT / 'documents.patch').write_text(patch(documents), encoding='utf-8', newline='\n')
    with tempfile.NamedTemporaryFile(prefix='story-2-3-full-source-', suffix='.patch', delete=False) as temp:
        temp.write(source_patch.encode('utf-8')); temporary = temp.name

    def entry(name):
        path = ROOT / name
        return dict(path=name, size=path.stat().st_size, sha256=digest(path))
    all_source = set(git('ls-files', '-co', '--exclude-standard', '--', 'backend', 'frontend', 'scripts',
        'pyproject.toml', 'uv.lock', '.python-version', '.gitattributes', 'config.example.toml', '.env.example').decode('utf-8').splitlines())
    manifest = dict(baseline=BASELINE, head=git('rev-parse', 'HEAD').decode().strip(), branch=git('branch', '--show-current').decode().strip(),
        observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
        source_files=[entry(p) for p in sorted(all_source) if (ROOT/p).is_file()],
        build_files=[entry(p.relative_to(ROOT).as_posix()) for p in sorted((ROOT/'frontend/dist').rglob('*')) if p.is_file()],
        changes=[entry(p) | dict(new=p in untracked) for p in source + documents],
        protected=baseline['protected'], git_index_sha256=digest(index), git_index_unchanged=True,
        patches={name: digest(OUTPUT/name) for name in ['source.patch', 'documents.patch']}, temp_source_diff=temporary,
        patch_format='源码/新增全文均含于source.patch；可读差异统一LF，文件指纹按磁盘原字节',
        python=sys.version, sqlite=sqlite3.sqlite_version,
        packages={name: version(name) for name in ['Flask', 'Werkzeug', 'Flask-WTF', 'waitress', 'pytest']},
        human_acceptance=None, independent_review=None)
    (OUTPUT/'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    (OUTPUT/'status.txt').write_bytes(git('status', '--short', '--branch'))
    evidence = ROOT/'evidence/acceptance/2.3'
    evidence_files = [entry(p.relative_to(ROOT).as_posix()) for p in sorted(evidence.rglob('*')) if p.is_file() and p != OUTPUT/'evidence-manifest.json']
    (OUTPUT/'evidence-manifest.json').write_text(json.dumps(evidence_files, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(dict(baseline=BASELINE, changed_source_count=len(source), new_source_count=sum(p in untracked for p in source),
        source_diff_lines=len(source_patch.splitlines()), temp_source_diff=temporary, evidence_file_count=len(evidence_files)), ensure_ascii=False))


if __name__ == '__main__': main()

"""2.2评审材料：只读Git、完整源码差异和新增文件；不暂存、不递归复制证据。"""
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
BASELINE = 'cd620e756c4252d56ad210e646dbf7bedfcd3fec'
OUTPUT = ROOT / 'evidence/acceptance/2.2/delivery'


def git(*args):
    return subprocess.check_output(['git', '-c', 'core.quotepath=false', *args], cwd=ROOT, stderr=subprocess.PIPE)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    head = git('rev-parse', 'HEAD').decode().strip()
    if head != BASELINE: raise RuntimeError('HEAD已变化，必须先核对真实基线')
    if git('diff', '--cached', '--name-only').strip(): raise RuntimeError('暂存区有变化，请保留并核对，工具不修改索引')
    tracked = git('diff', '--name-only', BASELINE).decode('utf-8').splitlines()
    untracked = git('ls-files', '--others', '--exclude-standard').decode('utf-8').splitlines()
    source = lambda p: p.startswith(('backend/', 'frontend/', 'scripts/'))
    source_paths = sorted(p for p in set(tracked + untracked) if source(p))
    document_paths = sorted(p for p in set(tracked + untracked) if p in ['README.md', 'decision-log.md'] or p.startswith('_bmad-output/implementation-artifacts/'))
    def patch(paths):
        chunks = []
        for name in paths:
            path = ROOT / name
            old = git('show', BASELINE + ':' + name).decode('utf-8').replace('\r\n', '\n') if name in tracked else ''
            current = path.read_text(encoding='utf-8') if path.exists() else ''
            chunks.append('diff --git a/' + name + ' b/' + name + '\n')
            chunks.extend(difflib.unified_diff(old.splitlines(keepends=True), current.splitlines(keepends=True),
                fromfile='a/' + name if name in tracked else '/dev/null', tofile='b/' + name, n=3))
        return ''.join(chunks)
    source_diff = patch(source_paths)
    (OUTPUT / 'source.patch').write_text(source_diff, encoding='utf-8', newline='\n')
    (OUTPUT / 'documents.patch').write_text(patch(document_paths), encoding='utf-8', newline='\n')
    with tempfile.NamedTemporaryFile(prefix='story-2-2-full-source-', suffix='.patch', delete=False) as temporary:
        temporary.write(source_diff.encode('utf-8')); temp_path = temporary.name
    all_source = git('ls-files', '-co', '--exclude-standard', '--', 'backend/app', 'backend/migrations', 'backend/tests',
        'frontend/src', 'frontend/tests', 'scripts', 'pyproject.toml', 'uv.lock', 'frontend/package.json', 'frontend/package-lock.json', '.gitattributes').decode('utf-8').splitlines()
    source_manifest = [{'path': name, 'size': (ROOT / name).stat().st_size, 'sha256': digest(ROOT / name)}
                       for name in sorted(set(all_source)) if (ROOT / name).is_file()]
    build_manifest = [{'path': p.relative_to(ROOT).as_posix(), 'size': p.stat().st_size, 'sha256': digest(p)}
                      for p in sorted((ROOT / 'frontend/dist').rglob('*')) if p.is_file()]
    changed = [{'path': name, 'new': name in untracked, 'size': (ROOT / name).stat().st_size,
                'sha256': digest(ROOT / name)} for name in source_paths + document_paths]
    (OUTPUT / 'changed-files.json').write_text(json.dumps(changed, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    protected = ['AGENTS.md', '_bmad-output/project-context.md', 'uv.lock', 'frontend/package-lock.json'] + [p.as_posix() for p in sorted(Path('backend/migrations').glob('*.sql')) if not p.name.startswith('0008_')]
    # 绝对工作目录是本项目；读取Git blob与工作区原始字节，保护旧迁移/规则/锁。
    protection = {name: hashlib.sha256(git('show', BASELINE + ':' + name)).hexdigest() == digest(ROOT / name) for name in protected}
    assert all(protection.values())
    manifest = {'baseline': BASELINE, 'head': head, 'branch': git('branch', '--show-current').decode().strip(),
        'observed_at': datetime.now(timezone(timedelta(hours=8))).isoformat(), 'source_files': source_manifest,
        'build_files': build_manifest,
        'changed_source_count': len(source_paths), 'new_source_count': sum(name in untracked for name in source_paths),
        'protected_original_bytes': protection,
        'patches': {name: digest(OUTPUT / name) for name in ['source.patch', 'documents.patch']},
        'temp_source_diff': temp_path, 'python': sys.version, 'sqlite': sqlite3.sqlite_version,
        'packages': {name: version(name) for name in ['Flask', 'Werkzeug', 'Flask-WTF', 'waitress', 'pytest']},
        'git_index_changed_by_tool': False, 'human_acceptance': None, 'independent_review': None}
    (OUTPUT / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (OUTPUT / 'status.txt').write_bytes(git('status', '--short', '--branch'))
    evidence = ROOT / 'evidence/acceptance/2.2'
    evidence_files = [{'path': p.relative_to(evidence).as_posix(), 'size': p.stat().st_size, 'sha256': digest(p)}
        for p in sorted(evidence.rglob('*')) if p.is_file() and p != OUTPUT / 'evidence-manifest.json']
    (OUTPUT / 'evidence-manifest.json').write_text(json.dumps(evidence_files, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'source_paths': source_paths, 'source_diff_lines': len(source_diff.splitlines()), 'temp_diff': temp_path,
                      'protected': protection, 'manifest': str(OUTPUT / 'manifest.json')}, ensure_ascii=False, indent=2))


if __name__ == '__main__': main()

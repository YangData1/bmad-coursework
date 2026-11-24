"""本故事完整源码差异/新增文件/指纹；只读Git，不暂存，不封存历史目录。"""

import argparse
from datetime import datetime, timezone
import difflib
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
BASELINE = '823de9ab3ca313d9bbb418d137f168154676326a'


def git(*args):
    return subprocess.check_output(['git', '-c', 'core.quotePath=false', *args], cwd=ROOT, stderr=subprocess.PIPE)


def paths(raw): return [p.decode('utf-8') for p in raw.split(b'\0') if p]
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def capture(output):
    if output.exists() or not output.is_relative_to(ROOT / 'evidence/reviews/1.8'):
        raise RuntimeError('只允许本故事新评审目录，不覆盖历史。')
    assert git('rev-parse', 'HEAD').decode().strip() == BASELINE
    assert not git('diff', '--cached', '--name-only').strip()
    tracked = set(paths(git('diff', '--name-only', '-z', BASELINE)))
    new = set(paths(git('ls-files', '--others', '--exclude-standard', '-z')))
    prefix = output.relative_to(ROOT).as_posix() + '/'
    changed = sorted(p for p in tracked | new if not p.startswith(prefix))
    protected = json.loads((ROOT / 'evidence/acceptance/1.8/preflight.json').read_text(encoding='utf-8'))['protected_files']
    assert all(digest(ROOT / p['path']) == p['sha256'] for p in protected)
    for p in changed:
        if p.startswith('evidence/'):
            assert p.startswith(('evidence/acceptance/1.8/', 'evidence/reviews/1.8/')) or p in {
                'evidence/metrics.csv', 'evidence/work-sessions.csv', 'evidence/worklog.csv', 'evidence/issues.csv'}, p
        assert not p.startswith(('instance/', '.analysis/')), p
    source = [p for p in changed if p.startswith(('backend/', 'frontend/', 'scripts/'))]
    existing = [p for p in source if p in tracked]
    patch = git('diff', '--no-ext-diff', '--no-color', '--unified=3', BASELINE, '--', *existing) if existing else b''
    for p in source:
        if p in new:
            current = (ROOT / p).read_text(encoding='utf-8').splitlines(keepends=True)
            patch += ('diff --git a/' + p + ' b/' + p + '\nnew file mode 100644\n' + ''.join(
                difflib.unified_diff([], current, fromfile='/dev/null', tofile='b/' + p))).encode('utf-8')
    output.mkdir(parents=True)
    (output / 'source.patch').write_bytes(patch)
    with TemporaryDirectory(prefix='email18-diff-replay-') as directory:
        destination = Path(directory).resolve()
        for p in existing:
            target = destination / p
            assert target.resolve().is_relative_to(destination)
            target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(git('show', BASELINE + ':' + p))
        subprocess.run(['git', 'apply', '--whitespace=error', str(output / 'source.patch')], cwd=destination, check=True, capture_output=True)
        assert all((destination / p).read_bytes().replace(b'\r\n', b'\n') == (ROOT / p).read_bytes().replace(b'\r\n', b'\n') for p in source)
    derived = ['files.txt', 'source.patch', 'manifest.json']
    (output / 'files.txt').write_text('\n'.join(changed + [prefix + p for p in derived]) + '\n', encoding='utf-8')
    entries = [dict(path=p, bytes=(ROOT / p).stat().st_size, sha256=digest(ROOT / p),
                    git_state='modified' if p in tracked else 'untracked-new') for p in changed]
    manifest = dict(recorded_at=datetime.now(timezone.utc).isoformat(), baseline_commit=BASELINE,
                    actual_head=git('rev-parse', 'HEAD').decode().strip(), branch=git('branch', '--show-current').decode().strip(),
                    code_state='未提交工作区；包含全部新增源码，索引无暂存，未提交推送',
                    files=entries, source_paths=source, source_patch_replayed=True,
                    replay_comparison='Git规范化LF内容；逐文件SHA-256为当前原始字节',
                    protected_files=protected, protected_files_unchanged=True,
                    derived=[dict(path=prefix+p, bytes=(output / p).stat().st_size, sha256=digest(output / p)) for p in derived if p != 'manifest.json'],
                    self_hash_exclusion=prefix+'manifest.json', archives_created=0,
                    exclusions=['个人配置/库/既有凭据', '隔离库/新生成工具口令/Mock收件箱/Edge配置', '依赖/构建/缓存', '旧故事材料复制/递归ZIP'])
    (output / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    git('diff', '--check')
    print(json.dumps(dict(baseline=BASELINE, source_files=len(source), files=len(entries),
                          patch_bytes=len(patch), source_patch_replayed=True, archives_created=0), ensure_ascii=False))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--output', required=True)
    capture(Path(p.parse_args().output).resolve())

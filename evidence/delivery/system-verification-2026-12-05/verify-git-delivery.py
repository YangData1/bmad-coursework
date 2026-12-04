"""只读核对本次工作区、将来暂存区或提交；不创建Git对象或修改配置。"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
BASE = Path(__file__).resolve().parent
BASELINE = 'bb6ef6a6c1e20128467847f933f063ac08599a96'
MANIFEST = BASE / 'git-delivery-manifest.json'
CANDIDATE = 'evidence/system-verification/2026-12-05-02/candidate-source-manifest.json'
EXCLUSIONS = [
    'evidence/acceptance/2.7/backend-target-01.log',
    'evidence/reviews/2.4/round-01/empty-npm-config/cache/',
    'evidence/reviews/2.6/round-01/empty-npm-config/cache/',
    'evidence/reviews/2.6/round-02/empty-npm-config/cache/',
]


def git(*args, data=None):
    result = subprocess.run(['git', '--no-optional-locks', '-c', 'core.longpaths=true',
                             *args], cwd=ROOT, input=data, capture_output=True)
    if result.returncode:
        raise RuntimeError(repr(args) + '\n' + result.stderr.decode('utf-8', 'replace'))
    return result.stdout


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def oid(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def paths(raw):
    return {p.decode('utf-8') for p in raw.split(b'\0') if p}


def excluded(path):
    return any(path.startswith(p) if p.endswith('/') else path == p for p in EXCLUSIONS)


def delta():
    tracked = paths(git('diff', '--name-only', '-z', BASELINE))
    untracked = paths(git('ls-files', '--others', '--exclude-standard', '-z'))
    return tracked | {p for p in untracked if not excluded(p)}


def blobs(specs):
    raw = git('cat-file', '--batch', data=('\n'.join(specs) + '\n').encode('utf-8'))
    values, offset = {}, 0
    for spec in specs:
        end = raw.index(b'\n', offset)
        header = raw[offset:end].split()
        if len(header) != 3 or header[1] != b'blob':
            raise RuntimeError('缺少blob：' + spec)
        size = int(header[2])
        offset = end + 1
        values[spec] = raw[offset:offset + size]
        offset += size + 1
    return values


def simulate(listed):
    request = ('\n'.join(listed) + '\n').encode('utf-8')
    attrs = git('check-attr', '-z', '--stdin', 'text', 'eol', 'filter',
                'working-tree-encoding', 'ident', data=request).split(b'\0')
    if any(attrs[i + 2] != b'unspecified' for i in range(0, len(attrs) - 1, 3)):
        raise RuntimeError('交付路径出现生效Git属性，须重新核对转换规则')
    simulated = git('-c', 'core.autocrlf=false', '-c', 'core.safecrlf=true',
                    'hash-object', '--stdin-paths', data=request).decode().splitlines()
    if simulated != [oid((ROOT / p).read_bytes()) for p in listed]:
        raise RuntimeError('模拟暂存转换了原字节')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['worktree', 'index', 'commit'])
    parser.add_argument('--ref', default='HEAD')
    args = parser.parse_args()
    manifest = load(MANIFEST)
    listed = (BASE / 'commit-paths.txt').read_text(encoding='utf-8').splitlines()
    expected = set(listed)
    errors = []
    if listed != sorted(expected) or not listed:
        errors.append('清单未排序/重复/为空')
    if expected != {e['path'] for e in manifest['files']} | {manifest['self_path']}:
        errors.append('清单与manifest范围不同')
    for name in listed:
        p = ROOT / name
        if Path(name).is_absolute() or '..' in Path(name).parts or p.is_symlink() or not p.resolve().is_relative_to(ROOT):
            raise RuntimeError('不安全路径：' + name)
        if excluded(name):
            errors.append('排除项混入交付：' + name)
    sources = load(ROOT / CANDIDATE)['files']
    builds = [e for e in sources if e['path'].startswith('frontend/dist/')]
    sources = [e for e in sources if not e['path'].startswith('frontend/dist/')]
    if len(sources) != 319 or len(builds) != 3:
        errors.append('候选清单数量异常')
    prefix = ':' if args.mode == 'index' else args.ref + ':'
    content = (blobs([prefix + name for name in sorted(expected | {e['path'] for e in sources})])
               if args.mode != 'worktree' else {})
    for entry in manifest['files']:
        raw = (ROOT / entry['path']).read_bytes()
        if (len(raw), sha(raw), oid(raw)) != (entry['size'], entry['sha256'], entry['git_blob_oid']):
            errors.append('工作区指纹变化：' + entry['path'])
    for name in listed:
        if args.mode != 'worktree' and content[prefix + name] != (ROOT / name).read_bytes():
            errors.append('blob与原字节不同：' + name)
    for entry in sources + builds:
        p = ROOT / entry['path']
        if not p.is_file() or sha(p.read_bytes()) != entry['sha256']:
            errors.append('候选源/构建变化或缺失：' + entry['path'])
        if args.mode != 'worktree' and entry in sources and sha(content[prefix + entry['path']]) != entry['sha256']:
            errors.append('候选源码blob不符：' + entry['path'])
    for entry in manifest['existing_local_exclusions']:
        p = ROOT / entry['path']
        if not p.is_file() or sha(p.read_bytes()) != entry['sha256']:
            errors.append('既有保留项变化：' + entry['path'])
    head = git('rev-parse', 'HEAD').decode().strip()
    if git('branch', '--show-current').decode().strip() != 'main':
        errors.append('分支不是main')
    if args.mode in ['worktree', 'index'] and head != BASELINE:
        errors.append('HEAD已变化')
    if args.mode in ['worktree', 'index'] and delta() != expected:
        errors.append('当前变动/未跟踪集合不等于交付清单')
    if args.mode == 'worktree':
        if git('diff', '--cached', '--name-only', '-z'):
            errors.append('预检暂存区非空')
        simulate(listed)
    elif args.mode == 'index':
        if paths(git('diff', '--cached', '--no-renames', '--name-only', '-z', BASELINE)) != expected:
            errors.append('暂存增量与清单不符')
    else:
        revision = git('rev-parse', '--verify', args.ref + '^{commit}').decode().strip()
        if git('rev-list', '--parents', '-n', '1', revision).decode().split() != [revision, BASELINE]:
            errors.append('不是基线的单父直接后继')
        if paths(git('diff-tree', '--no-commit-id', '--no-renames', '--name-only', '-r', '-z', revision)) != expected:
            errors.append('提交增量与清单不符')
        if git('diff', '--cached', '--name-only', '-z', revision):
            errors.append('当前索引不同于该提交')
        remaining = paths(git('diff', '--name-only', '-z', revision)) | {
            p for p in paths(git('ls-files', '--others', '--exclude-standard', '-z')) if not excluded(p)}
        if remaining:
            errors.append('提交后存在额外交付外变动：' + repr(sorted(remaining)))
    print(json.dumps(dict(mode=args.mode, passed=not errors, delivery_files_checked=len(listed),
                          candidate_sources_checked=len(sources), local_builds_checked=len(builds),
                          preserved_local_files=len(manifest['existing_local_exclusions']),
                          manifest_sha256=sha(MANIFEST.read_bytes()), errors=errors,
                          git_objects_or_index_written=False), ensure_ascii=True, indent=2))
    return int(bool(errors))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError, KeyError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)

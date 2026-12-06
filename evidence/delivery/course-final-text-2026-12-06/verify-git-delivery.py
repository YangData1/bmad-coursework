"""Read-only worktree/index/commit byte verification. Never stages or writes objects."""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import sys

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[2]
BASELINE = '5f9d499403d66078275ed6ca05dff640e671a13b'
MANIFEST = BASE / 'git-delivery-manifest.json'
EXCLUSIONS = ['evidence/acceptance/2.7/backend-target-01.log',
              'evidence/reviews/2.4/round-01/empty-npm-config/cache/',
              'evidence/reviews/2.6/round-01/empty-npm-config/cache/',
              'evidence/reviews/2.6/round-02/empty-npm-config/cache/']


def git(*args, data=None):
    p = subprocess.run(['git', '--no-optional-locks', '-c', 'core.longpaths=true',
                        '-c', 'core.autocrlf=false', *args], cwd=ROOT, input=data, capture_output=True)
    if p.returncode:
        raise RuntimeError(repr(args) + ': ' + p.stderr.decode('utf-8', 'replace'))
    return p.stdout


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def oid(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def paths(raw):
    return {v.decode('utf-8') for v in raw.split(b'\0') if v}


def excluded(name):
    return any(name.startswith(v) if v.endswith('/') else name == v for v in EXCLUSIONS)


def delta(reference=BASELINE):
    return paths(git('diff', '--no-renames', '--name-only', '-z', reference)) | {
        n for n in paths(git('ls-files', '--others', '--exclude-standard', '-z')) if not excluded(n)}


def blobs(specs):
    raw = git('cat-file', '--batch', data=('\n'.join(specs) + '\n').encode('utf-8'))
    result = {}
    offset = 0
    for spec in specs:
        end = raw.index(b'\n', offset)
        header = raw[offset:end].split()
        if len(header) != 3 or header[1] != b'blob':
            raise RuntimeError('缺少原始blob：' + spec)
        size = int(header[2])
        offset = end + 1
        value = raw[offset:offset + size]
        if len(value) != size or raw[offset + size:offset + size + 1] != b'\n':
            raise RuntimeError('blob输出长度异常：' + spec)
        result[spec] = value
        offset += size + 1
    if offset != len(raw):
        raise RuntimeError('blob输出有额外内容')
    return result


def simulate(listed):
    request = ('\n'.join(listed) + '\n').encode('utf-8')
    attrs = git('check-attr', '-z', '--stdin', 'text', 'eol', 'filter',
                'working-tree-encoding', 'ident', data=request).split(b'\0')
    if any(attrs[i + 2] != b'unspecified' for i in range(0, len(attrs) - 1, 3)):
        raise RuntimeError('交付路径出现生效属性；须重新核对过滤规则')
    clean = git('-c', 'core.safecrlf=true', 'hash-object', '--stdin-paths', data=request).decode().splitlines()
    if clean != [oid((ROOT / n).read_bytes()) for n in listed]:
        raise RuntimeError('单次autocrlf=false仍改变文件原字节')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['worktree', 'index', 'commit'])
    parser.add_argument('--ref', default='HEAD')
    parser.add_argument('--manifest-sha256')
    args = parser.parse_args()
    mh = sha(MANIFEST.read_bytes())
    if args.manifest_sha256 and mh.lower() != args.manifest_sha256.lower():
        raise RuntimeError('manifest摘要与预先固定值不同')
    m = load(MANIFEST)
    listed = (BASE / 'commit-paths.txt').read_text(encoding='utf-8').splitlines()
    expected = set(listed)
    assert listed and listed == sorted(expected), '路径清单为空/重复/未排序'
    assert expected == {e['path'] for e in m['files']} | {m['self_path']}, '清单和manifest不对应'
    for n in listed:
        p = ROOT / n
        assert not Path(n).is_absolute() and '..' not in Path(n).parts, n
        assert '\n' not in n and '\r' not in n and not p.is_symlink(), n
        assert p.is_file() and p.resolve().is_relative_to(ROOT) and not excluded(n), n
    for e in m['files']:
        raw = (ROOT / e['path']).read_bytes()
        assert (len(raw), sha(raw), oid(raw)) == (e['size'], e['sha256'], e['git_blob_oid']), e['path']
    for e in m['source_files'] + m['local_build_files']:
        assert sha((ROOT / e['path']).read_bytes()) == e['sha256'], e['path']
    for n, h in m['protected_history'].items():
        assert sha((ROOT / n).read_bytes()) == h, '保护原件变化：' + n
    for n, h in m['existing_local_exclusions'].items():
        assert sha((ROOT / n).read_bytes()) == h, '本地保留项变化：' + n
    actual_exclusions = {n for n in paths(git('ls-files', '--others', '--exclude-standard', '-z')) if excluded(n)}
    assert actual_exclusions == set(m['existing_local_exclusions']), '排除范围变化'
    assert git('branch', '--show-current').decode().strip() == 'main', '分支变化'
    head = git('rev-parse', 'HEAD').decode().strip()
    if args.mode in ['worktree', 'index']:
        assert head == BASELINE and delta() == expected, '基线或完整交付范围变化'
    if args.mode == 'worktree':
        assert not git('diff', '--cached', '--name-only'), '预检暂存区非空'
        index = Path(git('rev-parse', '--git-path', 'index').decode().strip())
        index = index if index.is_absolute() else ROOT / index
        assert sha(index.read_bytes()) == m['initial_index_sha256'], '索引原字节变化'
        simulate(listed)
    else:
        if args.mode == 'index':
            assert paths(git('diff', '--cached', '--no-renames', '--name-only', '-z', BASELINE)) == expected, '暂存路径不符'
            prefix = ':'
        else:
            revision = git('rev-parse', '--verify', args.ref + '^{commit}').decode().strip()
            assert revision == head, '请在新提交HEAD核对，不使用其他历史ref'
            assert git('rev-list', '--parents', '-n', '1', revision).decode().split() == [revision, BASELINE], '不是原基线单父直接后继'
            assert paths(git('diff-tree', '--no-commit-id', '--no-renames', '--name-only', '-r', '-z', revision)) == expected, '提交路径不符'
            assert not git('diff', '--cached', '--name-only', '-z', revision), '索引与新提交不同'
            assert not delta(revision), '提交后仍有额外交付变动'
            prefix = revision + ':'
        source_names = {e['path'] for e in m['source_files']}
        content = blobs([prefix + n for n in sorted(expected | source_names)])
        for n in listed:
            assert content[prefix + n] == (ROOT / n).read_bytes(), 'blob不等于原字节：' + n
        for e in m['source_files']:
            assert sha(content[prefix + e['path']]) == e['sha256'], '源码blob不符：' + e['path']
    print(json.dumps({'mode': args.mode, 'passed': True, 'delivery_files': len(listed),
                      'source_files': len(m['source_files']), 'local_builds': len(m['local_build_files']),
                      'preserved_local_files': len(m['existing_local_exclusions']),
                      'protected_history_files': len(m['protected_history']), 'manifest_sha256': mh,
                      'git_objects_or_index_written': False}, ensure_ascii=False))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, AssertionError, RuntimeError, KeyError) as e:
        print('交付核对失败：' + str(e), file=sys.stderr)
        sys.exit(1)

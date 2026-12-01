"""2.2交付只读核对：不暂存、不提交、不推送、不运行产品或Git原六项测试。"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[3]
BASE = Path(__file__).resolve().parent


def git(*args, allowed=(0,)):
    result = subprocess.run(['git', '-c', 'core.autocrlf=false', '-c', 'core.quotepath=false', *args], cwd=ROOT, capture_output=True)
    if result.returncode not in allowed:
        raise RuntimeError('Git只读检查失败：' + ' '.join(args) + '\n' + result.stderr.decode('utf-8', errors='replace'))
    return result


def paths_from(data):
    return sorted(p for p in data.decode('utf-8').split('\0') if p)


def diagnostics(data):
    records = []
    for line in data.decode('utf-8', errors='strict').splitlines():
        match = re.match(r'^(.+?):(\d+): (trailing whitespace\.|space before tab in indent\.|new blank line at EOF\.)$', line)
        if match:
            records.append({'path': match[1], 'line': int(match[2]), 'message': match[3]})
    return sorted(records, key=lambda r: (r['path'], r['line'], r['message']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    for name in ['worktree', 'staged', 'commit', 'checkout']:
        mode.add_argument('--' + name, action='store_true')
    args = parser.parse_args()
    delivery = json.loads((BASE / 'git-delivery-checks.json').read_text(encoding='utf-8'))
    paths = (BASE / 'commit-paths.txt').read_text(encoding='utf-8').splitlines()
    assert paths == sorted(set(paths)) and len(paths) == delivery['statistics']['file_count'], '路径重复、顺序或数量不符'
    expected = {entry['path']: entry for entry in delivery['fingerprints']}
    assert set(paths) == set(expected) | set(delivery['self_hash_exclusion']), '清单与指纹范围不同'
    assert all(not Path(p).is_absolute() and '..' not in Path(p).parts for p in paths), '越界路径'
    for name, entry in expected.items():
        p = ROOT / name
        assert p.is_file() and not p.is_symlink(), '缺少或不允许的文件：' + name
        raw = p.read_bytes()
        assert len(raw) == entry['size'] and hashlib.sha256(raw).hexdigest() == entry['sha256'], '原字节指纹不符：' + name
    assert all((ROOT / p).is_file() for p in paths), '清单含缺失文件'
    total = sum((ROOT / p).stat().st_size for p in paths)
    largest = max(paths, key=lambda p: (ROOT / p).stat().st_size)
    assert total == delivery['statistics']['total_bytes'], '交付总字节数变化'
    assert (ROOT / largest).stat().st_size == delivery['statistics']['largest_file_bytes'], '最大文件大小变化'

    accepted = json.loads((BASE / 'accepted-manifest.json').read_text(encoding='utf-8'))
    for entry in accepted['source_files']:
        assert hashlib.sha256((ROOT / entry['path']).read_bytes()).hexdigest() == entry['sha256'], '已接受源码漂移：' + entry['path']
    build_checked = 0
    if not args.checkout:
        for entry in accepted['build_files']:
            assert hashlib.sha256((ROOT / entry['path']).read_bytes()).hexdigest() == entry['sha256'], '本机已接受构建漂移：' + entry['path']
            build_checked += 1
    assert delivery['original_git_six_executed'] is False and delivery['D22-01'] == 'medium/defer'
    branch = git('branch', '--show-current').stdout.decode().strip()
    assert branch == 'main', '当前不在main'

    if args.worktree or args.staged:
        assert git('rev-parse', 'HEAD').stdout.decode().strip() == delivery['baseline_commit'], 'HEAD已变化，请刷新交付'
        changed = paths_from(git('ls-files', '--modified', '--others', '--exclude-standard', '-z').stdout)
        if args.staged:
            changed = sorted(set(changed) | set(paths_from(git('diff', '--cached', '--name-only', '-z').stdout)))
        assert changed == paths, '实际修改/新增范围与清单不同'
    expected_whitespace = delivery['whitespace']['diagnostics']
    if args.worktree:
        assert git('diff', '--cached', '--name-only', '-z').stdout == b'', '索引已有暂存，停止工作区预检'
    if args.staged:
        actual = paths_from(git('diff', '--cached', '--name-only', '-z').stdout)
        assert actual == paths, '暂存路径与清单不同'
        for p in paths:
            blob = git('cat-file', 'blob', ':' + p).stdout
            assert blob == (ROOT / p).read_bytes(), '暂存字节被换行/过滤改变或内容过期：' + p
        check = git('-c', 'core.autocrlf=false', '-c', 'core.whitespace=cr-at-eol', 'diff', '--cached', '--check', allowed=(0, 1, 2, 3))
        assert diagnostics(check.stdout) == expected_whitespace, '暂存空白诊断不等于已记录历史范围，停止'
    if args.commit or args.checkout:
        assert git('rev-parse', 'HEAD^').stdout.decode().strip() == delivery['baseline_commit'], '提交父版本不是交付基线'
        actual = paths_from(git('diff-tree', '--no-commit-id', '--name-only', '-r', '-z', 'HEAD').stdout)
        assert actual == paths, '提交路径与清单不同'
        for p in paths:
            assert git('cat-file', 'blob', 'HEAD:' + p).stdout == (ROOT / p).read_bytes(), '提交/检出未保留原字节：' + p
        assert git('status', '--porcelain', '-z').stdout == b'', '提交后或检出工作区不干净'
        check = git('-c', 'core.autocrlf=false', '-c', 'core.whitespace=cr-at-eol', 'diff', '--check', 'HEAD^', 'HEAD', allowed=(0, 1, 2, 3))
        assert diagnostics(check.stdout) == expected_whitespace, '提交空白诊断发生变化'

    print(json.dumps({'result': 'passed', 'mode': next(name for name in ['worktree', 'staged', 'commit', 'checkout'] if getattr(args, name)),
                      'delivery_files': len(paths), 'bytes': total, 'reviewed_accepted_source_files': len(accepted['source_files']),
                      'local_build_files_checked': build_checked, 'build_artifacts_in_commit': False,
                      'historical_whitespace_diagnostics': len(expected_whitespace),
                      'git_write_actions_executed_by_checker': False, 'original_git_six_executed': False, 'D22-01': 'medium/defer'}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

"""2.3交付只读核对；Git原六项不执行，不暂存/提交/推送，不启动应用。"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent


def git(*args, allowed=(0,)):
    result = subprocess.run(['git', '-c', 'core.autocrlf=false', '-c', 'core.quotepath=false', *args], cwd=ROOT, capture_output=True)
    if result.returncode not in allowed:
        raise RuntimeError('Git只读检查失败：' + ' '.join(args) + '\n' + result.stderr.decode('utf-8', errors='replace'))
    return result


def names(raw):
    return sorted(set(p for p in raw.decode('utf-8').split('\0') if p))


def diagnostics(raw):
    found = []
    for line in raw.decode('utf-8').splitlines():
        match = re.match(r'^(.+?):(\d+): (trailing whitespace\.|space before tab in indent\.|new blank line at EOF\.)$', line)
        if match:
            found.append(dict(path=match[1], line=int(match[2]), message=match[3]))
    return sorted(found, key=lambda x: (x['path'], x['line'], x['message']))


def raw_oid(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    for name in ['worktree', 'staged', 'commit', 'checkout']: mode.add_argument('--' + name, action='store_true')
    args = p.parse_args()
    record = json.loads((HERE / 'git-delivery-checks.json').read_text(encoding='utf-8'))
    paths = (HERE / 'commit-paths.txt').read_text(encoding='utf-8').splitlines()
    assert paths == sorted(set(paths)) and len(paths) == record['statistics']['file_count'], '清单重复或数量变化'
    expected = {x['path']: x for x in record['fingerprints']}
    assert set(paths) == set(expected) | set(record['self_hash_exclusion']), '指纹和清单范围不同'
    for name in paths:
        assert not Path(name).is_absolute() and '..' not in Path(name).parts, '越界路径'
        file = ROOT / name
        assert file.is_file() and not file.is_symlink(), '文件缺失或符号链接：' + name
        raw = file.read_bytes()
        if name in expected:
            row = expected[name]
            assert len(raw) == row['size'] and hashlib.sha256(raw).hexdigest() == row['sha256'] and raw_oid(raw) == row['raw_git_oid'], '文件原字节漂移：' + name
    total = sum((ROOT / x).stat().st_size for x in paths)
    largest = max(paths, key=lambda x: ((ROOT / x).stat().st_size, x))
    assert total == record['statistics']['total_bytes'] and largest == record['statistics']['largest_file_path'], '统计漂移'
    assert (ROOT / largest).stat().st_size == record['statistics']['largest_file_bytes']
    accepted = json.loads((HERE / 'accepted-manifest.json').read_text(encoding='utf-8'))
    reviewed = json.loads((HERE / 'delivery/manifest.json').read_text(encoding='utf-8'))
    assert accepted['source_files'] == reviewed['source_files'], '接受源码与已评审交付不同'
    assert accepted['build_files'] == reviewed['build_files'], '接受构建与已评审交付不同'
    for group in ['source_files', 'protected'] + ([] if args.checkout else ['build_files']):
        for row in accepted[group]:
            assert hashlib.sha256((ROOT / row['path']).read_bytes()).hexdigest() == row['sha256'], '已接受版本漂移：' + row['path']
    pre = json.loads((HERE / 'closeout-01/pre-closeout.json').read_text(encoding='utf-8'))
    for name, digest in pre['original_evidence'].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, '原历史证据漂移：' + name
    final = json.loads((HERE / 'closeout-01/final-manifest.json').read_text(encoding='utf-8'))
    for row in final['files']:
        assert hashlib.sha256((ROOT / row['path']).read_bytes()).hexdigest() == row['sha256'], '接受收口材料漂移：' + row['path']
    assert record['original_git_six_executed'] is False and record['D22-01'] == 'medium/defer'
    assert git('branch', '--show-current').stdout.strip() == b'main', '分支不符'
    if args.worktree or args.staged:
        assert git('rev-parse', 'HEAD').stdout.decode().strip() == record['baseline_commit'], 'HEAD变化，先刷新交付'
        changed = names(git('ls-files', '--modified', '--others', '--exclude-standard', '-z').stdout)
        if args.staged: changed = sorted(set(changed) | set(names(git('diff', '--cached', '--name-only', '-z').stdout)))
        assert changed == paths, '实际改动/新增范围与清单不同'
    if args.worktree:
        assert not git('diff', '--cached', '--name-only', '-z').stdout, '索引已有暂存'
        index = Path(git('rev-parse', '--git-path', 'index').stdout.decode().strip())
        if not index.is_absolute(): index = ROOT / index
        assert hashlib.sha256(index.read_bytes()).hexdigest() == record['index_sha256_before'], '索引变化'
    if args.staged:
        assert names(git('diff', '--cached', '--name-only', '-z').stdout) == paths, '暂存路径与清单不同'
        for name in paths:
            # 二进制管道取得原始索引blob；不用PowerShell重定向，避免输出转码。
            blob = git('cat-file', 'blob', ':' + name).stdout
            assert blob == (ROOT / name).read_bytes(), '暂存blob与原始文件字节不同：' + name
        check = git('-c', 'core.whitespace=cr-at-eol', 'diff', '--cached', '--check', allowed=(0, 1, 2, 3))
        assert diagnostics(check.stdout) == record['whitespace']['diagnostics'], '暂存空白提示超出记录范围'
    if args.commit or args.checkout:
        assert git('rev-parse', 'HEAD^').stdout.decode().strip() == record['baseline_commit'], '提交父版本不是故事基线'
        assert names(git('diff-tree', '--no-commit-id', '--name-only', '-r', '-z', 'HEAD').stdout) == paths, '提交路径范围不符'
        for name in paths:
            assert git('cat-file', 'blob', 'HEAD:' + name).stdout == (ROOT / name).read_bytes(), '提交/检出原字节不符：' + name
        assert not git('status', '--porcelain', '-z').stdout, '提交或检出后工作区不干净'
        check = git('-c', 'core.whitespace=cr-at-eol', 'diff', '--check', 'HEAD^', 'HEAD', allowed=(0, 1, 2, 3))
        assert diagnostics(check.stdout) == record['whitespace']['diagnostics'], '提交空白提示范围不同'
    print(json.dumps(dict(result='passed', mode=next(n for n in ['worktree', 'staged', 'commit', 'checkout'] if getattr(args, n)),
        files=len(paths), bytes=total, reviewed_accepted_source_files=len(accepted['source_files']),
        preserved_historical_files=len(pre['original_evidence']), closeout_fingerprints_verified=len(final['files']),
        local_build_files_checked=0 if args.checkout else len(accepted['build_files']), build_files_in_commit=0,
        historical_whitespace_diagnostics=len(record['whitespace']['diagnostics']), git_write_actions_executed=False,
        original_git_six_executed=False, D22_01='medium/defer', experiment_a_settled=False), ensure_ascii=False, indent=2))


if __name__ == '__main__': main()

"""2.4 Git交付核对：只读主索引/提交，不暂存、提交、推送或启动应用。"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
CACHE_ROOT = 'evidence/reviews/2.4/round-01/empty-npm-config/cache/'
META = 'evidence/acceptance/2.4/git-delivery-checks.json'
EXPECTED_HEAD = '4c299d5c5f1a3f4710e2971e3ed19a4945df6ece'


def git(*args, allowed=(0,), input=None, preserve=True, env=None):
    command = ['git', '-c', 'core.quotepath=false']
    if preserve: command += ['-c', 'core.autocrlf=false']
    task_env = os.environ.copy()
    task_env['GIT_OPTIONAL_LOCKS'] = '0'
    if env: task_env.update(env)
    result = subprocess.run(command + list(args), cwd=ROOT, env=task_env, input=input, capture_output=True)
    if result.returncode not in allowed:
        raise RuntimeError('Git检查失败：' + ' '.join(args) + '\n' + result.stderr.decode('utf-8', errors='replace'))
    return result


def names(raw):
    return sorted(set(p for p in raw.decode('utf-8').split('\0') if p))


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def oid(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def read(name):
    return json.loads((ROOT / name).read_text(encoding='utf-8'))


def safe_path(name):
    path = Path(name)
    assert not path.is_absolute() and '..' not in path.parts and '\\' not in name and name.strip() == name
    assert not any(p in name.split('/') for p in ['.git', '.analysis', '__pycache__', 'node_modules', '.venv', 'dist', 'instance', 'cache', '.pytest_cache'])
    assert path.suffix.lower() not in ['.sqlite3', '.sqlite', '.db', '.bak', '.zip', '.pyc', '.pyo', '.pem', '.key', '.pfx']
    assert path.name not in ['.env', 'private-login.json', 'config.user.toml'] and not path.name.startswith('.env.')
    assert name.startswith(('backend/', 'frontend/', 'scripts/', 'evidence/acceptance/2.4/', 'evidence/reviews/2.4/', 'evidence/sprints/sprint-2/usage-loop-')) or name in {
        'README.md', 'decision-log.md', 'evidence/metrics.csv', 'evidence/issues.csv',
        'evidence/sprints/sprint-2/progress.md',
        '_bmad-output/implementation-artifacts/deferred-work.md',
        '_bmad-output/implementation-artifacts/spec-2-4-end-own-registration.md',
        '_bmad-output/implementation-artifacts/sprint-plan.md',
        '_bmad-output/implementation-artifacts/sprint-status.yaml',
        '_bmad-output/implementation-artifacts/epic-2-context.md'}, '未审定交付路径：' + name
    file = ROOT / name
    assert file.is_file() and not file.is_symlink() and file.resolve().is_relative_to(ROOT)


def diagnostics(raw):
    result = []
    for line in raw.decode('utf-8', errors='strict').splitlines():
        match = re.match(r'^(.+?):(\d+): (trailing whitespace\.|space before tab in indent\.|new blank line at EOF\.)$', line)
        if match:
            result.append(dict(path=match[1], line=int(match[2]), message=match[3]))
        elif re.match(r'^.+?:\d+: ', line):
            raise AssertionError('未知空白诊断，不默许：' + line)
    return sorted(result, key=lambda x: (x['path'], x['line'], x['message']))


def accepted(checkout=False):
    accepted = read('evidence/acceptance/2.4/accepted-manifest.json')
    repaired = read('evidence/acceptance/2.4/repair-01/delivery/manifest.json')
    reviewed = read('evidence/reviews/2.4/round-02/final-state.json')
    for group in ['source_files', 'build_files', 'protected']:
        assert accepted[group] == repaired[group], '接受版本不同于修复交付：' + group
        assert {r['path'] for r in reviewed['checks'][group]} == {r['path'] for r in accepted[group]}
        assert all(r['matches'] for r in reviewed['checks'][group])
        if checkout and group == 'build_files': continue
        for row in accepted[group]:
            assert digest((ROOT / row['path']).read_bytes()) == row['sha256'], '已接受字节漂移：' + row['path']
    for name, expected in repaired['patches'].items():
        assert digest((HERE / 'repair-01/delivery' / name).read_bytes()) == expected
    pre = read('evidence/acceptance/2.4/closeout-01/preflight.json')
    for name, expected in pre['preserved_evidence'].items():
        if checkout and name.startswith(CACHE_ROOT): continue
        assert digest((ROOT / name).read_bytes()) == expected, '冻结历史证据漂移：' + name
    # 接受后分批反馈更新了当前文档；按真实先后叠加，旧manifest保持历史快照。
    current = {}
    for name in ['evidence/acceptance/2.4/closeout-01/final-manifest.json',
                 'evidence/sprints/sprint-2/usage-loop-2.4-feedback-01/manifest.json',
                 'evidence/sprints/sprint-2/usage-loop-2.4-feedback-02/manifest.json']:
        for row in read(name)['files']: current[row['path']] = row['sha256']
    for name, expected in current.items():
        assert digest((ROOT / name).read_bytes()) == expected, '当前收口文档漂移：' + name
    checkpoint = read('evidence/sprints/sprint-2/usage-loop-checkpoint-2.4.json')
    assert checkpoint['status'] == 'completed' and checkpoint['pending'] == []
    assert checkpoint['effects_confirmed']['R3']['user_report'] == '差不多，能够接受'
    decision = read('evidence/acceptance/2.4/acceptance-decision.json')
    assert decision['status'] == 'done' and decision['accepted_points'] == 94
    status = (ROOT / '_bmad-output/implementation-artifacts/sprint-status.yaml').read_text(encoding='utf-8')
    assert '2-4-确认结束本人登记并保留原记录: done' in status
    assert '2-5-更新本人计划并按规则说明延期: backlog' in status
    assert status.count('    status: in-progress') == 3
    return dict(source_files=len(accepted['source_files']), build_files=0 if checkout else len(accepted['build_files']),
        protected=len(accepted['protected']), historical_files=len(pre['preserved_evidence']) - (sum(n.startswith(CACHE_ROOT) for n in pre['preserved_evidence']) if checkout else 0),
        current_closeout_fingerprints=len(current))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    for mode in ['worktree', 'staged', 'commit', 'checkout']: modes.add_argument('--' + mode, action='store_true')
    args = parser.parse_args()
    record = read(META)
    paths = (HERE / 'commit-paths.txt').read_text(encoding='utf-8').splitlines()
    assert paths == sorted(set(paths)) and len(paths) == record['statistics']['file_count']
    expected = {row['path']: row for row in record['fingerprints']}
    assert set(paths) == set(expected) | set(record['self_hash_exclusion'])
    assert record['self_hash_exclusion'] == [META]
    excluded = {row['path'] for row in record['excluded']}
    assert len(excluded) == 4 and all(n.startswith(CACHE_ROOT) for n in excluded)
    for name in paths:
        safe_path(name)
        raw = (ROOT / name).read_bytes()
        if name in expected:
            row = expected[name]
            assert len(raw) == row['size'] and digest(raw) == row['sha256'] and oid(raw) == row['raw_git_oid'], '交付字节漂移：' + name
    total = sum((ROOT / name).stat().st_size for name in paths)
    largest = max(paths, key=lambda name: ((ROOT / name).stat().st_size, name))
    assert total == record['statistics']['total_bytes']
    assert largest == record['statistics']['largest_file_path'] and (ROOT / largest).stat().st_size == record['statistics']['largest_file_bytes']
    assert git('rev-parse', '--show-object-format').stdout.strip() == b'sha1'
    version_counts = accepted(checkout=args.checkout)
    assert record['original_git_six_executed'] is False and record['D22-01'] == 'medium/defer'
    assert git('branch', '--show-current').stdout.strip() == b'main'
    if args.worktree or args.staged:
        assert git('rev-parse', 'HEAD').stdout.decode().strip() == record['baseline_commit'] == EXPECTED_HEAD
        changed = set(names(git('ls-files', '--modified', '--others', '--exclude-standard', '-z').stdout))
        changed |= set(names(git('diff', '--cached', '--name-only', '-z').stdout))
        assert changed - excluded == set(paths), '实际变动与清单不同，禁止扩大交付范围'
        assert not changed - set(paths) - excluded
    if args.worktree:
        assert not git('diff', '--cached', '--name-only', '-z').stdout, '已有暂存，先停下核对'
        index = Path(git('rev-parse', '--git-path', 'index').stdout.decode().strip())
        if not index.is_absolute(): index = ROOT / index
        assert digest(index.read_bytes()) == record['index_sha256_before']
    if args.staged:
        assert names(git('diff', '--cached', '--name-only', '-z').stdout) == paths
        for name in paths:
            assert git('cat-file', 'blob', ':' + name).stdout == (ROOT / name).read_bytes(), '索引blob不是原字节：' + name
        result = git('-c', 'core.whitespace=cr-at-eol', 'diff', '--cached', '--check', allowed=(0, 1, 2, 3))
        assert diagnostics(result.stdout) == record['whitespace']['diagnostics'], '空白诊断超出准确范围'
    if args.commit or args.checkout:
        assert git('rev-parse', 'HEAD^').stdout.decode().strip() == EXPECTED_HEAD
        assert names(git('diff-tree', '--no-commit-id', '--name-only', '-r', '-z', 'HEAD').stdout) == paths
        for name in paths:
            assert git('cat-file', 'blob', 'HEAD:' + name).stdout == (ROOT / name).read_bytes(), '提交blob不是原字节：' + name
        dirty = set(names(git('ls-files', '--modified', '--others', '--exclude-standard', '-z').stdout))
        assert dirty <= (set() if args.checkout else excluded), '提交/检出后出现额外变动'
        assert not git('diff', '--cached', '--name-only', '-z').stdout
        result = git('-c', 'core.whitespace=cr-at-eol', 'diff', '--check', 'HEAD^', 'HEAD', allowed=(0, 1, 2, 3))
        assert diagnostics(result.stdout) == record['whitespace']['diagnostics']
    print(json.dumps(dict(result='passed', mode=next(m for m in ['worktree', 'staged', 'commit', 'checkout'] if getattr(args, m)),
        files=len(paths), bytes=total, version_counts=version_counts,
        original_git_six_executed=False, D22_01='medium/defer', experiment_a_settled=False,
        git_stage_commit_push_executed_by_verifier=False,
        historical_whitespace_diagnostics=len(record['whitespace']['diagnostics']),
        cache_excluded=sorted(excluded), build_files_in_commit=0), ensure_ascii=False, indent=2))


if __name__ == '__main__': main()

"""2.5交付只读校验：工作区、已暂存blob或已提交blob；不暂存/提交/推送。"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
EXPECTED_HEAD = 'a0b9dfd65b29c27b0bc6f30f90e53d8ab1331c0a'
META = 'evidence/acceptance/2.5/git-delivery-checks.json'
CACHE_ROOT = 'evidence/reviews/2.4/round-01/empty-npm-config/cache/'
SCOPE_DOCUMENTS = {
    'README.md', 'decision-log.md', 'evidence/issues.csv', 'evidence/metrics.csv',
    'evidence/sprints/sprint-2/progress.md',
    '_bmad-output/implementation-artifacts/deferred-work.md',
    '_bmad-output/implementation-artifacts/epic-2-context.md',
    '_bmad-output/implementation-artifacts/sprint-status.yaml',
    '_bmad-output/implementation-artifacts/spec-2-5-update-own-plan.md',
}


def git(*args, allowed=(0,), input=None, preserve=True, env=None):
    command = ['git', '-c', 'core.quotepath=false']
    if preserve:
        command += ['-c', 'core.autocrlf=false']
    task_env = dict(os.environ, GIT_OPTIONAL_LOCKS='0')
    if env:
        task_env.update(env)
    result = subprocess.run(command + list(args), cwd=ROOT, env=task_env,
                            input=input, capture_output=True)
    if result.returncode not in allowed:
        raise RuntimeError('Git只读检查失败：' + ' '.join(args) + '\n' + result.stderr.decode('utf-8', errors='replace'))
    return result


def names(raw):
    return sorted(set(p for p in raw.decode('utf-8').split('\0') if p))


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def oid(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode('ascii') + b'\0' + raw).hexdigest()


def read(name):
    return json.loads((ROOT / name).read_text(encoding='utf-8'))


def safe_path(name):
    path = Path(name)
    assert name and not path.is_absolute() and name.strip() == name
    assert '\\' not in name and '..' not in path.parts and '\n' not in name and '\r' not in name
    assert not any(part.lower() in {
        '.git', '.analysis', 'instance', 'dist', 'cache', '.cache', 'node_modules',
        '__pycache__', '.venv', '.pytest_cache', 'backup', 'backups',
    } for part in path.parts), '禁止交付目录：' + name
    assert path.suffix.lower() not in {'.sqlite3', '.sqlite', '.db', '.bak', '.zip', '.pyc', '.pyo', '.pem', '.key', '.pfx'}
    assert not path.name.startswith(('.env', 'private-')) and path.name != 'config.user.toml'
    allowed_source = {r['path'] for r in read('evidence/acceptance/2.5/repair-01/delivery/manifest.json')['source_changes']}
    assert name in SCOPE_DOCUMENTS | allowed_source or name.startswith(('evidence/acceptance/2.5/', 'evidence/reviews/2.5/')), '未审定路径：' + name
    target = ROOT / name
    assert target.is_file() and not target.is_symlink() and target.resolve().is_relative_to(ROOT)
    if target.suffix == '.npmrc':
        assert target.stat().st_size == 0 and '/empty-npm-config/' in name, '非空测试配置不自动交付'


def diagnostics(raw):
    found = []
    for line in raw.decode('utf-8').splitlines():
        match = re.match(r'^(.+?):(\d+): (trailing whitespace\.|space before tab in indent\.|new blank line at EOF\.)$', line)
        if match:
            found.append(dict(path=match[1], line=int(match[2]), message=match[3]))
        elif re.match(r'^.+?:\d+: ', line):
            raise AssertionError('未知空白诊断：' + line)
    return sorted(found, key=lambda row: (row['path'], row['line'], row['message']))


def accepted():
    accepted_manifest = read('evidence/acceptance/2.5/accepted-manifest.json')
    repair = read('evidence/acceptance/2.5/repair-01/delivery/manifest.json')
    reviewed = read('evidence/reviews/2.5/round-02/final-audit.json')
    for group in ['source_files', 'build_files', 'protected']:
        assert accepted_manifest[group] == repair[group]
        assert reviewed['checks'][group]['count'] == len(repair[group])
        assert reviewed['checks'][group]['mismatches'] == []
        for row in repair[group]:
            assert digest((ROOT / row['path']).read_bytes()) == row['sha256'], '已接受字节漂移：' + row['path']
    for folder in ['evidence/acceptance/2.5/delivery/', 'evidence/acceptance/2.5/repair-01/delivery/']:
        for name, expected in read(folder + 'manifest.json')['patches'].items():
            assert digest((ROOT / folder / name).read_bytes()) == expected
    historical = {}
    for entry in ['evidence/acceptance/2.5/delivery/evidence-manifest.json',
                  'evidence/acceptance/2.5/repair-01/delivery/evidence-manifest.json',
                  'evidence/reviews/2.5/round-02/review-manifest.json',
                  'evidence/acceptance/2.5/manual-session-01/session-manifest.json',
                  'evidence/acceptance/2.5/closeout-01/manifest.json']:
        value = read(entry)
        for row in value if isinstance(value, list) else value['files']:
            expected = row['sha256']
            assert row['path'] not in historical or historical[row['path']] == expected
            historical[row['path']] = expected
    for source in [read('evidence/acceptance/2.5/repair-01/preflight.json')['protected_evidence'],
                   read('evidence/reviews/2.5/round-02/final-audit.json')['review_round1_current_hashes']]:
        for name, expected in source.items():
            assert name not in historical or historical[name] == expected
            historical[name] = expected
    for name, expected in historical.items():
        assert digest((ROOT / name).read_bytes()) == expected, '历史证据漂移：' + name
    closeout = read('evidence/acceptance/2.5/closeout-01/final-audit.json')
    for row in closeout['documents']:
        assert digest((ROOT / row['path']).read_bytes()) == row['sha256'], '接受收口文档漂移：' + row['path']
    resolution = read('evidence/reviews/2.5/round-02/finding-resolution.json')
    assert resolution['verdict'] == 'recheck_passed' and not resolution['new_product_findings']
    assert any(r['id'] == 'R25-01' and r['status'] == 'closed' for r in resolution['resolutions'])
    assert any(r['id'] == 'D22-01' and r['status'] == 'deferred-open' for r in resolution['resolutions'])
    decision = read('evidence/acceptance/2.5/acceptance-decision.json')
    assert decision['status'] == 'done' and decision['decision_id'] == 'D-205'
    assert (decision['accepted_story_count'], decision['accepted_points']) == (14, 102)
    assert decision['experiment_a']['settled'] is False
    spec = (ROOT / '_bmad-output/implementation-artifacts/spec-2-5-update-own-plan.md').read_text(encoding='utf-8')
    assert re.search(r'^status: done$', spec, re.M)
    status = (ROOT / '_bmad-output/implementation-artifacts/sprint-status.yaml').read_text(encoding='utf-8')
    assert '2-5-更新本人计划并按规则说明延期: done' in status
    assert '2-6-修正原服务器名称或识别说明并保留登记关联: backlog' in status
    assert status.count('    status: in-progress') == 3
    return dict(source_files=len(repair['source_files']), build_files=len(repair['build_files']),
                protected=len(repair['protected']), historical_unique_files=len(historical),
                closeout_documents=len(closeout['documents']))


def compare_blobs(paths, mapping):
    # --batch原始二进制输出；不经PowerShell文本重定向，不应用clean/smudge。
    output = git('cat-file', '--batch', input=('\n'.join(mapping[p] for p in paths) + '\n').encode('ascii')).stdout
    offset = 0
    for name in paths:
        end = output.index(b'\n', offset)
        object_id, kind, length = output[offset:end].decode('ascii').split()
        assert object_id == mapping[name] and kind == 'blob'
        size = int(length)
        value = output[end + 1:end + 1 + size]
        assert value == (ROOT / name).read_bytes(), 'blob不等于工作区封存原字节：' + name
        offset = end + 1 + size
        assert output[offset:offset + 1] == b'\n'
        offset += 1
    assert offset == len(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    for mode in ['worktree', 'staged', 'commit']:
        group.add_argument('--' + mode, action='store_true')
    args = parser.parse_args()
    record = read(META)
    paths = (HERE / 'commit-paths.txt').read_text(encoding='utf-8').splitlines()
    assert paths == sorted(set(paths)) and len(paths) == record['statistics']['file_count']
    expected = {row['path']: row for row in record['fingerprints']}
    assert record['self_hash_exclusion'] == [META]
    assert set(paths) == set(expected) | {META}
    excluded = {row['path'] for row in record['excluded']}
    assert len(excluded) == 4 and all(name.startswith(CACHE_ROOT) for name in excluded)
    for name in paths:
        safe_path(name)
        raw = (ROOT / name).read_bytes()
        if name in expected:
            row = expected[name]
            assert (len(raw), digest(raw), oid(raw)) == (row['size'], row['sha256'], row['raw_git_oid']), '交付字节漂移：' + name
    sizes = {name: (ROOT / name).stat().st_size for name in paths}
    largest = max(paths, key=lambda name: (sizes[name], name))
    assert record['statistics'] == dict(file_count=len(paths), total_bytes=sum(sizes.values()),
                                      largest_file_path=largest, largest_file_bytes=sizes[largest])
    assert git('rev-parse', '--show-object-format').stdout.strip() == b'sha1'
    assert git('branch', '--show-current').stdout.strip() == b'main'
    version = accepted()
    assert version == record['version_counts']
    assert record['original_git_six_executed'] is False and record['D22-01'] == 'medium/defer/open'
    assert not record['experiment_a_settled'] and not record['git_stage_commit_push_executed']
    changed = set(names(git('ls-files', '--modified', '--others', '--exclude-standard', '-z').stdout))
    staged = names(git('diff', '--cached', '--name-only', '-z').stdout)
    changed |= set(staged)
    if args.worktree or args.staged:
        assert git('rev-parse', 'HEAD').stdout.decode().strip() == EXPECTED_HEAD == record['baseline_commit']
        assert changed - excluded == set(paths), '实际变动与精确清单不一致，停止'
    if args.worktree:
        assert not staged, '已经有暂存内容，停止'
        assert digest((ROOT / '.git/index').read_bytes()) == record['index_sha256_before']
    if args.staged:
        assert staged == paths, '暂存路径不等于交付清单'
        mapping = {}
        for entry in git('ls-files', '--stage', '-z').stdout.decode('utf-8').split('\0'):
            if not entry:
                continue
            metadata, name = entry.split('\t', 1)
            mode, object_id, stage = metadata.split()
            if name in paths:
                assert mode == '100644' and stage == '0', '索引模式/冲突异常：' + name
                mapping[name] = object_id
        assert set(mapping) == set(paths)
        compare_blobs(paths, mapping)
        result = git('-c', 'core.whitespace=cr-at-eol', 'diff', '--cached', '--check', allowed=(0, 1, 2, 3))
        assert diagnostics(result.stdout) == record['whitespace']['diagnostics'], '空白诊断不等于封存的准确范围'
    if args.commit:
        parents = git('rev-list', '--parents', '-n', '1', 'HEAD').stdout.decode().split()
        assert len(parents) == 2 and parents[1] == EXPECTED_HEAD, '提交父版本不等于交付基线'
        assert names(git('diff-tree', '--no-commit-id', '--name-only', '-r', '-z', 'HEAD').stdout) == paths
        mapping = {}
        for entry in git('ls-tree', '-r', '-z', 'HEAD').stdout.decode('utf-8').split('\0'):
            if not entry:
                continue
            metadata, name = entry.split('\t', 1)
            mode, kind, object_id = metadata.split()
            if name in paths:
                assert mode == '100644' and kind == 'blob'
                mapping[name] = object_id
        assert set(mapping) == set(paths)
        compare_blobs(paths, mapping)
        assert changed <= excluded and not staged, '提交后有其他变动或暂存'
        result = git('-c', 'core.whitespace=cr-at-eol', 'diff', '--check', 'HEAD^', 'HEAD', allowed=(0, 1, 2, 3))
        assert diagnostics(result.stdout) == record['whitespace']['diagnostics']
    print(json.dumps(dict(result='passed', mode=next(m for m in ['worktree', 'staged', 'commit'] if getattr(args, m)),
                          files=len(paths), bytes=sum(sizes.values()), version_counts=version,
                          original_git_six_executed=False, D22_01='medium/defer/open',
                          experiment_a_settled=False, git_stage_commit_push_executed_by_verifier=False,
                          historical_whitespace_diagnostics=len(record['whitespace']['diagnostics']),
                          cache_files_excluded=len(excluded), build_files_in_commit=0), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

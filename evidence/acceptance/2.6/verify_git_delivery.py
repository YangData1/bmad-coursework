"""故事2.6 Git交付只读核对：工作区/暂存blob/提交blob；不执行暂存、提交或推送。"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
BASELINE = '4770e726599a96be39b43f61b5913d10b08fc8db'
META = 'evidence/acceptance/2.6/git-delivery-checks.json'
DOCUMENTS = {
    'README.md', 'decision-log.md', 'evidence/issues.csv', 'evidence/metrics.csv',
    'evidence/sprints/sprint-2/progress.md',
    '_bmad-output/implementation-artifacts/deferred-work.md',
    '_bmad-output/implementation-artifacts/sprint-plan.md',
    '_bmad-output/implementation-artifacts/sprint-status.yaml',
    '_bmad-output/implementation-artifacts/spec-2-6-correct-server-details.md',
}
CACHE_PREFIXES = (
    'evidence/reviews/2.4/round-01/empty-npm-config/cache/',
    'evidence/reviews/2.6/round-01/empty-npm-config/cache/',
    'evidence/reviews/2.6/round-02/empty-npm-config/cache/',
)


def git(*args, input=None, allowed=(0,), preserve=True, env=None):
    options = ['git', '-c', 'core.quotepath=false', '-c', 'color.ui=false']
    if preserve:
        options += ['-c', 'core.autocrlf=false', '-c', 'core.eol=lf']
    environment = dict(os.environ, GIT_OPTIONAL_LOCKS='0')
    environment.update(env or {})
    result = subprocess.run(options + list(args), cwd=ROOT, env=environment,
                            input=input, capture_output=True)
    if result.returncode not in allowed:
        raise RuntimeError('Git检查失败：' + ' '.join(args) + '\n' + result.stderr.decode('utf-8', errors='replace'))
    return result


def read(name):
    return json.loads((ROOT / name).read_text(encoding='utf-8'))


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def blob_oid(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode('ascii') + b'\0' + raw).hexdigest()


def paths_from(raw):
    return sorted(set(p for p in raw.decode('utf-8').split('\0') if p))


def check_path(name, sources):
    p = Path(name)
    assert name and not p.is_absolute() and name == name.strip()
    assert '\\' not in name and '..' not in p.parts and '\n' not in name and '\r' not in name
    assert not any(part.lower() in {
        '.git', '.analysis', 'instance', 'dist', 'cache', '.cache', 'node_modules',
        '__pycache__', '.venv', '.pytest_cache', 'backup', 'backups',
    } for part in p.parts), '禁止交付目录：' + name
    assert p.suffix.lower() not in {'.db', '.sqlite', '.sqlite3', '.bak', '.zip', '.pyc', '.pyo', '.pem', '.key', '.pfx'}
    assert not p.name.startswith(('.env', 'private-')) and p.name != 'config.user.toml'
    assert name in DOCUMENTS | sources or name.startswith(('evidence/acceptance/2.6/', 'evidence/reviews/2.6/')), name
    target = ROOT / name
    assert target.is_file() and not target.is_symlink() and target.resolve().is_relative_to(ROOT)
    if p.suffix == '.npmrc':
        assert target.stat().st_size == 0 and '/empty-npm-config/' in name


def diagnostics(output):
    rows = []
    for line in output.decode('utf-8').splitlines():
        match = re.match(r'^(.+?):(\d+): (trailing whitespace\.|space before tab in indent\.|new blank line at EOF\.)$', line)
        if match:
            rows.append(dict(path=match[1], line=int(match[2]), message=match[3]))
        elif re.match(r'^.+?:\d+: ', line):
            raise AssertionError('未知空白诊断：' + line)
    return sorted(rows, key=lambda row: (row['path'], row['line'], row['message']))


def accepted_version():
    accepted = read('evidence/acceptance/2.6/accepted-manifest.json')
    repair = read('evidence/acceptance/2.6/repair-01/delivery/manifest.json')
    closeout = read('evidence/acceptance/2.6/closeout-01/preflight.json')
    assert accepted['source_files'] == repair['source_files']
    assert accepted['build_files'] == repair['build_files']
    def verify(value):
        if isinstance(value, dict):
            if all(k in value for k in ('path', 'size', 'sha256')):
                p = ROOT / value['path']
                assert p.stat().st_size == value['size'] and sha(p.read_bytes()) == value['sha256'], value['path']
            else:
                for entry in value.values():
                    verify(entry)
        elif isinstance(value, list):
            for entry in value:
                verify(entry)
    verify(accepted)
    verify(read('evidence/acceptance/2.6/closeout-01/manifest.json'))
    for group in ['immutable_evidence', 'protected']:
        for name, expected in closeout[group].items():
            assert sha((ROOT / name).read_bytes()) == expected, '原件漂移：' + name
    for entry in read('evidence/reviews/2.6/round-02/frontend-command.json')['source_fingerprints'].items():
        assert sha((ROOT / entry[0]).read_bytes()) == entry[1], entry[0]
    resolution = read('evidence/reviews/2.6/round-02/finding-resolution.json')
    assert resolution['conclusion'] == 'passed' and not resolution['new_product_findings']
    assert resolution['product_findings'][0]['id'] == 'R26-01' and resolution['product_findings'][0]['status'] == 'closed'
    assert resolution['observations'][0]['status'] == 'open/root-cause-unknown'
    decision = read('evidence/acceptance/2.6/acceptance-decision.json')
    assert decision['status'] == 'done' and decision['decision_id'] == 'D-208'
    assert (decision['accepted_story_count'], decision['accepted_points']) == (15, 107)
    assert not decision['experiment_a']['settled'] and not decision['retained_debt']['git_original_six_executed']
    spec = (ROOT / '_bmad-output/implementation-artifacts/spec-2-6-correct-server-details.md').read_text(encoding='utf-8')
    assert re.search(r'^status: done$', spec, re.M)
    approval = read('evidence/acceptance/2.6/spec-approval.json')
    frozen = re.search(r'<frozen-after-approval[\s\S]*?</frozen-after-approval>', spec).group()
    assert sha(frozen.encode('utf-8')) == approval['frozen_block_sha256']
    status = (ROOT / '_bmad-output/implementation-artifacts/sprint-status.yaml').read_text(encoding='utf-8')
    assert '2-6-修正原服务器名称或识别说明并保留登记关联: done' in status
    assert '2-7-停用服务器清单项并统一管理关闭未结束登记: backlog' in status
    return dict(source_files=len(accepted['source_files']), build_files=len(accepted['build_files']),
                immutable_evidence=len(closeout['immutable_evidence']), protected=len(closeout['protected']))


def compare_blobs(paths, mapping):
    raw = git('cat-file', '--batch', input=('\n'.join(mapping[p] for p in paths) + '\n').encode('ascii')).stdout
    cursor = 0
    for name in paths:
        end = raw.index(b'\n', cursor)
        oid, kind, size = raw[cursor:end].decode('ascii').split()
        assert oid == mapping[name] and kind == 'blob'
        size = int(size)
        value = raw[end + 1:end + 1 + size]
        assert value == (ROOT / name).read_bytes(), 'blob与工作区原字节不同：' + name
        cursor = end + 1 + size
        assert raw[cursor:cursor + 1] == b'\n'
        cursor += 1
    assert cursor == len(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    for mode in ['worktree', 'staged', 'commit']:
        group.add_argument('--' + mode, action='store_true')
    args = parser.parse_args()
    meta = read(META)
    paths = (HERE / 'commit-paths.txt').read_text(encoding='utf-8').splitlines()
    assert paths == sorted(set(paths))
    sources = {p for p in read('evidence/acceptance/2.6/repair-01/delivery/manifest.json')['repair_increment_paths'] if p.startswith(('frontend/', 'backend/', 'scripts/'))}
    sources |= {v['path'] for v in read('evidence/acceptance/2.6/repair-01/delivery/manifest.json')['changes'] if v['path'].startswith(('frontend/', 'backend/', 'scripts/'))}
    expected = {v['path']: v for v in meta['fingerprints']}
    assert meta['self_hash_exclusion'] == [META] and set(paths) == set(expected) | {META}
    for name in paths:
        check_path(name, sources)
        raw = (ROOT / name).read_bytes()
        if name in expected:
            v = expected[name]
            assert (len(raw), sha(raw), blob_oid(raw)) == (v['size'], v['sha256'], v['raw_git_oid']), '交付字节改变：' + name
    sizes = {p: (ROOT / p).stat().st_size for p in paths}
    largest = max(paths, key=lambda p: (sizes[p], p))
    assert meta['statistics'] == dict(file_count=len(paths), total_bytes=sum(sizes.values()), largest_file_path=largest, largest_file_bytes=sizes[largest])
    assert git('rev-parse', '--show-object-format').stdout.strip() == b'sha1'
    assert git('branch', '--show-current').stdout.strip() == b'main'
    version = accepted_version()
    assert version == meta['version_counts']
    excluded = {v['path'] for v in meta['excluded']}
    assert all(any(p.startswith(prefix) for prefix in CACHE_PREFIXES) for p in excluded)
    changed = set(paths_from(git('ls-files', '--modified', '--others', '--exclude-standard', '-z').stdout))
    staged = paths_from(git('diff', '--cached', '--name-only', '-z').stdout)
    changed |= set(staged)
    if args.worktree or args.staged:
        assert git('rev-parse', 'HEAD').stdout.decode().strip() == BASELINE == meta['baseline_commit']
        assert changed - excluded == set(paths), '实际变动与交付清单不符'
    if args.worktree:
        assert not staged, '已存在暂存，停止'
        index = Path(git('rev-parse', '--git-path', 'index').stdout.decode().strip())
        index = index if index.is_absolute() else ROOT / index
        assert sha(index.read_bytes()) == meta['index_sha256_before']
    else:
        if args.staged:
            assert staged == paths, '暂存路径不等于交付清单'
            mapping = {}
            for line in git('ls-files', '--stage', '-z').stdout.decode('utf-8').split('\0'):
                if line:
                    fields, name = line.split('\t', 1)
                    if name in paths:
                        mode, oid, stage = fields.split()
                        assert mode == '100644' and stage == '0'
                        mapping[name] = oid
            check = git('-c', 'core.whitespace=cr-at-eol', 'diff', '--cached', '--check', allowed=(0, 1, 2, 3))
        else:
            parents = git('rev-list', '--parents', '-n', '1', 'HEAD').stdout.decode().split()
            assert len(parents) == 2 and parents[1] == BASELINE, '提交父版本不等于基线'
            assert paths_from(git('diff-tree', '--no-commit-id', '--name-only', '-r', '-z', 'HEAD').stdout) == paths
            mapping = {}
            for line in git('ls-tree', '-r', '-z', 'HEAD').stdout.decode('utf-8').split('\0'):
                if line:
                    fields, name = line.split('\t', 1)
                    if name in paths:
                        mode, kind, oid = fields.split()
                        assert mode == '100644' and kind == 'blob'
                        mapping[name] = oid
            assert changed <= excluded and not staged, '提交后出现清单外变动或暂存'
            check = git('-c', 'core.whitespace=cr-at-eol', 'diff', '--check', 'HEAD^', 'HEAD', allowed=(0, 1, 2, 3))
        assert set(mapping) == set(paths)
        compare_blobs(paths, mapping)
        assert diagnostics(check.stdout) == meta['whitespace']['diagnostics'], '空白提示超出或不等于记录范围'
    print(json.dumps(dict(result='passed', mode=next(mode for mode in ['worktree', 'staged', 'commit'] if getattr(args, mode)),
                          files=len(paths), bytes=sum(sizes.values()), version_counts=version,
                          whitespace_diagnostics=len(meta['whitespace']['diagnostics']), excluded_cache_files=len(excluded),
                          build_files_in_commit=0, git_stage_commit_push_executed_by_verifier=False,
                          original_git_six_executed=False, D22_01='medium/defer/open', O26_01='open/root-cause-unknown',
                          experiment_a_settled=False), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

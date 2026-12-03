"""故事2.7 Git交付只读核对；不暂存、提交、推送或写入Git对象。"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
PREFIX = 'evidence/acceptance/2.7/'
META = PREFIX + 'git-delivery-checks.json'
BASELINE = '80c13074600b38b2690c4da6ff2bd328489bafb0'
RAW_LOG = PREFIX + 'backend-target-01.log'
CACHE_PREFIXES = (
    'evidence/reviews/2.4/round-01/empty-npm-config/cache/',
    'evidence/reviews/2.6/round-01/empty-npm-config/cache/',
    'evidence/reviews/2.6/round-02/empty-npm-config/cache/',
)
DOCUMENTS = {
    'README.md', 'decision-log.md', 'evidence/metrics.csv',
    'evidence/sprints/sprint-2/progress.md',
    '_bmad-output/implementation-artifacts/epic-2-context.md',
    '_bmad-output/implementation-artifacts/sprint-status.yaml',
    '_bmad-output/implementation-artifacts/spec-2-7-disable-server.md',
}


def git(*args, input=None, allowed=(0,), preserve=True, env=None):
    options = ['git', '-c', 'core.quotepath=false', '-c', 'color.ui=false']
    if preserve:
        options += ['-c', 'core.autocrlf=false', '-c', 'core.eol=lf']
    environment = dict(os.environ, GIT_OPTIONAL_LOCKS='0')
    environment.update(env or {})
    result = subprocess.run(options + list(args), cwd=ROOT, env=environment,
                            input=input, capture_output=True)
    if result.returncode not in allowed:
        raise RuntimeError('Git只读检查失败：' + ' '.join(args) + '\n' +
                           result.stderr.decode('utf-8', errors='replace'))
    return result


def read(name):
    return json.loads((ROOT / name).read_text(encoding='utf-8'))


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def blob_oid(raw):
    return hashlib.sha1(b'blob ' + str(len(raw)).encode('ascii') + b'\0' + raw).hexdigest()


def paths_from(raw):
    return sorted(p for p in raw.decode('utf-8').split('\0') if p)


def check_path(name, sources):
    path = Path(name)
    assert name and not path.is_absolute() and name == name.strip()
    assert '\\' not in name and '..' not in path.parts and '\n' not in name and '\r' not in name
    assert name != RAW_LOG, '原散列日志仅本机保留'
    assert not any(part.lower() in {
        '.git', '.analysis', 'instance', 'dist', 'cache', '.cache', 'node_modules',
        '__pycache__', '.venv', '.pytest_cache', 'backup', 'backups',
    } for part in path.parts), name
    assert path.suffix.lower() not in {
        '.db', '.sqlite', '.sqlite3', '.bak', '.zip', '.pyc', '.pyo', '.pem', '.key', '.pfx',
    }, name
    assert not path.name.startswith(('.env', 'private-')) and path.name != 'config.user.toml'
    assert name in DOCUMENTS | sources or name.startswith((PREFIX, 'evidence/reviews/2.7/')), name
    target = ROOT / name
    assert target.is_file() and not target.is_symlink() and target.resolve().is_relative_to(ROOT)
    if path.suffix == '.npmrc':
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


def worktree_whitespace(paths):
    tracked = set(paths_from(git('ls-files', '-z').stdout))
    rows = diagnostics(git('-c', 'core.whitespace=cr-at-eol', 'diff', '--no-renames',
                           '--check', BASELINE, allowed=(0, 1, 2, 3)).stdout)
    for name in paths:
        if name not in tracked:
            result = git('-c', 'core.whitespace=cr-at-eol', 'diff', '--no-index',
                         '--check', '--', '/dev/null', name, allowed=(0, 1, 2, 3))
            rows.extend(diagnostics(result.stdout))
    return sorted(rows, key=lambda row: (row['path'], row['line'], row['message']))


def accepted_version():
    delivery = read(PREFIX + 'delivery/manifest.json')
    verified = {}
    def verify_entries(label, entries, prefix=''):
        for value in entries:
            name = prefix + value['path']
            raw = (ROOT / name).read_bytes()
            assert len(raw) == value['size'] and sha(raw) == value['sha256'], name
        verified[label] = len(entries)
    verify_entries('source', delivery['source_files'])
    verify_entries('local_build_not_delivered', delivery['build_files'])
    def verify(value):
        if isinstance(value, dict):
            if all(k in value for k in ('path', 'size', 'sha256')):
                verify_entries('_entry', [value])
            else:
                for child in value.values():
                    verify(child)
        elif isinstance(value, list):
            for child in value:
                verify(child)
    verify(read(PREFIX + 'accepted-manifest.json'))
    verify(read(PREFIX + 'closeout-01/manifest.json'))
    verified.pop('_entry', None)
    preflight = read(PREFIX + 'closeout-01/preflight.json')
    for name, expected in {**preflight['immutable_before'], **preflight['protected_files']}.items():
        assert sha((ROOT / name).read_bytes()) == expected, name
    original = read(PREFIX + 'delivery/evidence-manifest.json')
    verify_entries('developer_evidence_without_credential_log', [e for e in original if e['path'] != RAW_LOG])
    redaction = read(PREFIX + 'git-delivery-redactions.json')
    raw = (ROOT / RAW_LOG).read_bytes()
    assert sha(raw) == redaction['original']['sha256']
    sanitized, count = re.subn(redaction['pattern'].encode('ascii'),
                             redaction['replacement'].encode('ascii'), raw)
    assert count == redaction['replacement_count'] == 52
    assert sanitized == (ROOT / redaction['redacted']['path']).read_bytes()
    verify_entries('redacted_failure_log', [redaction['redacted']])
    verify_entries('independent_review', read('evidence/reviews/2.7/round-01/review-manifest.json'),
                   'evidence/reviews/2.7/round-01/')
    verify_entries('manual_session', read(PREFIX + 'manual-session-01/session-manifest.json')['files'])
    findings = read('evidence/reviews/2.7/round-01/findings.json')
    assert all(not findings[key] for key in ['new_findings', 'patch', 'decision_needed'])
    decision = read(PREFIX + 'acceptance-decision.json')
    assert decision['accepted'] and decision['user_quote'] == '接受故事2.7'
    assert decision['native_status'] == decision['spec_status'] == 'done'
    assert decision['decision'] == 'D-210' and not decision['experiment_A_settled']
    assert decision['counts']['accepted_stories'] == 16 and decision['counts']['accepted_points'] == 120
    spec = (ROOT / '_bmad-output/implementation-artifacts/spec-2-7-disable-server.md').read_text(encoding='utf-8')
    assert re.search(r'^status: done$', spec, re.M)
    frozen = re.search(r'<frozen-after-approval[\s\S]*?</frozen-after-approval>', spec).group()
    assert sha(frozen.encode('utf-8')) == read(PREFIX + 'spec-approval.json')['frozen_block_sha256']
    status = (ROOT / '_bmad-output/implementation-artifacts/sprint-status.yaml').read_text(encoding='utf-8')
    assert '2-7-停用服务器清单项并统一管理关闭未结束登记: done' in status
    assert '2-8-核实后重新启用原服务器并保持旧登记结束: backlog' in status
    return verified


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
    sources = {e['path'] for e in read(PREFIX + 'delivery/manifest.json')['changes']
               if e['path'].startswith(('backend/', 'frontend/', 'scripts/'))}
    expected = {value['path']: value for value in meta['fingerprints']}
    assert meta['self_hash_exclusion'] == [META] and set(paths) == set(expected) | {META}
    for name in paths:
        check_path(name, sources)
        raw = (ROOT / name).read_bytes()
        if name in expected:
            value = expected[name]
            assert (len(raw), sha(raw), blob_oid(raw)) == (value['size'], value['sha256'], value['raw_git_oid']), name
    sizes = {p: (ROOT / p).stat().st_size for p in paths}
    largest = max(paths, key=lambda p: (sizes[p], p))
    assert meta['statistics'] == dict(file_count=len(paths), total_bytes=sum(sizes.values()),
                                     largest_file_path=largest, largest_file_bytes=sizes[largest])
    assert git('rev-parse', '--show-object-format').stdout.strip() == b'sha1'
    assert git('branch', '--show-current').stdout.strip() == b'main'
    attributes = git('check-attr', '-z', '--stdin', 'text', 'eol', 'filter',
                     'working-tree-encoding', 'ident',
                     input=('\0'.join(paths) + '\0').encode('utf-8')).stdout.decode('utf-8').split('\0')
    assert attributes[-1] == '' and len(attributes[:-1]) == len(paths) * 15
    assert all(attributes[i] == 'unspecified' for i in range(2, len(attributes) - 1, 3)), 'Git属性变化，停止'
    version = accepted_version()
    assert version == meta['version_counts']
    excluded = {value['path'] for value in meta['excluded']}
    assert all(p == RAW_LOG or p.startswith(CACHE_PREFIXES) for p in excluded)
    changed = set(paths_from(git('ls-files', '--modified', '--others', '--exclude-standard', '-z').stdout))
    staged = paths_from(git('diff', '--cached', '--no-renames', '--name-only', '-z').stdout)
    changed |= set(staged)
    if args.worktree or args.staged:
        assert git('rev-parse', 'HEAD').stdout.decode().strip() == BASELINE == meta['baseline_commit']
        assert changed - excluded == set(paths), '实际变动与交付清单不符'
    if args.worktree:
        assert not staged, '已存在暂存，停止'
        index = Path(git('rev-parse', '--git-path', 'index').stdout.decode().strip())
        index = index if index.is_absolute() else ROOT / index
        assert sha(index.read_bytes()) == meta['index_sha256_before']
        assert worktree_whitespace(paths) == meta['whitespace']['diagnostics']
    else:
        if args.staged:
            assert staged == paths, '暂存路径不等于交付清单'
            listing = git('ls-files', '--stage', '-z').stdout
            check = git('-c', 'core.whitespace=cr-at-eol', 'diff', '--cached', '--no-renames',
                        '--check', allowed=(0, 1, 2, 3))
        else:
            parents = git('rev-list', '--parents', '-n', '1', 'HEAD').stdout.decode().split()
            assert len(parents) == 2 and parents[1] == BASELINE, '提交父版本不等于基线'
            assert paths_from(git('diff-tree', '--no-commit-id', '--no-renames', '--name-only',
                                  '-r', '-z', 'HEAD').stdout) == paths
            listing = git('ls-tree', '-r', '-z', 'HEAD').stdout
            assert changed <= excluded and not staged, '提交后出现清单外变动或暂存'
            check = git('-c', 'core.whitespace=cr-at-eol', 'diff', '--no-renames', '--check',
                        'HEAD^', 'HEAD', allowed=(0, 1, 2, 3))
        mapping = {}
        for line in listing.decode('utf-8').split('\0'):
            if not line:
                continue
            fields, name = line.split('\t', 1)
            if name in paths:
                mode, middle, last = fields.split()
                assert mode == '100644'
                if args.staged:
                    assert last == '0'
                    mapping[name] = middle
                else:
                    assert middle == 'blob'
                    mapping[name] = last
        assert set(mapping) == set(paths)
        compare_blobs(paths, mapping)
        assert diagnostics(check.stdout) == meta['whitespace']['diagnostics'], '空白范围不符'
    print(json.dumps(dict(result='passed', mode=next(m for m in ['worktree', 'staged', 'commit'] if getattr(args, m)),
                          files=len(paths), bytes=sum(sizes.values()), version_counts=version,
                          whitespace_diagnostics=len(meta['whitespace']['diagnostics']),
                          excluded_local_files=len(excluded), build_files_in_commit=0,
                          git_stage_commit_push_executed_by_verifier=False,
                          original_git_six_executed=False, D22_01='medium/defer/open',
                          O26_01='open/root-cause-unknown', experiment_a_settled=False),
                     ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

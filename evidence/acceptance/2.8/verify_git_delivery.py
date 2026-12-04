"""故事2.8 Git交付只读核对；不暂存、提交、推送或写入Git对象。"""
import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
PREFIX = 'evidence/acceptance/2.8/'
META = PREFIX + 'git-delivery-checks.json'
BASELINE = 'f0019481dfc9ce5ebce3a5e920138982357058c4'
RAW_LOG = 'evidence/acceptance/2.7/backend-target-01.log'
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
    '_bmad-output/implementation-artifacts/spec-2-8-reenable-server.md',
}


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def git(*args, input=None, allowed=(0,), preserve=True):
    options = ['git', '-c', 'core.quotepath=false', '-c', 'color.ui=false']
    if preserve:
        options += ['-c', 'core.autocrlf=false', '-c', 'core.eol=lf']
    result = subprocess.run(options + list(args), cwd=ROOT,
                            env=dict(os.environ, GIT_OPTIONAL_LOCKS='0'),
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
    require(name and not path.is_absolute() and name == name.strip(), name)
    require('\\' not in name and '..' not in path.parts and not any(c in name for c in '\n\r\0'), name)
    require(name != RAW_LOG, '既有未脱敏原日志仅本机保留')
    require(not any(part.lower() in {
        '.git', '.analysis', 'instance', 'dist', 'cache', '.cache', 'node_modules',
        '__pycache__', '.venv', '.pytest_cache', 'backup', 'backups',
    } for part in path.parts), name)
    require(path.suffix.lower() not in {
        '.db', '.sqlite', '.sqlite3', '.bak', '.backup', '.zip', '.7z', '.tar', '.gz',
        '.pyc', '.pyo', '.pem', '.key', '.pfx', '.p12',
    }, name)
    require(not path.name.startswith(('.env', 'private-')) and path.name != 'config.user.toml', name)
    require(name in DOCUMENTS | sources or name.startswith((PREFIX, 'evidence/reviews/2.8/')), name)
    target = ROOT / name
    require(target.is_file() and not target.is_symlink() and target.resolve().is_relative_to(ROOT), name)
    if path.suffix == '.npmrc':
        require(target.stat().st_size == 0 and '/empty-npm-config/' in name, name)


def diagnostics(output):
    rows = []
    for line in output.decode('utf-8').splitlines():
        match = re.match(r'^(.+?):(\d+): (trailing whitespace\.|space before tab in indent\.|new blank line at EOF\.)$', line)
        if match:
            rows.append(dict(path=match[1], line=int(match[2]), message=match[3]))
        elif not line.startswith(('+', '-', ' ')) and re.match(r'^.+?:\d+: ', line):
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
    verified = {}

    def entries(label, values):
        for value in values:
            raw = (ROOT / value['path']).read_bytes()
            require((len(raw), sha(raw)) == (value['size'], value['sha256']), value['path'])
        verified[label] = len(values)

    def recursive(value):
        if isinstance(value, dict):
            if all(k in value for k in ('path', 'size', 'sha256')):
                entries('_entry', [value])
            else:
                for child in value.values():
                    recursive(child)
        elif isinstance(value, list):
            for child in value:
                recursive(child)

    delivery = read(PREFIX + 'delivery/manifest.json')
    accepted = read(PREFIX + 'accepted-manifest.json')
    entries('reviewed_source', delivery['source_files'])
    entries('local_build_not_delivered', delivery['build_files'])
    recursive(accepted)
    verified.pop('_entry', None)
    for name, expected in accepted['protected_files'].items():
        require(sha((ROOT / name).read_bytes()) == expected, name)
    verified['protected'] = len(accepted['protected_files'])
    original = read(PREFIX + 'delivery/evidence-manifest.json')
    entries('original_development_evidence', original)
    preflight = read(PREFIX + 'closeout-01/preflight.json')
    for name, expected in preflight['history_hashes'].items():
        require(sha((ROOT / name).read_bytes()) == expected, name)
    verified['preserved_review_and_manual_history'] = len(preflight['history_hashes'])
    verified['independent_review_history'] = sum(p.startswith('evidence/reviews/2.8/') for p in preflight['history_hashes'])
    entries('manual_session', read(PREFIX + 'manual-session-01/session-manifest.json')['files'])
    verified['accepted_documents'] = len(accepted['current_documents'])
    verified['accepted_evidence'] = len(accepted['current_acceptance_evidence'])
    for filename, expected in delivery['patches'].items():
        require(sha((HERE / 'delivery' / filename).read_bytes()) == expected, filename)
    for value in delivery['changes']:
        if value['path'].startswith(('backend/', 'frontend/', 'scripts/')):
            entries('_entry', [value])
    verified.pop('_entry', None)
    decision = read(PREFIX + 'acceptance-decision.json')
    require(decision['accepted'] and decision['user_quote'] == '接受故事2.8', '未找到明确接受')
    require(decision['native_status'] == decision['spec_status'] == 'done', '接受状态不符')
    require(decision['decision'] == 'D-212' and not decision['experiment_A_settled'], '决定或实验状态不符')
    require(decision['counts']['accepted_stories'] == 17 and decision['counts']['accepted_points'] == 128, '点数不符')
    spec = (ROOT / '_bmad-output/implementation-artifacts/spec-2-8-reenable-server.md').read_text(encoding='utf-8')
    require(re.search(r'^status: done$', spec, re.M), '规格非done')
    frozen = re.search(r'<frozen-after-approval[\s\S]*?</frozen-after-approval>', spec).group()
    require(sha(frozen.encode('utf-8')) == read(PREFIX + 'spec-approval.json')['frozen_block_sha256'], '冻结规格变化')
    status = (ROOT / '_bmad-output/implementation-artifacts/sprint-status.yaml').read_text(encoding='utf-8')
    for line in ['2-8-核实后重新启用原服务器并保持旧登记结束: done', 'epic-2: in-progress',
                 'epic-2-retrospective: optional', 'epic-3: backlog']:
        require(line in status, line)
    require(re.search(r'^\s+3-1-.+: backlog$', status, re.M), '3.1状态变化')
    metrics_before = git('show', BASELINE + ':evidence/metrics.csv').stdout
    metrics = (ROOT / 'evidence/metrics.csv').read_bytes()
    require(metrics.startswith(metrics_before), '既有度量行字节改变')
    rows = list(csv.DictReader(io.StringIO(metrics.decode('utf-8-sig'))))
    story = [r for r in rows if r['story_id'] == '2.8']
    require(len(rows) == 17 and len(story) == 1, '度量故事行数不符')
    require(story[0]['accepted_at'] == decision['accepted_at'] and story[0]['first_review_result'] == '通过', '度量接受信息不符')
    require(all(story[0][field] == '' for field in [
        'session_count', 'message_count', 'pc_violation_count', 'adr_conflict_count',
        'post_done_rework', 'rework_observed_until', 'active_minutes', 'external_wait_minutes',
    ]), '缺测指标被填值')
    return verified


def compare_blobs(paths, mapping):
    raw = git('cat-file', '--batch', input=('\n'.join(mapping[p] for p in paths) + '\n').encode('ascii')).stdout
    cursor = 0
    for name in paths:
        end = raw.index(b'\n', cursor)
        oid, kind, size = raw[cursor:end].decode('ascii').split()
        require(oid == mapping[name] and kind == 'blob', name)
        size = int(size)
        value = raw[end + 1:end + 1 + size]
        require(value == (ROOT / name).read_bytes(), 'blob与工作区原字节不同：' + name)
        cursor = end + 1 + size
        require(raw[cursor:cursor + 1] == b'\n', 'cat-file边界异常')
        cursor += 1
    require(cursor == len(raw), 'cat-file内容多余')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    for mode in ['worktree', 'staged', 'commit']:
        group.add_argument('--' + mode, action='store_true')
    args = parser.parse_args()
    meta = read(META)
    raw_paths = (HERE / 'commit-paths.txt').read_bytes()
    paths = raw_paths.decode('utf-8').splitlines()
    require(raw_paths == ('\n'.join(sorted(set(paths))) + '\n').encode('utf-8'), '清单编码/排序/重复不符')
    sources = {e['path'] for e in read(PREFIX + 'delivery/manifest.json')['changes']
               if e['path'].startswith(('backend/', 'frontend/', 'scripts/'))}
    expected = {value['path']: value for value in meta['fingerprints']}
    require(meta['self_hash_exclusion'] == [META] and set(paths) == set(expected) | {META}, '指纹路径全集不符')
    for name in paths:
        check_path(name, sources)
        raw = (ROOT / name).read_bytes()
        if name in expected:
            value = expected[name]
            require((len(raw), sha(raw), blob_oid(raw)) == (value['size'], value['sha256'], value['raw_git_oid']), name)
    sizes = {p: (ROOT / p).stat().st_size for p in paths}
    largest = max(paths, key=lambda p: (sizes[p], p))
    require(meta['statistics'] == dict(file_count=len(paths), total_bytes=sum(sizes.values()),
                                     largest_file_path=largest, largest_file_bytes=sizes[largest]), '文件规模变化')
    require(git('rev-parse', '--show-object-format').stdout.strip() == b'sha1', '对象格式变化')
    require(git('branch', '--show-current').stdout.strip() == b'main', '分支变化')
    attributes = git('check-attr', '-z', '--stdin', 'text', 'eol', 'filter',
                     'working-tree-encoding', 'ident',
                     input=('\0'.join(paths) + '\0').encode('utf-8')).stdout.decode('utf-8').split('\0')
    require(attributes[-1] == '' and len(attributes[:-1]) == len(paths) * 15, '属性返回结构变化')
    require(all(attributes[i] == 'unspecified' for i in range(2, len(attributes) - 1, 3)), 'Git属性变化，停止')
    version = accepted_version()
    require(version == meta['version_counts'], '已接受指纹核对范围变化')
    excluded = set(meta['excluded_paths'])
    require(all(p == RAW_LOG or p.startswith(CACHE_PREFIXES) for p in excluded), '排除范围过宽')
    changed = set(paths_from(git('ls-files', '--modified', '--others', '--exclude-standard', '-z').stdout))
    staged = paths_from(git('diff', '--cached', '--no-renames', '--name-only', '-z').stdout)
    changed |= set(staged)
    if args.worktree or args.staged:
        require(git('rev-parse', 'HEAD').stdout.decode().strip() == BASELINE == meta['baseline_commit'], 'HEAD变化')
        require(changed - excluded == set(paths), '实际变动与交付清单不符')
    if args.worktree:
        require(not staged, '已存在暂存，停止')
        index = Path(git('rev-parse', '--git-path', 'index').stdout.decode().strip())
        index = index if index.is_absolute() else ROOT / index
        require(sha(index.read_bytes()) == meta['index_sha256_before'], '索引字节改变')
        require(worktree_whitespace(paths) == meta['whitespace']['diagnostics'], '空白诊断集合变化')
    else:
        if args.staged:
            require(staged == paths, '暂存路径不等于交付清单')
            listing = git('ls-files', '--stage', '-z').stdout
            check = git('-c', 'core.whitespace=cr-at-eol', 'diff', '--cached', '--no-renames',
                        '--check', allowed=(0, 1, 2, 3))
        else:
            parents = git('rev-list', '--parents', '-n', '1', 'HEAD').stdout.decode().split()
            require(len(parents) == 2 and parents[1] == BASELINE, '提交父版本不等于基线')
            require(paths_from(git('diff-tree', '--no-commit-id', '--no-renames', '--name-only',
                                   '-r', '-z', 'HEAD').stdout) == paths, '提交路径变化')
            listing = git('ls-tree', '-r', '-z', 'HEAD').stdout
            require(changed <= excluded and not staged, '提交后出现清单外变动或暂存')
            check = git('-c', 'core.whitespace=cr-at-eol', 'diff', '--no-renames', '--check',
                        'HEAD^', 'HEAD', allowed=(0, 1, 2, 3))
        mapping = {}
        for line in listing.decode('utf-8').split('\0'):
            if not line:
                continue
            fields, name = line.split('\t', 1)
            if name in paths:
                mode, middle, last = fields.split()
                require(mode == '100644', name)
                if args.staged:
                    require(last == '0', name)
                    mapping[name] = middle
                else:
                    require(middle == 'blob', name)
                    mapping[name] = last
        require(set(mapping) == set(paths), 'blob路径不全')
        compare_blobs(paths, mapping)
        require(diagnostics(check.stdout) == meta['whitespace']['diagnostics'], '空白范围不符')
    print(json.dumps(dict(result='passed', mode=next(m for m in ['worktree', 'staged', 'commit'] if getattr(args, m)),
                          files=len(paths), bytes=sum(sizes.values()), version_counts=version,
                          whitespace_diagnostics=len(meta['whitespace']['diagnostics']),
                          excluded_local_files=len(excluded), build_files_in_commit=0,
                          git_stage_commit_push_executed_by_verifier=False,
                          original_git_six_executed=False, D22_01='medium/defer/open',
                          O26_01='open/root-cause-unknown', R1_R2_R3='in-progress',
                          experiment_a_settled=False), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

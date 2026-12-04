"""3.1 Git交付核对：只读工作区、索引或提交blob，不写Git对象/索引或联网。"""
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
PREFIX = 'evidence/acceptance/3.1/'
META = PREFIX + 'git-delivery-checks.json'
BASELINE = '158e915b3b7ca58f1384b9f9aef3e52a13867cf2'
EXCLUDED_LOG = 'evidence/acceptance/2.7/backend-target-01.log'
CACHES = ('evidence/reviews/2.4/round-01/empty-npm-config/cache/',
          'evidence/reviews/2.6/round-01/empty-npm-config/cache/',
          'evidence/reviews/2.6/round-02/empty-npm-config/cache/')
DOCUMENTS = {'README.md', 'decision-log.md', 'evidence/metrics.csv', 'evidence/issues.csv',
             'evidence/sprints/sprint-2/progress.md',
             '_bmad-output/implementation-artifacts/spec-3-1-appoint-administrator.md',
             '_bmad-output/implementation-artifacts/epic-3-context.md',
             '_bmad-output/implementation-artifacts/sprint-status.yaml'}


def require(value, message):
    if not value:
        raise AssertionError(message)


def git(*arguments, data=None, preserve=True, allowed=(0,)):
    command = ['git', '-c', 'core.quotepath=false', '-c', 'color.ui=false']
    if preserve:
        command += ['-c', 'core.autocrlf=false', '-c', 'core.eol=lf']
    result = subprocess.run(command + list(arguments), cwd=ROOT,
                            env=dict(os.environ, GIT_OPTIONAL_LOCKS='0'),
                            input=data, capture_output=True)
    require(result.returncode in allowed, 'Git只读命令失败：' + ' '.join(arguments) + '\n' + result.stderr.decode('utf-8', 'replace'))
    return result


def read(name):
    return json.loads((ROOT / name).read_text(encoding='utf-8'))


def sha(value):
    return hashlib.sha256(value).hexdigest()


def oid(value):
    return hashlib.sha1(b'blob ' + str(len(value)).encode('ascii') + b'\0' + value).hexdigest()


def paths(value):
    return sorted(p for p in value.decode('utf-8').split('\0') if p)


def source_paths():
    return {r['path'] for r in read('evidence/reviews/3.1/fix-001/delivery/manifest.json')['changes']
            if r['path'].startswith(('backend/', 'frontend/', 'scripts/'))}


def safe_path(name):
    p = Path(name)
    require(name and name == name.strip() and not p.is_absolute() and not any(c in name for c in '\r\n\0\\'), name)
    require('..' not in p.parts and name != EXCLUDED_LOG, name)
    forbidden = {'.git', '.analysis', 'instance', 'dist', 'cache', '.cache', 'node_modules',
                 '__pycache__', '.venv', '.pytest_cache', 'backup', 'backups'}
    require(not (set(part.lower() for part in p.parts) & forbidden), name)
    require(p.suffix.lower() not in {'.db', '.sqlite', '.sqlite3', '.bak', '.backup', '.zip', '.7z',
                                   '.tar', '.gz', '.pyc', '.pyo', '.pem', '.key', '.pfx', '.p12'}, name)
    require(not p.name.startswith(('.env', 'private-')) and p.name != 'config.user.toml', name)
    require(name in DOCUMENTS | source_paths() or name.startswith((PREFIX, 'evidence/reviews/3.1/')), name)
    target = ROOT / name
    require(target.is_file() and not target.is_symlink() and target.resolve().is_relative_to(ROOT), name)


def attributes(names):
    raw = git('check-attr', '-z', '--stdin', 'text', 'eol', 'filter', 'working-tree-encoding', 'ident',
              data=('\0'.join(names) + '\0').encode('utf-8')).stdout.decode('utf-8').split('\0')
    require(raw[-1] == '' and len(raw[:-1]) == len(names) * 15, '属性输出结构不符')
    return [dict(path=raw[i], attribute=raw[i + 1], value=raw[i + 2]) for i in range(0, len(raw) - 1, 3)]


def diagnostic_rows(output):
    result = []
    for line in output.decode('utf-8').splitlines():
        match = re.match(r'^(.+?):(\d+): (trailing whitespace\.|space before tab in indent\.|new blank line at EOF\.)$', line)
        if match:
            result.append(dict(path=match[1], line=int(match[2]), message=match[3]))
        elif re.match(r'^[^ +\-].*?:\d+: ', line):
            raise AssertionError('未知空白诊断：' + line)
    return sorted(result, key=lambda r: (r['path'], r['line'], r['message']))


def whitespace(names):
    tracked = set(paths(git('ls-files', '-z').stdout))
    tracked_check = git('-c', 'core.whitespace=cr-at-eol', 'diff', '--no-renames', '--check', BASELINE,
                        allowed=(0, 1, 2, 3))
    rows = diagnostic_rows(tracked_check.stdout)
    for name in names:
        if name not in tracked:
            check = git('-c', 'core.whitespace=cr-at-eol', 'diff', '--no-index', '--check', '--',
                        '/dev/null', name, allowed=(0, 1, 2, 3))
            rows.extend(diagnostic_rows(check.stdout))
    return sorted(rows, key=lambda r: (r['path'], r['line'], r['message']))


def check_entries(items):
    for item in items:
        raw = (ROOT / item['path']).read_bytes()
        require(len(raw) == item['size'] and sha(raw) == item['sha256'], '原指纹漂移：' + item['path'])


def accepted_version():
    reviewed = read('evidence/reviews/3.1/fix-001/delivery/manifest.json')
    accepted = read(PREFIX + 'accepted-manifest.json')
    check_entries(reviewed['source_files'] + reviewed['build_files'])
    check_entries([r for r in reviewed['changes'] if r['path'] in source_paths()])
    check_entries(accepted['files'])
    for name, digest in reviewed['patches'].items():
        require(sha((ROOT / 'evidence/reviews/3.1/fix-001/delivery' / name).read_bytes()) == digest, name)
    session = read(PREFIX + 'manual-session-01/final-session-manifest.json')
    check_entries(session['files'])
    before = read(PREFIX + 'closeout-01/preflight.json')
    allowed = set(before['documents'])
    for name, digest in before['protected_files'].items():
        if name not in allowed:
            require(sha((ROOT / name).read_bytes()) == digest, '历史变化：' + name)
    capture = read(PREFIX + 'git-delivery-before.json')
    for name, digest in capture['preserved_files'].items():
        require(sha((ROOT / name).read_bytes()) == digest, '准备前材料变化：' + name)
    for name, info in capture['ledgers_before'].items():
        raw = (ROOT / name).read_bytes()
        require(sha(raw[:info['size']]) == info['sha256'], '旧CSV字节被覆盖：' + name)
        original = git('show', BASELINE + ':' + name).stdout
        require(raw.startswith(original), '旧度量不再是原始前缀：' + name)
    decision = read(PREFIX + 'acceptance-decision.json')
    require(decision['accepted'] and decision['user_quote'] == '接受故事3.1' and decision['decision'] == 'D-215', '接受决定不符')
    require(decision['native_status'] == decision['spec_status'] == 'done', '接受状态不符')
    require(decision['counts']['accepted_stories'] == 18 and decision['counts']['accepted_points'] == 136, '点数不符')
    require(not decision['experiment_A_settled'], '实验观察被结算')
    spec = (ROOT / '_bmad-output/implementation-artifacts/spec-3-1-appoint-administrator.md').read_text(encoding='utf-8')
    require("status: 'done'" in spec, '规格非done')
    frozen = re.search(r'<frozen-after-approval[\s\S]*?</frozen-after-approval>', spec).group()
    require(sha(frozen.encode('utf-8')) == read(PREFIX + 'spec-approval.json')['frozen_block_sha256'], '冻结规格变化')
    status = (ROOT / '_bmad-output/implementation-artifacts/sprint-status.yaml').read_text(encoding='utf-8')
    for text in ['3-1-任命有效成员为管理员并分担管理工作: done', 'epic-3: in-progress',
                 '3-2-降级管理员并立即收回管理权-保留成员能力: backlog',
                 '3-3-向现有有效管理员移交唯一主管理员职责: backlog', 'epic-3-retrospective: optional']:
        require(text in status, text)
    issue = read('evidence/reviews/3.1/round-02/findings.json')
    require(not issue['new_product_findings'] and any(r['id'] == 'R31-01' and r['status'] == 'closed' for r in issue['findings']), '复验结论变化')
    metrics = list(csv.DictReader(io.StringIO((ROOT / 'evidence/metrics.csv').read_bytes().decode('utf-8-sig'))))
    story = [r for r in metrics if r['story_id'] == '3.1']
    require(len(metrics) == 18 and len(story) == 1, '度量行数不符')
    require(story[0]['first_review_result'] == '需修改' and story[0]['accepted_at'] == decision['accepted_at'], '度量事实不符')
    for field in ['session_count', 'message_count', 'pc_violation_count', 'adr_conflict_count',
                  'post_done_rework', 'rework_observed_until', 'active_minutes', 'external_wait_minutes']:
        require(story[0][field] == '', '缺测字段被填值：' + field)
    issues = list(csv.DictReader(io.StringIO((ROOT / 'evidence/issues.csv').read_bytes().decode('utf-8-sig'))))
    rows = [r for r in issues if r['event_id'] == 'R31-01']
    require(len(issues) == 68 and len(rows) == 1 and rows[0]['story_id'] == '3.1', '问题登记不符')
    return dict(reviewed_source=len(reviewed['source_files']), local_build_not_delivered=len(reviewed['build_files']),
                reviewed_story_sources=len(source_paths()), accepted_files=len(accepted['files']),
                manual_session_files=len(session['files']), protected_history=len(before['protected_files']) - len(allowed),
                preparation_preserved_files=len(capture['preserved_files']))


def compare_blob_bytes(names, mapping):
    raw = git('cat-file', '--batch', data=('\n'.join(mapping[n] for n in names) + '\n').encode('ascii')).stdout
    position = 0
    for name in names:
        end = raw.index(b'\n', position)
        object_id, kind, size = raw[position:end].decode('ascii').split()
        require(object_id == mapping[name] and kind == 'blob', 'blob类型/OID不符：' + name)
        size = int(size)
        body = raw[end + 1:end + 1 + size]
        require(body == (ROOT / name).read_bytes(), 'blob与封存工作区原字节不符：' + name)
        position = end + 1 + size
        require(raw[position:position + 1] == b'\n', 'blob协议边界错误')
        position += 1
    require(position == len(raw), 'blob协议有多余字节')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    for name in ['worktree', 'staged', 'commit']:
        choice.add_argument('--' + name, action='store_true')
    args = parser.parse_args()
    meta = read(META)
    raw_list = (HERE / 'commit-paths.txt').read_bytes()
    names = raw_list.decode('utf-8').splitlines()
    require(raw_list == ('\n'.join(sorted(set(names))) + '\n').encode('utf-8'), '清单须排序/去重/UTF-8无BOM/LF')
    fingerprints = {r['path']: r for r in meta['fingerprints']}
    require(set(names) == set(fingerprints) | {META} and meta['self_hash_exclusion'] == [META], '指纹路径全集不符')
    for name in names:
        safe_path(name)
        value = (ROOT / name).read_bytes()
        if name in fingerprints:
            item = fingerprints[name]
            require((len(value), sha(value), oid(value)) == (item['size'], item['sha256'], item['raw_git_oid']), '交付字节变化：' + name)
    sizes = {name: (ROOT / name).stat().st_size for name in names}
    largest = max(names, key=lambda n: (sizes[n], n))
    statistics = dict(file_count=len(names), total_bytes=sum(sizes.values()), largest_file_path=largest, largest_file_bytes=sizes[largest])
    require(statistics == meta['statistics'], '文件规模不符')
    require(git('rev-parse', '--show-object-format').stdout.strip() == b'sha1', '对象格式变化')
    require(git('branch', '--show-current').stdout.strip() == b'main', '分支变化')
    current_attributes = attributes(names)
    attribute_summary = dict(checked_paths=len(names), attributes=['text', 'eol', 'filter', 'working-tree-encoding', 'ident'],
                             non_unspecified=[r for r in current_attributes if r['value'] != 'unspecified'])
    require(attribute_summary == meta['attributes'] and not attribute_summary['non_unspecified'], '属性变化，停止')
    require(accepted_version() == meta['version_counts'], '接受版本核对范围不符')
    excluded = set(meta['excluded_paths'])
    require(all(n == EXCLUDED_LOG or n.startswith(CACHES) for n in excluded), '排除范围过宽')
    modified = set(paths(git('ls-files', '--modified', '--others', '--exclude-standard', '-z').stdout))
    staged = paths(git('diff', '--cached', '--no-renames', '--name-only', '-z').stdout)
    modified |= set(staged)
    if args.worktree or args.staged:
        require(git('rev-parse', 'HEAD').stdout.decode().strip() == BASELINE, 'HEAD不再是准备基线')
        require(modified - excluded == set(names), '工作区/暂存路径与清单不符')
    if args.worktree:
        require(not staged, '已有暂存，不可继续当作准备状态')
        index = Path(git('rev-parse', '--git-path', 'index').stdout.decode().strip())
        if not index.is_absolute(): index = ROOT / index
        require(sha(index.read_bytes()) == meta['index_sha256_before'], '索引字节变化')
        require(whitespace(names) == meta['whitespace']['diagnostics'], '空白诊断全集变化')
    else:
        if args.staged:
            require(staged == names, '暂存路径不等于清单')
            listing = git('ls-files', '--stage', '-z').stdout
            check = git('-c', 'core.whitespace=cr-at-eol', 'diff', '--cached', '--no-renames', '--check', allowed=(0, 1, 2, 3))
        else:
            parents = git('rev-list', '--parents', '-n', '1', 'HEAD').stdout.decode().split()
            require(len(parents) == 2 and parents[1] == BASELINE, '提交唯一父版本必须是准备基线')
            require(paths(git('diff-tree', '--no-commit-id', '--no-renames', '--name-only', '-r', '-z', 'HEAD').stdout) == names, '提交路径全集不符')
            require(not staged and modified <= excluded, '提交后出现意外修改或暂存')
            listing = git('ls-tree', '-r', '-z', 'HEAD').stdout
            check = git('-c', 'core.whitespace=cr-at-eol', 'diff', '--no-renames', '--check', 'HEAD^', 'HEAD', allowed=(0, 1, 2, 3))
        mapping = {}
        for line in listing.decode('utf-8').split('\0'):
            if not line:
                continue
            header, name = line.split('\t', 1)
            if name not in names:
                continue
            mode, middle, last = header.split()
            require(mode == '100644', '不允许链接/可执行模式：' + name)
            if args.staged:
                require(last == '0' and name not in mapping, '非stage0或重复索引项：' + name)
                mapping[name] = middle
            else:
                require(middle == 'blob', name)
                mapping[name] = last
        require(set(mapping) == set(names), '索引/树缺blob')
        compare_blob_bytes(names, mapping)
        require(diagnostic_rows(check.stdout) == meta['whitespace']['diagnostics'], '空白诊断范围变化')
    print(json.dumps(dict(result='passed', mode=next(n for n in ['worktree', 'staged', 'commit'] if getattr(args, n)),
                          **statistics, version_counts=meta['version_counts'], whitespace_diagnostics=len(meta['whitespace']['diagnostics']),
                          excluded_local_files=len(excluded), build_files_in_commit=0,
                          staged_commit_push_executed_by_verifier=False, original_git_six_executed=False,
                          D22_01='medium/defer/open', O26_01='open/root-cause-unknown', experiment_A_settled=False), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

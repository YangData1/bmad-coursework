"""3.2交付只读核对：工作区、后续暂存及提交blob；不写Git、不联网。"""
import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
PREFIX = 'evidence/acceptance/3.2/'
META = PREFIX + 'git-delivery-checks.json'
BASELINE = '323820e704002d5b372215d0295cd0c61606a21c'
DOCS = {'README.md', 'decision-log.md', 'evidence/metrics.csv', 'evidence/issues.csv',
        'evidence/sprints/sprint-2/progress.md',
        '_bmad-output/implementation-artifacts/spec-3-2-demote-administrator.md',
        '_bmad-output/implementation-artifacts/epic-3-context.md',
        '_bmad-output/implementation-artifacts/sprint-status.yaml'}


def require(value, message):
    if not value:
        raise AssertionError(message)


def git(*args, data=None, preserve=True, allowed=(0,)):
    command = ['git', '-c', 'core.quotePath=false', '-c', 'color.ui=false']
    if preserve:
        command += ['-c', 'core.autocrlf=false', '-c', 'core.eol=lf']
    result = subprocess.run(command + list(args), input=data, capture_output=True, cwd=ROOT,
                            env=dict(os.environ, GIT_OPTIONAL_LOCKS='0'))
    require(result.returncode in allowed,
            '只读Git命令失败：' + ' '.join(args) + '\n' + result.stderr.decode('utf-8', 'replace'))
    return result


def read(path):
    return json.loads((ROOT/path).read_bytes().decode('utf-8-sig'))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def oid(data):
    return hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()


def paths(raw):
    return sorted(p for p in raw.decode('utf-8').split('\0') if p)


def source_paths():
    return {x['path'] for x in read('evidence/reviews/3.2/fix-001/delivery/manifest.json')['changes']
            if x['path'].startswith(('backend/', 'frontend/', 'scripts/'))}


def safe_path(name):
    p = Path(name)
    require(name == name.strip() and not p.is_absolute() and not any(c in name for c in '\r\n\0\\'), name)
    forbidden = {'.git', '.analysis', 'instance', 'dist', 'cache', '.cache', 'node_modules', '__pycache__',
                 '.venv', '.pytest_cache', 'backup', 'backups'}
    require(not set(x.lower() for x in p.parts) & forbidden and '..' not in p.parts, name)
    require(p.suffix.lower() not in {'.db', '.sqlite', '.sqlite3', '.bak', '.backup', '.zip', '.7z',
                                   '.tar', '.gz', '.pyc', '.pyo', '.pem', '.key', '.pfx', '.p12'}, name)
    require(not p.name.startswith(('.env', 'private-')) and p.name != 'config.user.toml', name)
    require(name in DOCS | source_paths() or name.startswith((PREFIX, 'evidence/reviews/3.2/')), name)
    require((ROOT/p).is_file() and not (ROOT/p).is_symlink() and (ROOT/p).resolve().is_relative_to(ROOT), name)


def attributes(names):
    fields = ['text', 'eol', 'filter', 'working-tree-encoding', 'ident']
    raw = git('check-attr', '-z', '--stdin', *fields,
              data=('\0'.join(names)+'\0').encode('utf-8')).stdout.decode('utf-8').split('\0')
    require(raw[-1] == '' and len(raw)-1 == 15*len(names), '属性输出不完整')
    return dict(checked_paths=len(names), attributes=fields,
                non_unspecified=[dict(path=raw[i], attribute=raw[i+1], value=raw[i+2])
                                 for i in range(0, len(raw)-1, 3) if raw[i+2] != 'unspecified'])


def diagnostics(raw):
    rows = []
    for line in raw.decode('utf-8').splitlines():
        m = re.match(r'^(.+?):(\d+): (trailing whitespace\.|space before tab in indent\.|new blank line at EOF\.)$', line)
        if m:
            rows.append(dict(path=m[1], line=int(m[2]), message=m[3]))
        elif re.match(r'^[^ +\-].*?:\d+: ', line):
            raise AssertionError('未识别的空白诊断：'+line)
    return sorted(rows, key=lambda x: (x['path'], x['line'], x['message']))


def whitespace(names):
    tracked = set(paths(git('ls-files', '-z').stdout))
    result = git('-c', 'core.whitespace=cr-at-eol', 'diff', '--no-renames', '--check', BASELINE, allowed=(0,1,2,3))
    rows = diagnostics(result.stdout)
    for name in names:
        if name not in tracked:
            check = git('-c', 'core.whitespace=cr-at-eol', 'diff', '--no-index', '--check', '--',
                        '/dev/null', name, allowed=(0,1,2,3))
            rows.extend(diagnostics(check.stdout))
    return sorted(rows, key=lambda x: (x['path'], x['line'], x['message']))


def check_entries(entries):
    for x in entries:
        raw = (ROOT/x['path']).read_bytes()
        require(len(raw) == x['size'] and sha(raw) == x['sha256'], '原指纹变化：'+x['path'])


def accepted_version():
    reviewed = read('evidence/reviews/3.2/fix-001/delivery/manifest.json')
    accepted = read(PREFIX+'accepted-manifest.json')
    check_entries(reviewed['source_files']+reviewed['build_files'])
    check_entries([x for x in reviewed['changes'] if x['path'] in source_paths()])
    check_entries(accepted['files'])
    for name,digest in reviewed['patches'].items():
        require(sha((ROOT/'evidence/reviews/3.2/fix-001/delivery'/name).read_bytes())==digest, name)
    protect = read(PREFIX+'manual-session-01/pre-acceptance-protection.json')
    for name,digest in protect['review_files_sha256'].items():
        require(sha((ROOT/name).read_bytes())==digest, '评审原件变化：'+name)
    capture = read(PREFIX+'git-delivery-before.json')
    for name,digest in capture['preserved_files'].items():
        require(sha((ROOT/name).read_bytes())==digest, '准备前原件变化：'+name)
    for name,info in capture['ledgers_before'].items():
        raw = (ROOT/name).read_bytes()
        require(sha(raw[:info['size']])==info['sha256'], '旧CSV字节前缀变化：'+name)
        require(raw.startswith(git('show', BASELINE+':'+name).stdout), 'CSV不再包含基线原字节：'+name)
    decision = read(PREFIX+'acceptance-decision.json')
    require(decision['accepted'] and decision['user_quote']=='接受故事3.2' and decision['decision']=='D-218', '接受决定变化')
    require(decision['native_status']==decision['spec_status']=='done' and not decision['experiment_A_settled'], '状态/实验变化')
    require(decision['counts']['accepted_stories']==19 and decision['counts']['accepted_points']==149, '点数变化')
    spec = (ROOT/'_bmad-output/implementation-artifacts/spec-3-2-demote-administrator.md').read_text('utf-8-sig')
    frozen = re.search(r'<frozen-after-approval[\s\S]*?</frozen-after-approval>', spec).group()
    require("status: 'done'" in spec and sha(frozen.encode('utf-8'))==read(PREFIX+'spec-approval.json')['frozen_block_sha256'], '规格冻结/状态变化')
    status = (ROOT/'_bmad-output/implementation-artifacts/sprint-status.yaml').read_text('utf-8-sig')
    for value in ['3-2-降级管理员并立即收回管理权-保留成员能力: done', 'epic-3: in-progress',
                  '3-3-向现有有效管理员移交唯一主管理员职责: backlog', 'epic-3-retrospective: optional']:
        require(value in status, value)
    finding = read('evidence/reviews/3.2/round-02/findings.json')
    require(not finding['new_findings'] and any(x['id']=='R32-01' and x['status']=='closed' and x['independently_closed']
            for x in finding['findings']), '独立复验决定变化')
    metrics = list(csv.DictReader(io.StringIO((ROOT/'evidence/metrics.csv').read_bytes().decode('utf-8-sig'))))
    rows = [x for x in metrics if x['story_id']=='3.2']
    require(len(metrics)==19 and len(rows)==1 and rows[0]['first_review_result']=='需修改' and
            rows[0]['accepted_at']==decision['accepted_at'], '度量事实不符')
    for key in ['session_count','message_count','pc_violation_count','adr_conflict_count','post_done_rework',
                'rework_observed_until','active_minutes','external_wait_minutes']:
        require(rows[0][key]=='', '缺测被填值：'+key)
    issues = list(csv.DictReader(io.StringIO((ROOT/'evidence/issues.csv').read_bytes().decode('utf-8-sig'))))
    events = [x for x in issues if x['event_id']=='R32-01']
    require(len(issues)==69 and len(events)==1 and events[0]['story_id']=='3.2', '问题事件不符')
    return dict(reviewed_source=len(reviewed['source_files']), local_build_not_delivered=len(reviewed['build_files']),
                reviewed_story_sources=len(source_paths()), accepted_files=len(accepted['files']),
                independent_review_files=len(protect['review_files_sha256']),
                preparation_preserved_files=len(capture['preserved_files']))


def compare_blobs(names, mapping):
    raw = git('cat-file','--batch',data=('\n'.join(mapping[n] for n in names)+'\n').encode('ascii')).stdout
    offset = 0
    for name in names:
        end = raw.index(b'\n',offset)
        object_id,kind,size = raw[offset:end].decode('ascii').split()
        require(object_id==mapping[name] and kind=='blob', 'blob类型/OID不符：'+name)
        size = int(size)
        require(raw[end+1:end+1+size]==(ROOT/name).read_bytes(), 'blob原字节不符：'+name)
        offset = end+1+size
        require(raw[offset:offset+1]==b'\n','blob协议边界不符')
        offset += 1
    require(offset==len(raw),'blob协议多余数据')


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    for mode in ['worktree','staged','commit']:
        group.add_argument('--'+mode,action='store_true')
    args = parser.parse_args()
    meta = read(META)
    raw = (HERE/'commit-paths.txt').read_bytes()
    names = raw.decode('utf-8').splitlines()
    require(raw==('\n'.join(sorted(set(names)))+'\n').encode('utf-8'),'清单编码/排序/去重不符')
    entries = {x['path']:x for x in meta['fingerprints']}
    require(set(names)==set(entries)|{META} and meta['self_hash_exclusion']==[META],'指纹全集不符')
    for name in names:
        safe_path(name)
        value = (ROOT/name).read_bytes()
        if name in entries:
            x=entries[name]
            require((len(value),sha(value),oid(value))==(x['size'],x['sha256'],x['raw_git_oid']),'交付字节漂移：'+name)
    sizes = {n:(ROOT/n).stat().st_size for n in names}
    largest = max(names,key=lambda n:(sizes[n],n))
    statistics = dict(file_count=len(names),total_bytes=sum(sizes.values()),largest_file_path=largest,largest_file_bytes=sizes[largest])
    require(statistics==meta['statistics'],'统计不符')
    require(git('rev-parse','--show-object-format').stdout.strip()==b'sha1','Git对象格式变化')
    require(git('branch','--show-current').stdout.strip()==b'main','分支变化')
    require(attributes(names)==meta['attributes'] and not meta['attributes']['non_unspecified'],'属性变化')
    require(accepted_version()==meta['version_counts'],'接受核对范围变化')
    exclusions = read(PREFIX+'before-state.json')['existing_untracked_sha256']
    require(set(meta['excluded_paths'])==set(exclusions),'排除项变化')
    for name,digest in exclusions.items():
        require(sha((ROOT/name).read_bytes())==digest,'旧排除项变化：'+name)
    modified=set(paths(git('ls-files','--modified','--others','--exclude-standard','-z').stdout))
    staged=paths(git('diff','--cached','--no-renames','--name-only','-z').stdout)
    modified.update(staged)
    if not args.commit:
        require(git('rev-parse','HEAD').stdout.decode().strip()==BASELINE,'HEAD变化')
        require(modified-set(exclusions)==set(names),'变动范围与清单不符')
    if args.worktree:
        require(not staged,'暂存区非空')
        index=ROOT/git('rev-parse','--git-path','index').stdout.decode().strip()
        require(sha(index.read_bytes())==meta['index_sha256_before'],'索引字节变化')
        require(whitespace(names)==meta['whitespace']['diagnostics'],'空白诊断全集变化')
    else:
        if args.staged:
            require(staged==names,'暂存路径不等于清单')
            listing=git('ls-files','--stage','-z').stdout
            check=git('-c','core.whitespace=cr-at-eol','diff','--cached','--no-renames','--check',allowed=(0,1,2,3))
        else:
            parents=git('rev-list','--parents','-n','1','HEAD').stdout.decode().split()
            require(len(parents)==2 and parents[1]==BASELINE,'提交唯一父版本不符')
            require(paths(git('diff-tree','--no-commit-id','--no-renames','--name-only','-r','-z','HEAD').stdout)==names,'提交路径不符')
            require(not staged and modified<=set(exclusions),'提交后有额外变动')
            listing=git('ls-tree','-r','-z','HEAD').stdout
            check=git('-c','core.whitespace=cr-at-eol','diff','--no-renames','--check','HEAD^','HEAD',allowed=(0,1,2,3))
        mapping={}
        for record in listing.decode('utf-8').split('\0'):
            if not record: continue
            header,name=record.split('\t',1)
            if name not in names: continue
            mode,middle,last=header.split()
            require(mode=='100644' and name not in mapping,'文件类型/重复索引项不符：'+name)
            require(last=='0' if args.staged else middle=='blob','非stage0/非blob：'+name)
            mapping[name]=middle if args.staged else last
        require(set(mapping)==set(names),'索引/提交缺少blob')
        compare_blobs(names,mapping)
        require(diagnostics(check.stdout)==meta['whitespace']['diagnostics'],'索引/提交空白诊断变化')
    print(json.dumps(dict(result='passed',mode=next(m for m in ['worktree','staged','commit'] if getattr(args,m)),
        **statistics,version_counts=meta['version_counts'],whitespace_files=len(meta['whitespace']['by_file']),
        whitespace_diagnostics=len(meta['whitespace']['diagnostics']),excluded_local_files=len(exclusions),
        build_files_in_commit=0,git_write_operations=False,original_git_six_executed=False,
        D22_01='medium/defer/open',O26_01='open/root-cause-unknown',experiment_A_settled=False),ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()

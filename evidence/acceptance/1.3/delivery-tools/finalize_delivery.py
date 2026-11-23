"""故事1.3接受后的精简交付核对；不暂存/提交/推送，不复制历史证据正文。"""
import argparse
from datetime import datetime, timezone, timedelta
import difflib
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[4]
ACCEPTANCE = ROOT/'evidence/acceptance/1.3'
REVIEWS = ROOT/'evidence/reviews/1.3'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(['git','-c','core.quotePath=false',*args], cwd=ROOT, stderr=subprocess.PIPE)


def changed_paths(base):
    tracked = {p.decode('utf-8') for p in git('diff','--name-only','-z',base).split(b'\0') if p}
    new = {p.decode('utf-8') for p in git('ls-files','--others','--exclude-standard','-z').split(b'\0') if p}
    return tracked, new


def kind(path):
    if path.startswith(('backend/','frontend/','scripts/')):
        return 'source'
    return 'evidence' if path.startswith('evidence/') else 'documents'


def item(path, **extra):
    p = ROOT/path
    return dict(path=path, bytes=p.stat().st_size, sha256=sha(p), **extra)


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def finalize(tag):
    decision = json.loads((ACCEPTANCE/'acceptance-decision.json').read_text(encoding='utf-8'))
    base = decision['head']
    assert git('rev-parse','HEAD').decode().strip() == base
    assert git('branch','--show-current').decode().strip() == 'main'
    assert not git('diff','--cached','--name-only').strip(), '存在已暂存内容；本工具不改变索引。'
    assert decision['user_quote'] == '接受故事1.3' and decision['decision'] == 'accepted'
    assert sha(ACCEPTANCE/'final-acceptance-summary.md') == decision['summary_presented']['sha256']

    prefix = 'accepted-delivery' if tag == 'accepted' else tag+'-delivery'
    destination = REVIEWS/prefix
    manifest_path = ACCEPTANCE/(prefix+'-manifest.json')
    checks_path = ACCEPTANCE/(prefix+'-checks.json')
    list_path = ACCEPTANCE/('commit-paths.txt' if tag == 'accepted' else 'commit-paths-'+tag+'.txt')
    outputs = [destination/'source.patch', destination/'documents.patch', destination/'evidence-index.md', list_path, manifest_path, checks_path]
    assert not destination.exists() and not any(p.exists() for p in outputs), '目标已有输出；使用新round-tag，保留旧捕获。'

    fixed = json.loads((REVIEWS/'fix-001/delivery/manifest.json').read_text(encoding='utf-8'))
    sources = [e for e in fixed['files'] if e['kind'] == 'source']
    assert all(sha(ROOT/e['path']) == e['sha256'] for e in sources), '已评审源码发生变化。'
    source_names = {e['path'] for e in sources}
    pre = json.loads((ACCEPTANCE/'closeout-preflight.json').read_text(encoding='utf-8'))
    mutable = {'README.md','decision-log.md','_bmad-output/implementation-artifacts/spec-1-3-membership-application.md',
               '_bmad-output/implementation-artifacts/sprint-status.yaml','_bmad-output/implementation-artifacts/sprint-plan.md',
               '_bmad-output/implementation-artifacts/preparation-tasks.md','evidence/metrics.csv','evidence/work-sessions.csv',
               'evidence/worklog.csv','evidence/acceptance/1.3/manual-acceptance.md','evidence/reviews/1.3/review-history-summary.md'}
    preserved = [e for e in pre['inputs'] if e['path'] not in mutable]
    assert all(sha(ROOT/e['path']) == e['sha256'] for e in preserved), '历史输入被改动。'
    review_checks = []
    for round_name in ['round-01','round-02']:
        path = REVIEWS/round_name/'files.json'
        rows = json.loads(path.read_text(encoding='utf-8'))['files']
        assert all(sha(ROOT/e['path']) == e['sha256'] for e in rows)
        review_checks.append(dict(round=round_name, verified_files=len(rows), manifest_sha256=sha(path)))
    resolution = json.loads((REVIEWS/'round-02/finding-resolution.json').read_text(encoding='utf-8'))
    assert resolution['status'] == 'closed' and resolution['first_review_result'] == '需修改'

    status = (ROOT/'_bmad-output/implementation-artifacts/sprint-status.yaml').read_text(encoding='utf-8')
    stories = re.findall(r'^  (\d+-\d+-[^:]+): (\S+)$', status, re.M)
    assert len(stories) == 20 and sum(s == 'done' for _,s in stories) == 3
    assert sum(s == 'backlog' for _,s in stories) == 17
    assert '1-3-申请成员资格-查看本人结果并补正: done' in status
    assert 'status: done' in (ROOT/'_bmad-output/implementation-artifacts/spec-1-3-membership-application.md').read_text(encoding='utf-8')

    tracked, new = changed_paths(base)
    names = sorted(tracked | new)
    csv_names = {'evidence/metrics.csv','evidence/work-sessions.csv','evidence/issues.csv','evidence/worklog.csv'}
    document_names = {p for p in mutable if not p.startswith('evidence/')}
    for name in names:
        path = (ROOT/name).resolve()
        assert path.is_relative_to(ROOT) and path.is_file(), name
        assert name in source_names or name in document_names or name in csv_names or name.startswith(('evidence/acceptance/1.3/','evidence/reviews/1.3/')), '意外输入：'+name
        assert not name.lower().endswith(('.zip','.gz','.sqlite3','.bak')), '不收集归档/数据库：'+name
    entries = [item(p, kind=kind(p), git_state='tracked-modified' if p in tracked else 'untracked-new') for p in names]
    assert sum(e['bytes'] for e in entries) <= 25*1024*1024, '输入超过25MiB，请先调整捕获范围，不能递归封存/分片。'
    assert {e['path'] for e in entries if e['kind'] == 'source'} == source_names

    destination.mkdir(parents=True)
    for category,filename in [('source','source.patch'),('documents','documents.patch')]:
        selected = [e['path'] for e in entries if e['kind'] == category]
        original = [p for p in selected if p in tracked]
        patch = git('diff','--no-ext-diff','--no-color','--unified='+('3' if category == 'source' else '0'),base,'--',*original) if original else b''
        for p in selected:
            if p not in new:
                continue
            lines = (ROOT/p).read_text(encoding='utf-8').splitlines(keepends=True)
            block = 'diff --git a/'+p+' b/'+p+'\nnew file mode 100644\n'
            block += ''.join(difflib.unified_diff([], lines, fromfile='/dev/null', tofile='b/'+p))
            patch += block.encode('utf-8')
        (destination/filename).write_bytes(patch)

    # 补丁只在系统临时目录从真实Git基线重放；不接触主项目索引或个人库。
    archive_names = [e['path'] for e in entries if e['kind'] in {'source','documents'} and e['path'] in tracked]
    archive = git('archive','--format=tar',base,*archive_names)
    with tempfile.TemporaryDirectory(prefix='s13-accepted-replay-') as temporary:
        replay = Path(temporary).resolve()
        assert replay.parent == Path(tempfile.gettempdir()).resolve()
        with tarfile.open(fileobj=io.BytesIO(archive)) as packed:
            packed.extractall(replay, filter='data')
        for filename,options in [('source.patch',[]),('documents.patch',['--unidiff-zero'])]:
            for checking in [['--check'],[]]:
                result = subprocess.run(['git','apply',*options,*checking,str(destination/filename)],cwd=replay,capture_output=True)
                assert result.returncode == 0, result.stderr.decode('utf-8',errors='replace')
        for e in entries:
            if e['kind'] in {'source','documents'}:
                assert (replay/e['path']).read_bytes().replace(b'\r\n',b'\n') == (ROOT/e['path']).read_bytes().replace(b'\r\n',b'\n'), e['path']

    evidence = [e for e in entries if e['kind'] == 'evidence']
    payload = sum(e['bytes'] for e in evidence)
    lines = ['# 故事1.3接受后证据清单与大小','',f'真实Git基线：`{base}`。代码尚未提交；A已接受，故事done。','',
             '这里只列当期路径/字节/SHA-256，原文在实际文件。旧轮次源码差异/索引原样保留，不将其正文嵌入本次源码差异，没有新ZIP、源码快照或分片。','',
             '| 路径 | 字节 | SHA-256 |','| --- | ---: | --- |']
    lines += [f"| `{e['path']}` | {e['bytes']} | `{e['sha256']}` |" for e in evidence]
    lines += ['',f'本次捕获前证据载荷：{payload:,}字节（{payload/1024/1024:.3f}MiB）。包含1.3各原始轮次及人工/收口，不包含本次新增派生文件，未收集1.1/1.2归档正文。',
              '', '本轮源码差异包含全部27个已修改/新增源码、测试和工具输入；针对性文档差异另列。最终清单为evidence/acceptance/1.3/commit-paths.txt。',
              '', '最终manifest不散列自身和最终checks；checks绑定manifest摘要并核对其余条目，自身不自哈希。两文件均列入提交清单，避免递归自包含。',
              '', '历史引用：evidence/acceptance/1.1/closeout.md、evidence/acceptance/1.2/closeout.md及其评审由上述Git基线提供，不复制、删除或改写。']
    (destination/'evidence-index.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
    output_names = [p.relative_to(ROOT).as_posix() for p in outputs]
    complete = sorted(set(names) | set(output_names))
    list_path.write_text('\n'.join(complete)+'\n', encoding='utf-8')

    # 仅扫描本任务生成的虚构临时口令，不读取个人配置/秘密；任何命中都只报告路径。
    secret_values = []
    for pattern in ['membership-*.json','membership-feedback-*/credentials.json','membership-manual-*/credentials.json']:
        for p in (ROOT/'.analysis').glob(pattern):
            try:
                value = json.loads(p.read_text(encoding='utf-8')).get('password')
                if value:
                    secret_values.append(value.encode('utf-8'))
            except (ValueError,AttributeError):
                pass
    assert not [e['path'] for e in entries if any(v in (ROOT/e['path']).read_bytes() for v in secret_values)], '临时工具口令不得进入交付。'
    derived = [item(p.relative_to(ROOT).as_posix(), kind='derived') for p in outputs[:4]]
    manifest = dict(recorded_at=datetime.now(timezone(timedelta(hours=8))).isoformat(), baseline_commit=base,
                    code_state='main未提交；A已接受故事1.3，done计5点、累计23点', accepted_at=decision['accepted_at'],
                    files=entries+derived, source_paths=sorted(source_names), commit_list=list_path.relative_to(ROOT).as_posix(),
                    self_hash_exclusions=[manifest_path.relative_to(ROOT).as_posix(),checks_path.relative_to(ROOT).as_posix()],
                    self_hash_boundary='checks绑定manifest摘要并独立核对所有非自身条目；commit-paths包含全部输出，不递归自哈希。',
                    evidence_payload_bytes=payload, source_patch_bytes=(destination/'source.patch').stat().st_size,
                    archives_created=0, exclusions=['个人instance配置/库/备份','.analysis临时库/口令/helper/浏览器配置','.venv/node_modules/dist/缓存','旧归档或整个evidence递归复制'])
    write_json(manifest_path, manifest)

    assert all(sha(ROOT/e['path']) == e['sha256'] for e in manifest['files'])
    missing_links = []
    for e in entries:
        p = ROOT/e['path']
        if p.suffix != '.md':
            continue
        for target in re.findall(r'\]\(([^)]+)\)', p.read_text(encoding='utf-8')):
            target = target.strip('<>').split('#')[0]
            if target and '://' not in target and not target.startswith('mailto:') and not (p.parent/target).exists():
                if (p.parent/target).resolve() != checks_path:
                    missing_links.append((e['path'],target))
    assert not missing_links, missing_links
    check = subprocess.run(['git','diff','--check'],cwd=ROOT,capture_output=True)
    assert check.returncode == 0
    checks = dict(recorded_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),baseline_commit=base,
                  acceptance_quote=decision['user_quote'],accepted_at=decision['accepted_at'],story_status='done',spec_status='done',
                  accepted_points=5,cumulative_accepted_points=23,backlog_stories=17,first_review_result='需修改',closed_finding='S13-REVIEW-001',
                  source_files_verified_unchanged=len(sources),precloseout_inputs_preserved=len(preserved),review_history=review_checks,
                  source_and_document_patches_replayed=True,manifest_sha256=sha(manifest_path),fingerprints_verified=len(manifest['files']),
                  expected_changed_file_count=len(complete),manifest_self_exclusions=manifest['self_hash_exclusions'],
                  git_diff_check_passed=True,git_index_empty=True,generated_tool_secret_leaks=0,missing_local_links=0,
                  evidence_payload_bytes=payload,delivery_bytes_excluding_manifest_checks=sum(p.stat().st_size for p in outputs[:4]),
                  largest_input_bytes=max(e['bytes'] for e in entries),archives_created=0,personal_database_used=False,real_mail_attempts=0,
                  no_source_test_rerun='复验后源码原字节保持，接受收口只新增/同步文档和派生清单，不重复已通过产品测试。',
                  next_story_started=False,git_mutations_performed=False,self_hash_exclusion=checks_path.relative_to(ROOT).as_posix())
    write_json(checks_path, checks)
    final_tracked, final_new = changed_paths(base)
    assert set(complete) == final_tracked | final_new, '最终提交清单遗漏或增加不存在的路径。'
    assert sha(manifest_path) == checks['manifest_sha256']
    assert all(sha(ROOT/e['path']) == e['sha256'] for e in manifest['files'])
    assert not git('diff','--cached','--name-only').strip()
    total = sum((ROOT/p).stat().st_size for p in complete)
    print(json.dumps(dict(changed_files=len(complete),source_files=len(sources),total_delivery_bytes=total,evidence_payload_bytes=payload,
                          final_derived_bytes=sum(p.stat().st_size for p in outputs),source_patch_bytes=manifest['source_patch_bytes'],archives_created=0,
                          accepted_at=decision['accepted_at'],story_status='done',index_empty=True),ensure_ascii=False,indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--round-tag', default='accepted')
    args = parser.parse_args()
    if not re.fullmatch(r'[a-z][a-z0-9-]{0,40}', args.round_tag):
        parser.error('round-tag仅接受小写字母数字和短横线。')
    finalize(args.round_tag)

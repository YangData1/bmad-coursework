"""T-02接受后的准确路径/原字节指纹与源码差异；不写Git索引，不递归封存历史。"""

from datetime import datetime, timedelta, timezone
import difflib
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
BASELINE = 'c448a20bbc70f538f0e40d687d1456eaa6aa5fde'
DESTINATION = ROOT / 'evidence/reviews/T-02/accepted-delivery'
COMMIT_PATHS = 'evidence/acceptance/T-02/commit-paths.txt'
OUTPUTS = ['source.patch', 'documents.patch', 'process.patch', 'verification.json',
           'evidence-index.md', 'files.txt', 'manifest.json']


def git(*args, cwd=ROOT):
    return subprocess.check_output(['git', '-c', 'core.quotePath=false', *args], cwd=cwd, stderr=subprocess.PIPE)


def paths(raw):
    return {p.decode('utf-8') for p in raw.split(b'\0') if p}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def category(path):
    if path.startswith(('backend/', 'frontend/', 'scripts/')) or Path(path).suffix in {'.py', '.js', '.mjs', '.ps1'}:
        return 'source'
    if path.startswith('evidence/'):
        return 'process' if Path(path).suffix == '.csv' else 'evidence'
    return 'documents'


def capture():
    if DESTINATION.exists() or (ROOT / COMMIT_PATHS).exists():
        raise RuntimeError('最终输出已存在，拒绝覆盖；核对新变化后另定新捕获目录。')
    if git('rev-parse', 'HEAD').decode().strip() != BASELINE or git('diff', '--cached', '--name-only').strip():
        raise RuntimeError('HEAD或索引状态已变化，停止捕获。')
    tracked = paths(git('diff', '--name-only', '-z', BASELINE))
    untracked = paths(git('ls-files', '--others', '--exclude-standard', '-z'))
    changed = sorted(tracked | untracked)
    for p in changed:
        if p.startswith('evidence/') and not p.startswith(('evidence/acceptance/T-02/', 'evidence/reviews/T-02/')) and p not in {'evidence/work-sessions.csv', 'evidence/worklog.csv'}:
            raise RuntimeError('无关历史证据发生变化：' + p)
        if p.startswith(('instance/', '.analysis/', '.venv/', 'frontend/dist/', 'frontend/node_modules/')) or Path(p).suffix.lower() in {'.sqlite3', '.bak', '.zip', '.gz'}:
            raise RuntimeError('清单含不应交付的私有数据或归档：' + p)
        if not (ROOT / p).is_file():
            raise RuntimeError('清单含缺失文件：' + p)
    entries = [dict(path=p, kind=category(p), git_state='tracked-modified' if p in tracked else 'untracked-new',
                    bytes=(ROOT/p).stat().st_size, sha256=digest(ROOT/p)) for p in changed]
    if sum(e['bytes'] for e in entries) > 25 * 1024 * 1024:
        raise RuntimeError('当期载荷超过25MiB工具检查阈值，先检查重复范围。')
    reviewed = json.loads((ROOT/'evidence/reviews/T-02/delivery-02/manifest.json').read_text(encoding='utf-8'))
    reviewed_sources = [e for e in reviewed['files'] if e['kind'] == 'source']
    for e in reviewed_sources:
        if digest(ROOT/e['path']) != e['sha256']:
            raise RuntimeError('已评审源码漂移：' + e['path'])
    decision = json.loads((ROOT/'evidence/acceptance/T-02/acceptance-decision.json').read_text(encoding='utf-8'))
    if not decision['acceptance']['accepted'] or not decision['rule_approval']['approved']:
        raise RuntimeError('缺少明确接受或规则批准。')
    if digest(ROOT/'_bmad-output/project-context.md') != decision['rule_approval']['approved_body_sha256']:
        raise RuntimeError('生效规则与完整批准候选不一致。')
    preserved = ['AGENTS.md', '.gitattributes', 'uv.lock', 'frontend/package-lock.json',
                 '_bmad-output/implementation-artifacts/sprint-status.yaml', 'evidence/metrics.csv', 'evidence/issues.csv',
                 'backend/migrations/0001_schema_metadata.sql', 'backend/migrations/0002_registration.sql', 'backend/migrations/0003_membership.sql']
    final_review = json.loads((ROOT/'evidence/reviews/T-02/round-01/workspace-before.json').read_text(encoding='utf-8'))
    for p in preserved:
        # 既有CSV检出可以是CRLF；用评审前原字节指纹及Git内容差异共同核对，不能把它当产品漂移。
        if p in {'evidence/metrics.csv', 'evidence/issues.csv'}:
            if digest(ROOT/p) != final_review['files'][p]['sha256'] or git('diff', BASELINE, '--', p).strip():
                raise RuntimeError('原CSV内容/原字节指纹变化：' + p)
        elif (ROOT/p).read_bytes() != git('show', BASELINE + ':' + p):
            raise RuntimeError('原不变文件漂移：' + p)
    before = (ROOT/'evidence/acceptance/T-02/project-context-before-approved-refresh.md').read_text(encoding='utf-8')
    current = (ROOT/'_bmad-output/project-context.md').read_text(encoding='utf-8')
    if before[before.index('### PC-01'):before.index('## 5.')] != current[current.index('### PC-01'):current.index('## 5.')]:
        raise RuntimeError('PC正文不一致。')
    # 复核评审前已有的T-02证据；已批准更新的操作指南单列，其余原件保持。
    preserved_evidence = []
    for p, expected in final_review['files'].items():
        if p.startswith(('evidence/acceptance/T-02/', 'evidence/reviews/T-02/')) and p != 'evidence/acceptance/T-02/operator-guide.md':
            if digest(ROOT/p) != expected['sha256']:
                raise RuntimeError('原T-02证据漂移：' + p)
            preserved_evidence.append(p)
    DESTINATION.mkdir(parents=True)
    for kind, filename in [('source', 'source.patch'), ('documents', 'documents.patch'), ('process', 'process.patch')]:
        selected = [e['path'] for e in entries if e['kind'] == kind]
        existing = [p for p in selected if p in tracked]
        patch = git('diff', '--no-ext-diff', '--no-color', '--unified=3', BASELINE, '--', *existing) if existing else b''
        for p in selected:
            if p in untracked:
                body = (ROOT/p).read_bytes().decode('utf-8').splitlines(keepends=True)
                patch += ('diff --git a/'+p+' b/'+p+'\nnew file mode 100644\n' +
                          ''.join(difflib.unified_diff([], body, fromfile='/dev/null', tofile='b/'+p))).encode('utf-8')
        (DESTINATION/filename).write_bytes(patch)
    sources = [e for e in entries if e['kind'] == 'source']
    normalized_only = []
    with TemporaryDirectory(prefix='t02-accepted-replay-') as directory:
        replay = Path(directory)
        for e in sources:
            if e['path'] in tracked:
                target = replay/e['path']; target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(git('show', BASELINE + ':' + e['path']))
        for extra in [('--check',), ()]:
            git('-c', 'core.autocrlf=false', '-c', 'core.eol=lf', 'apply', *extra, str(DESTINATION/'source.patch'), cwd=replay)
        for e in sources:
            actual = (replay/e['path']).read_bytes(); expected = (ROOT/e['path']).read_bytes()
            if actual != expected:
                if Path(e['path']).suffix == '.sql' or actual.replace(b'\r\n', b'\n') != expected.replace(b'\r\n', b'\n'):
                    raise RuntimeError('源码补丁重放内容不一致：' + e['path'])
                normalized_only.append(e['path'])
    checks = dict(recorded_at=datetime.now(timezone(timedelta(hours=8))).isoformat(), baseline_commit=BASELINE,
                  accepted=True, accepted_at=decision['accepted_at'], first_review_pass=True,
                  unresolved_product_findings=0, human_check_count=10, business_points=23,
                  reviewed_source_count=len(reviewed_sources), reviewed_sources_unchanged=True,
                  all_current_source_count=len(sources), source_patch_replay=True,
                  source_exact_raw_matches=len(sources)-len(normalized_only), non_sql_lf_equivalent_only=normalized_only,
                  approved_rule_exact=True, pc_verbatim=True, preserved_files=preserved,
                  original_t02_evidence_preserved=preserved_evidence,
                  personal_database_used=False, real_mail_attempts=0, next_task_started=False,
                  no_staged_files=True, archive_created=False, personal_minutes=None)
    (DESTINATION/'verification.json').write_text(json.dumps(checks, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    prefix = DESTINATION.relative_to(ROOT).as_posix()+'/'
    all_paths = sorted(changed + [COMMIT_PATHS] + [prefix+p for p in OUTPUTS])
    (DESTINATION/'files.txt').write_text('\n'.join(all_paths)+'\n', encoding='utf-8')
    (ROOT/COMMIT_PATHS).write_text('\n'.join(all_paths)+'\n', encoding='utf-8')
    evidence = [e for e in entries if e['kind'] in {'evidence', 'process'}]
    lines = ['# T-02最终证据路径/大小/指纹', '', f'完整基线：`{BASELINE}`；当前尚未暂存、提交或推送。', '',
             '只列当期文件，原报告/截图/旧交付内容保留在原路径；不嵌入旧补丁/ZIP或整个evidence正文。', '',
             '| 文件 | 字节 | SHA-256 |', '| --- | ---: | --- |']
    lines += [f"| `{e['path']}` | {e['bytes']} | `{e['sha256']}` |" for e in evidence]
    lines += ['', f"当期原证据/过程载荷共{sum(e['bytes'] for e in evidence):,}字节；独立探针/人工辅助器源码另含source.patch。", '',
              '清单包含所有修改/未跟踪新增及派生输出；manifest不自哈希，其余原字节指纹齐备。',
              '原开发delivery-01/02、独立首轮及所有失败/重测完整保留；本次无ZIP、完整源码快照或分片。']
    (DESTINATION/'evidence-index.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
    derived = [dict(path=prefix+p, bytes=(DESTINATION/p).stat().st_size, sha256=digest(DESTINATION/p)) for p in OUTPUTS if p != 'manifest.json']
    derived += [dict(path=COMMIT_PATHS, bytes=(ROOT/COMMIT_PATHS).stat().st_size, sha256=digest(ROOT/COMMIT_PATHS))]
    manifest = dict(recorded_at=checks['recorded_at'], baseline_commit=BASELINE, branch='main',
                    code_state='T-02已接受；未暂存/提交/推送工作区', files=entries, derived=derived,
                    source_paths=[e['path'] for e in sources], total_file_count=len(all_paths),
                    evidence_payload_bytes=sum(e['bytes'] for e in evidence), input_total_bytes=sum(e['bytes'] for e in entries),
                    self_hash_exclusion=prefix+'manifest.json', exact_source_fingerprints=True,
                    source_patch_newline_equivalence=normalized_only, verification=prefix+'verification.json',
                    archives_created=0, historical_archives_embedded=False)
    (DESTINATION/'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    actual_paths = paths(git('diff', '--name-only', '-z', BASELINE)) | paths(git('ls-files', '--others', '--exclude-standard', '-z'))
    if set(all_paths) != actual_paths:
        raise RuntimeError('最终清单与Git候选集不一致。')
    for e in entries+derived:
        if digest(ROOT/e['path']) != e['sha256']:
            raise RuntimeError('最终输入指纹变化：'+e['path'])
    git('diff', '--check')
    print(json.dumps(dict(files=len(all_paths), source_files=len(sources), reviewed_sources_preserved=len(reviewed_sources),
                          source_patch_bytes=(DESTINATION/'source.patch').stat().st_size,
                          evidence_payload_bytes=manifest['evidence_payload_bytes'], input_total_bytes=manifest['input_total_bytes'],
                          exact_source_replay=not normalized_only, all_paths_match=True, all_hashes_valid=True,
                          accepted=True, business_points=23, no_git_write=True), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    capture()

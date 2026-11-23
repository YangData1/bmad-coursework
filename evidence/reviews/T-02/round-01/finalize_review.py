"""Append review-only process records and verify all other files stayed unchanged."""
from datetime import datetime, timezone, timedelta
from pathlib import Path
import csv
import hashlib
import importlib.metadata
import io
import json
import os
import platform
import sqlite3
import subprocess
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
BASE = 'c448a20bbc70f538f0e40d687d1456eaa6aa5fde'
PREFIX = OUT.relative_to(ROOT).as_posix() + '/'
env = dict(os.environ, GIT_OPTIONAL_LOCKS='0')

def git(*args):
    return subprocess.check_output(['git', '-c', 'core.quotePath=false', *args], cwd=ROOT, env=env, stderr=subprocess.PIPE)

def fingerprint(path):
    data = path.read_bytes()
    return dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())

def write(name, data):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')

def append_csv(path, identity, values):
    raw = path.read_bytes()
    text = raw.decode('utf-8-sig')
    reader = csv.DictReader(io.StringIO(text))
    rows = list(reader)
    if any(all(row[k] == v for k, v in identity.items()) for row in rows):
        raise RuntimeError('Review record already exists; preserve it')
    newline = '\r\n' if '\r\n' in text else '\n'
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=reader.fieldnames, lineterminator=newline)
    writer.writerow(values)
    with path.open('ab') as target:
        if raw and not raw.endswith(b'\n'): target.write(newline.encode())
        target.write(stream.getvalue().encode('utf-8'))
    assert path.read_bytes().startswith(raw)

def main():
    if (OUT / 'final-verification.json').exists(): raise RuntimeError('Preserve prior final verification')
    now = datetime.now(timezone(timedelta(hours=8))).isoformat()
    session = json.loads((OUT / 'review-session.json').read_text(encoding='utf-8'))
    before = json.loads((OUT / 'workspace-before.json').read_text(encoding='utf-8'))
    assert session['session_id'] != session['development_session_id']
    current_before_append = {p: fingerprint(ROOT / p) for p in before['files']}
    assert current_before_append == before['files'], 'Existing file changed during review'
    checks = [json.loads((OUT / (n + '.invocation.json')).read_text(encoding='utf-8'))
              for n in ('backend', 'frontend', 'build', 'runtime', 'independent-probes')]
    assert all(c['exit_code'] == 0 for c in checks)
    probes = json.loads((OUT / 'independent-probes.json').read_text(encoding='utf-8'))
    assert len(probes['cases']) == 12 and all(c['passed'] for c in probes['cases'])
    source_paths = json.loads((OUT / 'input-verification.json').read_text(encoding='utf-8'))['source_paths']
    session.update(observed_to=now, conclusion='本轮通过，未发现需要修改的产品问题；待A人工验收及明确接受',
                   first_review_result='通过（仅T-02准备任务评审，不进入业务首轮通过率）',
                   confirmed_product_findings=0, pc_events_in_reviewed_scope=0, ad_conflicts_in_reviewed_scope=0,
                   checks_run=checks, independent_probe_cases=12, product_changes_by_reviewer=0,
                   human_acceptance=None, specification_status_unchanged='in-review',
                   native_story_key=None, accepted_business_points_unchanged=23,
                   accurate_session_ended_at=None, personal_active_minutes=None, external_wait_minutes=None,
                   on_complete_hook='Resolved during activation: empty; no action',
                   workflow_overrides='Explicit user request overrides subagents, finding quota, extra confirmation checkpoints, automatic patches/status updates and next-task prompts. All review views ran sequentially in this one independent chat.')
    write('review-session.json', session)
    edge = json.loads((OUT / 'runtime/edge-demo/results.json').read_text(encoding='utf-8'))['version']
    command_version = lambda command: subprocess.check_output(command, cwd=ROOT, text=True, env=env).strip()
    frontend = {}
    for package in ('vue', 'vue-router', 'vite', '@vitejs/plugin-vue'):
        frontend[package] = json.loads((ROOT / 'frontend/node_modules' / package / 'package.json').read_text(encoding='utf-8'))['version']
    write('environment.json', dict(recorded_at=now, timezone='Asia/Shanghai', cwd=str(ROOT),
        session_id=session['session_id'], os=platform.platform(), python=sys.version, python_executable=sys.executable,
        sqlite=sqlite3.sqlite_version, packages={p: importlib.metadata.version(p) for p in ('Flask', 'Werkzeug', 'Flask-WTF', 'Waitress', 'pytest', 'click')},
        frontend=frontend, node=command_version(['node', '--version']), npm=command_version(['npm.cmd', '--version']),
        uv=command_version(['uv', '--version']), git=command_version(['git', '--version']),
        powershell=command_version(['pwsh', '-NoProfile', '-Command', '$PSVersionTable.PSVersion.ToString()']),
        edge=edge, head=BASE, branch='main', locks={p: fingerprint(ROOT / p) for p in ('uv.lock', 'frontend/package-lock.json', '.python-version')},
        isolation='test temporary database and MockSMTP; runtime copies only current application/build to temporary .analysis workspace; no personal database or real mail',
        recorded_environment_variables='No secrets or full environment exported', real_smtp_attempts=0))
    append_csv(ROOT / 'evidence/work-sessions.csv', {'session_id': session['session_id']}, dict(
        work_item_id='T-02', story_id='', session_id=session['session_id'],
        session_purpose='T-02首轮新聊天独立顺序评审；指纹/完整差异、隔离复跑及独立反例、问题表和报告，仅记录不修复',
        condition='非实验', started_at='', ended_at='', message_count='',
        evidence_path=PREFIX+'review-session.json;'+PREFIX+'report.md',
        notes='与开发聊天不同，无子agent；266后端/70前端/构建/CLI及正常模式Edge、12组独立检查通过，0项确认产品问题。T-02仍待A本人检查和明确接受，不计点，业务23点不变。可靠观测范围另见review-session；准确聊天起止/个人有效分钟/等待/消息数缺测保持空。无个人库/真实邮件/产品修改/状态或Git索引历史写入。'))
    append_csv(ROOT / 'evidence/worklog.csv', {'entry_id': 'T02-ROUND-01-OBS'}, dict(
        entry_id='T02-ROUND-01-OBS', work_item_id='T-02', story_id='', condition='非实验', entry_kind='active',
        activity='首轮独立顺序评审：原始契约/工作区指纹核对、源码追踪、隔离测试及真实CLI/Edge、反例和评审记录',
        started_at=session['observed_from'], ended_at=now, actual_minutes='', evidence_path=PREFIX+'report.md',
        notes='仅可靠AI协作观测范围，更早读取起点未计时；A个人有效投入与外部等待未分别测量，不将墙钟区间当工时，分钟保持空。准备任务不计故事点；本轮通过不代替人工接受，不开始下一任务。'))
    current_paths = [p.decode('utf-8') for p in git('ls-files', '-c', '-o', '--exclude-standard', '-z').split(b'\0') if p]
    current = {p: fingerprint(ROOT / p) for p in set(current_paths) if not p.startswith(PREFIX) and (ROOT / p).is_file()}
    changed = sorted(p for p in before['files'] if current.get(p) != before['files'][p])
    added = sorted(set(current)-set(before['files']))
    allowed = ['evidence/work-sessions.csv', 'evidence/worklog.csv']
    assert changed == allowed and added == [], (changed, added)
    index_path = Path(git('rev-parse', '--git-path', 'index').decode().strip())
    if not index_path.is_absolute(): index_path = ROOT / index_path
    assert fingerprint(index_path) == before['index'], 'Git index changed'
    assert git('rev-parse', 'HEAD').decode().strip() == BASE
    assert not git('diff', '--cached', '--name-only').strip()
    invariants = []
    invariant_paths = ['AGENTS.md', '_bmad-output/project-context.md', '.gitattributes', 'uv.lock',
                       'frontend/package-lock.json', '_bmad-output/implementation-artifacts/sprint-status.yaml']
    invariant_paths += [p.relative_to(ROOT).as_posix() for p in sorted((ROOT / 'backend/migrations').glob('000[1-3]*.sql'))]
    for p in invariant_paths:
        data = (ROOT / p).read_bytes()
        assert data == git('show', BASE + ':' + p), p
        invariants.append(dict(path=p, **fingerprint(ROOT / p), matches_baseline_blob=True,
                               sql_cr_bytes=data.count(b'\r') if p.endswith('.sql') else None))
    source_unchanged = all(fingerprint(ROOT / p) == before['files'][p] for p in source_paths)
    assert source_unchanged
    whitespace = subprocess.run(['git', 'diff', '--check'], cwd=ROOT, env=env, capture_output=True)
    assert whitespace.returncode == 0, whitespace.stderr.decode('utf-8')
    (OUT / 'git-status-after.txt').write_bytes(git('status', '--porcelain=v1', '--untracked-files=all'))
    final = dict(recorded_at=now, head=BASE, branch=git('branch', '--show-current').decode().strip(),
        original_nonignored_files_checked=len(before['files']), changed_existing_paths=changed,
        new_paths_outside_review_directory=added, process_csv_append_only=True,
        old_evidence_and_delivery_files_unchanged=True, source_files_checked=len(source_paths), source_unchanged=source_unchanged,
        git_index_before=before['index'], git_index_after=fingerprint(index_path), git_index_unchanged=True,
        cached_diff_empty=True, git_diff_check_exit_code=whitespace.returncode, invariants=invariants,
        story_spec_unchanged=True, acceptance_status_unchanged=True, original_issue_metrics_csv_unchanged=True,
        accepted_business_points=23, t02_accepted=False, personal_database_used=False, real_smtp_attempts=0,
        review_product_findings=0, personal_active_minutes=None, external_wait_minutes=None,
        artifacts_created='Review directory and append-only work-sessions/worklog CSV records; ignored frontend build and temporary test/runtime outputs only')
    write('final-verification.json', final)
    files = [dict(path=p.relative_to(ROOT).as_posix(), **fingerprint(p)) for p in sorted(OUT.rglob('*')) if p.is_file() and p.name != 'review-manifest.json']
    write('review-manifest.json', dict(recorded_at=now, files=files,
          process_records=[dict(path=p, **fingerprint(ROOT / p)) for p in allowed],
          self_hash_exclusion=PREFIX+'review-manifest.json', archive_created=False,
          boundary='Lists only this review round and its two append-only process records; original delivery manifest stays unchanged'))
    print(json.dumps({k: v for k, v in final.items() if k not in ('invariants', 'artifacts_created')}, ensure_ascii=False, indent=2))

if __name__ == '__main__': main()

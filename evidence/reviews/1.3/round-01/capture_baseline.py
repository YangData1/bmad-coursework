"""Read-only capture of the actual review inputs; never copies source/evidence payloads."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
from datetime import datetime, timezone, timedelta

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent

def git(*args):
    return subprocess.check_output(['git', '-c', 'core.quotepath=false', *args], cwd=ROOT).decode('utf-8')

def fingerprint(path):
    content = (ROOT / path).read_bytes()
    return {'path': path, 'bytes': len(content), 'sha256': hashlib.sha256(content).hexdigest()}

def main():
    manifest = json.loads((ROOT / 'evidence/reviews/1.3/delivery-01/manifest.json').read_text(encoding='utf-8'))
    statuses = git('status', '--porcelain=v1', '--untracked-files=all')
    changed = sorted(set(git('diff', '--name-only', 'HEAD').splitlines()) | set(git('ls-files', '--others', '--exclude-standard').splitlines()))
    changed = [p for p in changed if not p.startswith('evidence/reviews/1.3/round-01/')]
    current = [fingerprint(p) for p in changed]
    expected = manifest['files'] + manifest['derived']
    mismatches = []
    for item in expected:
        actual = fingerprint(item['path'])
        if any(actual[k] != item[k] for k in ('bytes', 'sha256')):
            mismatches.append({'expected': item, 'actual': actual})
    listed = {i['path'] for i in expected} | {'evidence/reviews/1.3/delivery-01/manifest.json'}
    inputs = sorted(set(['AGENTS.md', '_bmad-output/project-context.md', 'README.md', 'decision-log.md', 'evidence/metrics-protocol.md', 'pyproject.toml', 'uv.lock', 'frontend/package.json', 'frontend/package-lock.json', '.gitattributes'] + [p.relative_to(ROOT).as_posix() for p in (ROOT / '_bmad-output').rglob('*.md') if p.name in {'prd.md', 'amendment-2026-11-21-reapplication.md', 'epics.md', 'ARCHITECTURE-SPINE.md', 'technical-contract.md', 'verification-plan.md', 'local-runbook.md', 'DESIGN.md', 'EXPERIENCE.md', 'sprint-plan.md', 'preparation-tasks.md', 'spec-1-1-email-registration.md', 'spec-1-2-login-logout.md', 'spec-1-3-membership-application.md'}]))
    source_paths = sorted(set(manifest['source_paths']) | {p.relative_to(ROOT).as_posix() for base in ('backend/app', 'backend/migrations', 'frontend/src', 'backend/tests', 'frontend/tests') for p in (ROOT / base).rglob('*') if p.is_file() and p.suffix in ('.py', '.sql', '.js', '.vue', '.css')})
    data = {'observed_at': datetime.now(timezone(timedelta(hours=8))).isoformat(), 'cwd': str(ROOT), 'head': git('rev-parse', 'HEAD').strip(), 'branch': git('branch', '--show-current').strip(), 'session_id': os.environ.get('CODEX_THREAD_ID'), 'scope': '故事1.3独立首轮评审；顺序无子agent；无修复或Git写入', 'working_tree_changes': current, 'delivery_mismatches': mismatches, 'unlisted_worktree_changes': sorted(set(changed)-listed), 'input_fingerprints': [fingerprint(p) for p in inputs], 'source_fingerprints': [fingerprint(p) for p in source_paths], 'manifest_fingerprint': fingerprint('evidence/reviews/1.3/delivery-01/manifest.json'), 'staged_diff_stat': git('diff', '--cached', '--stat'), 'tracked_diff_numstat': git('diff', '--numstat', 'HEAD'), 'snapshot_policy': '仅指纹/基线/测试输出；没有复制源码、旧补丁、ZIP或历史evidence正文'}
    (OUT / 'git-status-before.txt').write_text(statuses, encoding='utf-8')
    (OUT / 'baseline.json').write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({k: data[k] for k in ('observed_at', 'cwd', 'head', 'branch', 'session_id', 'delivery_mismatches', 'unlisted_worktree_changes', 'staged_diff_stat')}, ensure_ascii=False, indent=2))
    print('changed files:', len(current), 'source fingerprints:', len(source_paths))

if __name__ == '__main__':
    main()

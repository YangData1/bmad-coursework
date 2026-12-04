"""Capture evidence before the explicitly authorized documentation closeout."""
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'scripts'))
from administration_manual import workspace, own_process

DOCUMENTS = ['README.md', '_bmad-output/implementation-artifacts/spec-3-1-appoint-administrator.md',
             '_bmad-output/implementation-artifacts/sprint-status.yaml',
             '_bmad-output/implementation-artifacts/epic-3-context.md',
             'decision-log.md', 'evidence/sprints/sprint-2/progress.md']


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, encoding='utf-8').strip()


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    reviewed = json.loads((ROOT / 'evidence/reviews/3.1/fix-001/delivery/manifest.json').read_text(encoding='utf-8'))
    session = ROOT / 'evidence/acceptance/3.1/manual-session-01'
    final_manifest = json.loads((session / 'final-session-manifest.json').read_text(encoding='utf-8'))
    assert all(sha(ROOT / item['path']) == item['sha256'] for item in final_manifest['files'])
    assert all(sha(ROOT / item['path']) == item['sha256'] for item in reviewed['source_files'] + reviewed['build_files'] + reviewed['changes'])
    issue = json.loads((ROOT / 'evidence/reviews/3.1/round-02/findings.json').read_text(encoding='utf-8'))
    assert issue['verdict'] == 'pass-with-reservations' and not issue['new_product_findings']
    assert any(row['id'] == 'R31-01' and row['status'] == 'closed' for row in issue['findings'])
    assert '人工15/15' in (session / 'manual-results.md').read_text(encoding='utf-8')
    manual = workspace()
    assert own_process(manual) is None
    last = json.loads((session / 'final-audit.json').read_text(encoding='utf-8'))
    assert sha(manual / 'instance/app.sqlite3') == last['database_sha256']
    assert git('rev-parse', 'HEAD') == '158e915b3b7ca58f1384b9f9aef3e52a13867cf2'
    assert git('branch', '--show-current') == 'main'
    assert not git('diff', '--cached', '--name-only')
    index = Path(git('rev-parse', '--git-path', 'index'))
    if not index.is_absolute(): index = ROOT / index
    assert sha(index) == last['git_index_sha256']
    protected = json.loads((session / 'preparation-baseline.json').read_text(encoding='utf-8'))['protected_files']
    for folder in [ROOT / 'evidence/acceptance/3.1', ROOT / 'evidence/reviews/3.1']:
        for path in folder.rglob('*'):
            if path.is_file() and OUT not in path.parents:
                protected[path.relative_to(ROOT).as_posix()] = sha(path)
    frozen_spec = (ROOT / DOCUMENTS[1]).read_bytes()
    frozen = frozen_spec.split(b'<frozen-after-approval', 1)[1].split(b'</frozen-after-approval>', 1)[0]
    before = {}
    for name in DOCUMENTS:
        source = ROOT / name
        destination = OUT / 'before-documents' / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open('xb') as stream: stream.write(source.read_bytes())
        before[name] = sha(source)
    record = dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
                  accepted_after_summary=True, user_quote='接受故事3.1',
                  acceptance_observed_at='2026-12-04T14:59:40+08:00', exact_message_at=None,
                  head=git('rev-parse', 'HEAD'), branch=git('branch', '--show-current'),
                  git_index_sha256=sha(index), documents=before, protected_files=protected,
                  frozen_spec_sha256=hashlib.sha256(frozen).hexdigest(),
                  reviewed_manifest_sha256=sha(ROOT / 'evidence/reviews/3.1/fix-001/delivery/manifest.json'),
                  source_files=reviewed['source_files'], build_files=reviewed['build_files'],
                  workspace=str(manual), database_sha256=last['database_sha256'], process=None,
                  product_tests_rerun=False, human_checks=15, human_total=15)
    with (OUT / 'preflight.json').open('x', encoding='utf-8') as stream:
        json.dump(record, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print('Closeout preflight passed; preserved six documents and all prior evidence. No status change yet.')

"""Independent read-only input audit; writes review records only."""
from pathlib import Path
import difflib
import hashlib
import json
import os
import subprocess
import tempfile
from datetime import datetime, timezone, timedelta

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
DELIVERY = ROOT / 'evidence/reviews/T-02/delivery-02'
BASE = 'c448a20bbc70f538f0e40d687d1456eaa6aa5fde'

def git(*args):
    return subprocess.check_output(['git', '-c', 'core.quotePath=false', *args], cwd=ROOT)

def paths(raw):
    return [p.decode('utf-8') for p in raw.split(b'\0') if p]

def fingerprint(path):
    data = path.read_bytes()
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}

def write(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

def main():
    if (OUT / 'input-verification.json').exists():
        raise RuntimeError('Existing audit must be preserved')
    manifest = json.loads((DELIVERY / 'manifest.json').read_text(encoding='utf-8'))
    tracked = set(paths(git('diff', '--name-only', '-z', BASE)))
    new = set(paths(git('ls-files', '--others', '--exclude-standard', '-z')))
    review_prefix = OUT.relative_to(ROOT).as_posix() + '/'
    current = {p for p in tracked | new if not p.startswith(review_prefix)}
    expected = {e['path'] for e in manifest['files'] + manifest['derived']}
    expected.add(manifest['self_hash_exclusion'])
    checked = []
    for entry in manifest['files'] + manifest['derived']:
        actual = fingerprint(ROOT / entry['path'])
        checked.append({'path': entry['path'], 'expected': {k: entry[k] for k in actual},
                        'actual': actual, 'match': all(entry[k] == actual[k] for k in actual)})
    generated = {}
    for kind, name, context in [('source', 'source.patch', 3), ('documents', 'documents.patch', 0)]:
        selected = [e['path'] for e in manifest['files'] if e['kind'] == kind]
        existing = [p for p in selected if p in tracked]
        patch = git('diff', '--no-ext-diff', '--no-color', f'--unified={context}', BASE, '--', *existing)
        for p in selected:
            if p not in new:
                continue
            lines = (ROOT / p).read_text(encoding='utf-8').splitlines(keepends=True)
            patch += ('diff --git a/' + p + ' b/' + p + '\nnew file mode 100644\n' +
                      ''.join(difflib.unified_diff([], lines, fromfile='/dev/null', tofile='b/' + p))).encode('utf-8')
        generated[name] = {'matches_current': patch == (DELIVERY / name).read_bytes(),
                           'bytes': len(patch), 'sha256': hashlib.sha256(patch).hexdigest()}
    all_paths = sorted(set(paths(git('ls-files', '-c', '-o', '--exclude-standard', '-z'))))
    snapshot = {p: fingerprint(ROOT / p) for p in all_paths if not p.startswith(review_prefix) and (ROOT / p).is_file()}
    index = Path(git('rev-parse', '--git-path', 'index').decode().strip())
    if not index.is_absolute():
        index = ROOT / index
    now = datetime.now(timezone(timedelta(hours=8))).isoformat()
    status = git('status', '--porcelain=v1', '--untracked-files=all').decode('utf-8')
    (OUT / 'git-status-before.txt').write_text(status, encoding='utf-8')
    write('workspace-before.json', {'recorded_at': now, 'files': snapshot, 'index': fingerprint(index),
                                   'head': git('rev-parse', 'HEAD').decode().strip()})
    result = {'recorded_at': now, 'baseline': BASE, 'head': git('rev-parse', 'HEAD').decode().strip(),
              'branch': git('branch', '--show-current').decode().strip(), 'manifest': fingerprint(DELIVERY / 'manifest.json'),
              'declared_inputs': len(manifest['files']), 'derived': len(manifest['derived']),
              'raw_fingerprints_checked': len(checked), 'mismatches': [e for e in checked if not e['match']],
              'unexpected_paths': sorted(current - expected), 'missing_paths': sorted(expected - current),
              'files_txt_matches': set((DELIVERY / 'files.txt').read_text(encoding='utf-8').splitlines()) == current,
              'source_paths': manifest['source_paths'], 'patches': generated,
              'cached_diff_empty': not git('diff', '--cached', '--name-only').strip(), 'checks': checked}
    write('input-verification.json', result)
    temp = Path(tempfile.mkdtemp(prefix='t02-review-'))
    (temp / 'source.patch').write_bytes((DELIVERY / 'source.patch').read_bytes())
    (temp / 'documents.patch').write_bytes((DELIVERY / 'documents.patch').read_bytes())
    write('review-session.json', {'review_id': 'T02-ROUND-01', 'session_id': os.environ.get('CODEX_THREAD_ID'),
          'development_session_id': '01a20787-d63a-7e62-8a26-4e3c48de97c2',
          'observed_from': now, 'accurate_session_started_at': None, 'accurate_session_ended_at': None,
          'personal_active_minutes': None, 'external_wait_minutes': None, 'message_count': None,
          'baseline_commit': BASE, 'branch': result['branch'], 'review_mode': 'full',
          'spec_file': '_bmad-output/implementation-artifacts/spec-t-02-bootstrap-head.md',
          'workflow_skill': '.agents/skills/bmad-code-review/SKILL.md',
          'sequential_no_subagents': True, 'workflow_overrides': 'User requires sequential review, no subagents, no finding quota, records only, proceed without extra checkpoints.',
          'temp_diff_file': str(temp / 'source.patch'), 'human_acceptance': None,
          'personal_database_used': False, 'real_smtp_attempts': 0, 'next_task_started': False})
    print(json.dumps({k: v for k, v in result.items() if k not in ('checks', 'source_paths')}, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()

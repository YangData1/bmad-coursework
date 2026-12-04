"""Read-only cross-checks of delivery history, raw O26 traces, and this review's disposable Git/DB artifacts."""
from collections import Counter
import json
from pathlib import Path
import sqlite3
import subprocess
import xml.etree.ElementTree as ET

from review_verify import ROOT, OUT, DELIVERY, read, save, digest, environment

start = read(OUT / 'review-start.json')
scratch = Path(start['scratch']).resolve()
env = environment(scratch)

# Reparse the original JUnit; do not trust its derived d22-results alone.
expected = read(DELIVERY / 'd22-results.json')
history = {}
for label, expected_cases in expected.items():
    cases = []
    for case in ET.parse(DELIVERY / (label + '.xml')).iter('testcase'):
        cases.append(dict(name=case.get('name'), module=case.get('classname'),
            result='failed' if case.find('failure') is not None else 'error' if case.find('error') is not None else 'skipped' if case.find('skipped') is not None else 'passed'))
    command = read(DELIVERY / (label + '-command.json'))
    history[label] = dict(counts=dict(Counter(c['result'] for c in cases)),
        junit_matches_derived_results=cases == expected_cases, returncode=command['returncode'],
        outer_guard=command.get('outer_guard', any('pytest_guard.py' in item for item in command['command'])),
        outer_guard_field_present='outer_guard' in command,
        command=command['command'], cwd=command['cwd'],
        checkout_test_sha256=command['source_sha256'].get('backend\\tests\\test_git_checkout.py'),
        isolation_test_sha256=command['source_sha256'].get('backend\\tests\\test_git_checkout_isolation.py'))
    assert cases == expected_cases
assert history['git-before-01']['counts'] == {'passed': 5, 'failed': 1}
assert history['ordinary-after-02']['counts'] == {'passed': 23}
assert not history['ordinary-after-02']['outer_guard']
assert history['ordinary-after-02']['checkout_test_sha256'] == digest(ROOT / 'backend/tests/test_git_checkout.py')
assert history['ordinary-after-02']['isolation_test_sha256'] == digest(ROOT / 'backend/tests/test_git_checkout_isolation.py')

# All SQL source/blob/checkout files are real retained artifacts of this independent run.
artifacts = []
testroot = scratch / 'ordinary-final/pytest'
for repo in sorted(testroot.glob('*/git')):
    repo = repo.resolve()
    assert repo.is_relative_to(scratch) and not repo.is_relative_to(ROOT)
    assert (repo / '.git/index').is_file()
    entries = subprocess.check_output(['git', '-C', str(repo), 'ls-files', '--stage'], env=env).decode('utf-8')
    checkout = repo.parent / 'checkout'
    sql = {p.name: dict(sha256=digest(p), crlf=p.read_bytes().count(b'\r\n'))
           for p in sorted((checkout / 'backend/migrations').glob('*.sql'))}
    artifacts.append(dict(repository=str(repo), checkout=str(checkout), index_sha256=digest(repo / '.git/index'),
                          index_entries=entries, checkout_sql=sql))
assert len(artifacts) == 6
future = next(p for p in testroot.glob('test_future*/existing.sqlite3'))
backup = next(future.parent.glob('existing.sqlite3.*.bak'))

def schema(path):
    path = path.resolve()
    assert path.is_relative_to(scratch)
    connection = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)
    try:
        return dict(version=connection.execute('PRAGMA user_version').fetchone()[0],
            migrations=connection.execute('SELECT * FROM schema_migrations ORDER BY version').fetchall(),
            probe=connection.execute("SELECT name FROM sqlite_master WHERE name='checkout_probe'").fetchall(),
            quick_check=connection.execute('PRAGMA quick_check').fetchone()[0],
            foreign_key_errors=connection.execute('PRAGMA foreign_key_check').fetchall())
    finally:
        connection.close()

future_schema, backup_schema = schema(future), schema(backup)
assert future_schema['version'] == 9 and backup_schema['version'] == 8
assert future_schema['migrations'][:-1] == backup_schema['migrations']
assert future_schema['probe'] == [('checkout_probe',)] and backup_schema['probe'] == []

# Audit O26 raw traces against the collector and report; this is evidence reuse, no new browser run.
o26 = {}
for mode in ['demo', 'development']:
    folder = DELIVERY / 'o26-capture-03' / mode
    result = read(folder / 'edge/results.json')
    trace = read(folder / 'edge/trace.json')['events']
    counts = Counter(e['event'] for e in trace)
    responses = [e for e in trace if e['event'] == 'context-response']
    live = [e for e in responses if e['injected'] is None]
    fake = [e for e in responses if e['injected'] is not None]
    kinds = Counter(e['kind'] for e in result['observations'])
    native = result['observations'][0]['actual_events']
    real_focus = any(e['event'] == 'focus' and e.get('trusted') for e in native)
    real_blur = any(e['event'] == 'blur' and e.get('trusted') for e in native)
    real_visibility = any(e['event'] == 'visibilitychange' and e.get('trusted') for e in native)
    assert real_focus and real_blur and real_visibility
    assert len(result['observations']) == 12 and len(result['controlled']) == 3
    assert len(responses) == 42 and len(live) == 40 and len(fake) == 2
    assert all(e['status'] == 200 and e['request_id'] and e['cache'] == 'no-store' for e in live)
    assert [(e['injected'], e['status'], e['request_id']) for e in fake] == [
        ('http', 503, 'fictional-o26-http'), ('parse', 200, 'fictional-o26-parse')]
    assert counts['patch-start'] == counts['patch-response'] == counts['patch-released'] == counts['patch-parsed'] == 1
    assert counts['injected-network'] == counts['fetch-error'] == counts['parse-error'] == 1
    assert result['status'] == 'open/root-cause-unknown' and result['natural_root_cause_reproduced'] is False
    assert all(e.get('draft_retained', True) for e in result['observations'])
    assert all(all(e[key] for key in ['failed_closed', 'no_false_notice', 'explicit_retry',
                                      'no_automatic_target', 'saved_version_unchanged']) for e in result['controlled'])
    record = read(folder / 'command.json')
    assert all(digest(ROOT / p) == h for p, h in record['source'].items())
    # No secret names/values are selected; schema inspection below only lists emitted keys.
    trace_keys = sorted({key for event in trace for key in event})
    o26[mode] = dict(trace_entries=len(trace), event_counts=dict(counts), observation_kinds=dict(kinds),
        real_responses=len(live), injected_responses=fake, native_trusted_events=True,
        controlled=result['controlled'], emitted_trace_keys=trace_keys,
        source_hashes_match=True, third_connection_claim=record['third_connection'],
        third_connection_reexecuted_by_reviewer=False,
        status=result['status'], browser=result['version']['product'])

# Original failure fingerprints against the original delivery evidence manifest.
original_manifest = read(ROOT / 'evidence/acceptance/2.6/delivery/evidence-manifest.json')
original_paths = [
    'evidence/acceptance/2.6/runtime-04/development/edge.log',
    'evidence/acceptance/2.6/runtime-04/development/edge/failure.json',
    'evidence/acceptance/2.6/runtime-04/development/edge/second/failure.png',
    'evidence/acceptance/2.6/runtime-04/development/normal.log',
    'evidence/acceptance/2.6/runtime-04/development/vite.log',
]

def records(value):
    if isinstance(value, dict):
        if 'path' in value and 'sha256' in value:
            yield value
        for child in value.values():
            yield from records(child)
    elif isinstance(value, list):
        for child in value:
            yield from records(child)

fingerprints = {f['path'].replace('\\', '/'): f['sha256'] for f in records(original_manifest)}
original = []
for name in original_paths:
    expected_hash = fingerprints.get(name)
    actual_hash = digest(ROOT / name)
    original.append(dict(path=name, sha256=actual_hash, original_manifest_sha256=expected_hash,
                         matches_original_manifest=actual_hash == expected_hash if expected_hash else None))

accepted = read(ROOT / 'evidence/acceptance/3.3/accepted-manifest.json')
accepted_checks = {}
for group in ['source_files', 'build_files', 'accepted_document_files']:
    rows = accepted[group]
    differences = [f['path'] for f in rows if digest(ROOT / f['path']) != f['sha256']]
    accepted_checks[group] = dict(count=len(rows), differences=differences)

save('evidence-audit.json', dict(original_d22_history=history, independent_git_artifacts=artifacts,
     independent_future_schema=future_schema, independent_preupgrade_backup_schema=backup_schema,
     o26_reused_trace_audit=o26, original_o26_failure_fingerprints=original,
     accepted_3_3_fingerprints=accepted_checks))
print(json.dumps(dict(history={k: v['counts'] for k, v in history.items()},
    independent_git_repositories=len(artifacts), independent_versions=[backup_schema['version'], future_schema['version']],
    o26={k: dict(events=v['trace_entries'], real_responses=v['real_responses'], status=v['status']) for k, v in o26.items()},
    original_failures=original, accepted=accepted_checks), ensure_ascii=True))

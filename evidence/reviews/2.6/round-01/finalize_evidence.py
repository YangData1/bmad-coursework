"""Verify review evidence and unchanged delivery; write a non-recursive file manifest."""
import datetime
import hashlib
import json
from pathlib import Path
import re
import subprocess

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

delivery = json.loads((ROOT / 'evidence/acceptance/2.6/delivery/manifest.json').read_text(encoding='utf-8'))
for key in ['source_files', 'build_files', 'changes']:
    for entry in delivery[key]:
        path = ROOT / entry['path']
        assert path.stat().st_size == entry['size'] and digest(path) == entry['sha256'], entry['path']
for entry in json.loads((ROOT / 'evidence/acceptance/2.6/delivery/evidence-manifest.json').read_text(encoding='utf-8')):
    assert digest(ROOT / entry['path']) == entry['sha256'], entry['path']
index = Path(subprocess.check_output(['git', 'rev-parse', '--git-path', 'index'], cwd=ROOT).decode().strip())
if not index.is_absolute():
    index = ROOT / index
assert digest(index) == delivery['git_index_sha256']
assert not subprocess.check_output(['git', 'diff', '--cached', '--name-only'], cwd=ROOT).strip()
findings = json.loads((OUT / 'findings.json').read_text(encoding='utf-8'))
for item in findings['product_findings']:
    for name in item['evidence']:
        assert (OUT / name).is_file(), name
report = (OUT / 'report.md').read_text(encoding='utf-8')
for target in re.findall(r'\]\(([^)]+)\)', report):
    assert (OUT / target).is_file(), target
commands = {}
for label in ['backend', 'frontend', 'recovery', 'build', 'edge', 'focus-editable', 'whitespace']:
    command = json.loads((OUT / (label + '-command.json')).read_text(encoding='utf-8'))
    assert command['returncode'] == 0, label
    assert all(command['source_fingerprints'][e['path']] == e['sha256'] for e in delivery['source_files']), label
    commands[label] = {k: command[k] for k in ['started_at', 'ended_at', 'returncode']}
runtime = json.loads((OUT / 'runtime-01/results.json').read_text(encoding='utf-8'))
assert len(runtime['modes']) == 2
for mode in runtime['modes']:
    assert mode['edge']['passed'] and mode['restart_persistent']
    assert len(mode['edge']['late']) == 4
    recovery = json.loads((OUT / 'runtime-01' / mode['mode'] / 'edge/review-identity-recovery.json').read_text(encoding='utf-8'))
    assert recovery['passed']
verdict = dict(observed_at=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),
               conclusion='changes_requested', product_findings_open=['R26-01'],
               original_identity_root_cause='unknown/open', inherited_deferred_open=['D22-01'],
               backend_passed=788, frontend_passed=461, extra_model_probes_passed=3,
               edge_modes=2, edge_late_scenarios=8, build_matches_delivery=True,
               focus_defect_reproduced=True, focus_reproducer_exit_zero_means_bug_observed=True,
               delivery_source_and_build_and_documents_unchanged=True, acceptance_evidence_unchanged=True,
               index_sha256=digest(index), no_staged_changes=True, commands=commands,
               git_tests_not_run=6, human_acceptance=None, experiment_A_settled=False)
(OUT / 'verification-summary.json').write_text(json.dumps(verdict, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
entries = []
for path in sorted(OUT.rglob('*')):
    if not path.is_file() or path.name == 'manifest.json' or '__pycache__' in path.parts:
        continue
    if path.is_relative_to(OUT / 'empty-npm-config/cache'):
        continue
    entries.append(dict(path=path.relative_to(ROOT).as_posix(), size=path.stat().st_size, sha256=digest(path)))
manifest = dict(baseline=delivery['baseline'], report='evidence/reviews/2.6/round-01/report.md',
                excluded=['empty-npm-config/cache/', '__pycache__/'], files=entries)
(OUT / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps(dict(conclusion=verdict['conclusion'], evidence_files=len(entries), product_unchanged=True,
                      delivery_evidence_unchanged=True, index_unchanged=True), ensure_ascii=False))

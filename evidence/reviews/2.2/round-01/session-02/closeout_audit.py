"""Record review outputs and verify report links without changing delivery/state."""
from pathlib import Path
from datetime import datetime, timezone
from importlib.metadata import version
import hashlib
import json
import re
import sqlite3
import subprocess
import sys

OUT = Path(__file__).parent
ROOT = Path(__file__).resolve().parents[5]
REPORT = OUT.parent / 'report.md'
report_text = REPORT.read_text(encoding='utf-8')
missing = [p for p in re.findall(r'\]\(([^)]+)\)', report_text)
           if not p.startswith(('http:', 'https:', '#')) and not (REPORT.parent / p.split('#')[0]).exists()]
assert not missing, missing
initial = json.loads((OUT / 'scope-audit-initial.json').read_text(encoding='utf-8'))
final = json.loads((OUT / 'scope-audit.json').read_text(encoding='utf-8'))
assert initial['index_sha256'] == final['index_sha256']
assert all(x['matches'] for x in final['checks']) and not final['staged_diff']
for item in json.loads((ROOT / 'evidence/acceptance/2.2/delivery/manifest.json').read_text(encoding='utf-8'))['source_files']:
    assert hashlib.sha256((ROOT / item['path']).read_bytes()).hexdigest() == item['sha256']
result = dict(observed_at=datetime.now(timezone.utc).isoformat(), verdict='changes-required',
              patch=['R22-01', 'R22-02'], defer=['D22-01'], human_acceptance=None,
              tests=dict(backend_passed=599, frontend_passed=314, nfr2_rounds=30,
                         original_git_tests_executed=0, supplemental_git_cases=6,
                         original_runtime_attempts=2, original_runtime_failures=2,
                         diagnostic_runtime_modes=['demo', 'development']),
              python=sys.version, sqlite=sqlite3.sqlite_version,
              packages={n:version(n) for n in ['Flask','Werkzeug','Flask-WTF','waitress','pytest']},
              index_unchanged=True, source_unchanged=True, missing_report_links=missing,
              product_fixed=False, story_state_changed=False, subagents_started=0)
(OUT / 'closeout-audit.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
files = [REPORT] + sorted(p for p in OUT.rglob('*') if p.is_file())
manifest = [dict(path=p.relative_to(OUT.parent).as_posix(),size=p.stat().st_size,
                 sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in files]
(OUT.parent / 'review-manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print('Review report links valid; source/index/state unchanged; manifest records',len(files),'new review files.')

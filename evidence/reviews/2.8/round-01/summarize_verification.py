"""Check the independent command records and machine-readable concurrency trace."""
import collections
from datetime import datetime, timezone, timedelta
from importlib.metadata import version
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
def main():
    sys.stdout.reconfigure(encoding='utf-8')
    records = {}
    for label in ['backend-full-01','frontend-01','build-01','runtime-01']:
        data = json.loads((OUT/(label+'-command.json')).read_text(encoding='utf-8'))
        assert data['returncode'] == 0 and data['before'] == data['after'], label
        records[label] = {k:data[k] for k in ['command','cwd','started_at','ended_at','returncode']}
        records[label]['all_source_and_build_fingerprints_unchanged'] = True
    backend = (OUT/'backend-full-01.log').read_text(encoding='utf-8')
    frontend = (OUT/'frontend-01.log').read_text(encoding='utf-8')
    assert '890 passed' in backend
    assert 'pass 517' in frontend and 'fail 0' in frontend
    nfr = [json.loads(s) for s in re.findall(r'NFR2 (\{[^\n]+\})', backend)]
    assert len(nfr) == 30 and all(r['passed'] for r in nfr)
    counts = collections.Counter(r['category'] for r in nfr)
    assert counts == {'A':10,'B':10,'C':10}
    for r in nfr:
        assert len({t['thread'] for t in r['trace'] if t['phase']=='connected'}) == 2
        connections = {t['connection'] for t in r['trace']}
        assert len(connections)==2 and r['third_connection'] not in connections
    enables = [json.loads(s) for s in re.findall(r'ENABLE_CONCURRENCY (\{[^\n]+\})', backend)]
    assert len(enables) == 6
    for r in enables:
        assert r['third_checked'] and len({t['connection'] for t in r['trace']})==2
        begins = [t['ns'] for t in r['trace'] if t['sql']=='BEGIN IMMEDIATE']
        ends = [t['ns'] for t in r['trace'] if t['sql'] in ['COMMIT','ROLLBACK']]
        assert max(begins) < min(ends)
    assert backend.count('ENABLE_REAL_LOCK_WAIT')==2 and backend.count('ENABLE_REAL_RESET_WAIT')==2
    isolation = json.loads(re.search(r'TEST_ISOLATION (\{[^\n]+\})', backend).group(1))
    assert not isolation['personal_file_or_database_or_network_attempts_blocked']
    runtime = json.loads((OUT/'runtime-01/results.json').read_text(encoding='utf-8'))
    assert len(runtime['modes'])==2 and all(m['edge']['passed'] for m in runtime['modes'])
    result = dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),backend_passed=890,frontend_passed=517,git_six_executed=False,nfr2=dict(counts),enable_overlap_cases=len(enables),actual_lock_wait_cases=2,actual_password_reset_overlap_cases=2,isolation=isolation,commands=records,python=sys.version,sqlite=sqlite3.sqlite_version,packages={k:version(k) for k in ['Flask','Werkzeug','Flask-WTF','waitress','pytest']},node=subprocess.check_output(['node','--version'],text=True).strip(),edge=[m['edge']['version'] for m in runtime['modes']],human_acceptance=None,product_code_fixed=False,story_status_changed=False)
    (OUT/'verification-summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__': main()

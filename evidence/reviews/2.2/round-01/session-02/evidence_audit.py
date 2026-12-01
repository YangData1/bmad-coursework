"""Validate original and independently rerun concurrency records, not passed flags."""
from pathlib import Path
from collections import Counter
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[5]
OUT = Path(__file__).parent
DEV = ROOT / 'evidence/acceptance/2.2'

def audit_rounds(rounds):
    assert Counter(x['category'] for x in rounds) == {'A': 10, 'B': 10, 'C': 10}
    results = []
    for row in rounds:
        trace, responses, saved = row['trace'], row['responses'], row['stored']
        connected = [x for x in trace if x['phase'] == 'connected']
        begins = [x for x in trace if x['phase'] == 'BEGIN IMMEDIATE']
        assert len({x['connection'] for x in connected}) == 2
        assert len({x['thread'] for x in connected}) == 2
        assert row['third_connection'] not in {x['connection'] for x in connected}
        assert len(begins) == 2
        request_overlap = max(x['started_ns'] for x in responses) < min(x['finished_ns'] for x in responses)
        begin_overlap = max(x['ns'] for x in begins) < min(x['finished_ns'] for x in responses)
        assert request_overlap and begin_overlap
        assert max(x['ns'] for x in connected) <= min(x['ns'] for x in begins)
        assert row['file_database'] is True
        wanted = {'A': [201,409], 'B': [409,409], 'C': [201,201]}[row['category']]
        assert sorted(x['status'] for x in responses) == wanted
        assert len(saved) == (2 if row['category'] == 'C' else 1)
        for response in responses:
            assert response['code'] == ('REGISTRATION_CREATED' if response['status'] == 201 else 'REGISTRATION_EXISTS')
            public = response['data']['registration']
            stored = next(x for x in saved if x['id'] == public['id'])
            assert stored['account_id'] == public['account_id'] and stored['server_id'] == row['server_id']
            assert stored['ended_at'] is None and stored['version'] == 1
            assert stored['estimate_kind'] == public['estimate_kind']
            if response['status'] == 201:
                assert stored['estimate_kind'] == ('unknown' if response['actor'] == 1 else 'at')
                assert stored['expected_end_at'] == (None if response['actor'] == 1 else 3786980645123)
        if row['category'] == 'C': assert len({x['account_id'] for x in saved}) == 2
        # Full B prior-row equality and winner serialization are asserted by the actual test.
        results.append(dict(category=row['category'], round=row['round'], statuses=wanted,
                            request_overlap=request_overlap, begin_invocations_overlap=begin_overlap,
                            distinct_clients_connections_third=True, stored_count=len(saved)))
    return results

original = json.loads((DEV / 'nfr2-final.json').read_text(encoding='utf-8'))
log = (OUT / 'backend-regression.log').read_text(encoding='utf-8')
current = [json.loads(line.split('NFR2 ',1)[1]) for line in log.splitlines() if 'NFR2 ' in line]
current_nfr1 = [json.loads(line.split('NFR1 ',1)[1]) for line in log.splitlines() if 'NFR1 ' in line]
assert len(current_nfr1) == 8 and sum(len(x['requests']) for x in current_nfr1) == 48
assert all(x['positive_contact'] and x['positive_registration_id'] for x in current_nfr1)
assert all(y['leaked_fields'] == 0 for x in current_nfr1 for y in x['requests'])
hash_checks = []
for item in json.loads((DEV / 'delivery/evidence-manifest.json').read_text(encoding='utf-8')):
    file = DEV / item['path']
    raw = file.read_bytes()
    hash_checks.append(dict(path=item['path'], matches=len(raw)==item['size'] and hashlib.sha256(raw).hexdigest()==item['sha256']))
assert all(x['matches'] for x in hash_checks)
result = dict(original_nfr2=audit_rounds(original), independent_nfr2=audit_rounds(current),
              nfr1_identities=8, nfr1_requests=48, nfr1_zero_leak=True,
              acceptance_evidence_hashes=hash_checks,
              backend_summary=re.findall(r'\d+ passed in .*', log)[-1])
(OUT / 'evidence-audit.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
(OUT / 'nfr2-independent.json').write_text(json.dumps(current, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
(OUT / 'nfr1-independent.json').write_text(json.dumps(current_nfr1, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print('Original + independent NFR2: 30 rounds each; real overlap/distinct connections/responses/stored content verified.')
print('Independent NFR1: 8 identities / 48 requests, positive controls and zero leakage.')
print('Acceptance evidence files:', len(hash_checks), 'all hashes match.')

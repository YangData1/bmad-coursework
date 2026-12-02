"""Recompute matrix/ordering/round evidence from this review's actual runs."""
from collections import Counter
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent

def read(path):
    return json.loads((OUT / path).read_text(encoding='utf-8'))

def write(path, value):
    (OUT / path).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')

def main():
    log = (OUT / 'backend-focused-02.log').read_text(encoding='utf-8')
    assert '25 passed' in log
    assert '"personal_file_or_database_or_network_attempts_blocked": []' in log
    def extract(prefix):
        return [json.loads(line.split(prefix, 1)[1]) for line in log.splitlines() if prefix in line]
    nfr1 = extract('NFR1_23 ')
    expected = {'anonymous':401, 'none':403, 'pending':403, 'rejected':403, 'revoked':403, 'reapply_pending':403, 'reapply_rejected':403, 'reset':401}
    assert {r['identity'] for r in nfr1} == set(expected)
    for r in nfr1:
        assert len(set(r['positive_ids'])) == 2 and len(r['checks']) == 12
        for c in r['checks']:
            assert c['shared_registrations'] == c['research_groups'] == c['emails'] == 0
            if c['path'].startswith('/api/'):
                assert c['expected'] == c['actual'] == expected[r['identity']]
    write('nfr1-independent.json', nfr1)
    snapshots = extract('SNAPSHOT23 ')
    assert {(r['change'], r['snapshot_first']) for r in snapshots} == {(c, b) for c in ['revoke_reader','reset_reader','create','profile','email'] for b in [True,False]}
    orders = []
    for r in snapshots:
        reader = [t for t in r['traces'] if t['thread'].startswith('reader23')]
        writer = [t for t in r['traces'] if t['thread'].startswith('writer23')]
        readers, writers = {t['connection'] for t in reader}, {t['connection'] for t in writer}
        assert len(readers) == 1 and writers and readers.isdisjoint(writers)
        assert r['third_connection'] not in readers | writers
        assert all(t['sql'] not in ['INSERT','UPDATE','DELETE','REPLACE'] and t['begin'] != 'BEGIN IMMEDIATE' for t in reader)
        first_select = min(t['at_ns'] for t in reader if t['sql'] == 'SELECT')
        write_commit = min(t['at_ns'] for t in writer if t['sql'] == 'COMMIT')
        read_end = max(t['at_ns'] for t in reader if t['sql'] in ['COMMIT','ROLLBACK'])
        assert (first_select < write_commit < read_end) if r['snapshot_first'] else (write_commit < first_select < read_end)
        denied = 403 if r['change'] == 'revoke_reader' else 401 if r['change'] == 'reset_reader' else 200
        assert r['new_read_status'] == denied
        assert r['read_status'] == (200 if r['snapshot_first'] else denied)
        assert r['write_status'] == (201 if r['change'] == 'create' else 200)
        orders.append(dict(change=r['change'], snapshot_first=r['snapshot_first'], first_read_select_ns=first_select, write_commit_call_ns=write_commit, read_end_call_ns=read_end, connection_ids_distinct=True))
    write('snapshots-independent.json', snapshots)
    write('snapshot-order-audit.json', orders)
    rounds = extract('NFR2 ')
    assert len(rounds) == 30 and Counter(r['category'] for r in rounds) == {'A':10,'B':10,'C':10}
    for r in rounds:
        assert r['passed'] and r['file_database']
        connected = [t for t in r['trace'] if t['phase'] == 'connected']
        assert len({t['connection'] for t in connected}) == len({t['thread'] for t in connected}) == 2
        assert r['third_connection'] not in {t['connection'] for t in connected}
        res = r['responses']
        assert max(x['started_ns'] for x in res) < min(x['finished_ns'] for x in res)
        assert max(x['ns'] for x in connected) < min(x['finished_ns'] for x in res)
        statuses = sorted(x['status'] for x in res)
        assert statuses == {'A':[201,409], 'B':[409,409], 'C':[201,201]}[r['category']]
        assert len(r['stored']) == (2 if r['category']=='C' else 1)
        for response in res:
            pub = response['data']['registration']
            saved = next(s for s in r['stored'] if s['id'] == pub['id'])
            assert saved['account_id'] == pub['account_id'] and saved['server_id'] == r['server_id'] and saved['ended_at'] is None
            assert saved['estimate_kind'] == pub['estimate_kind'] and saved['version'] == pub['version']
    write('nfr2-independent.json', rounds)
    frontend = (OUT/'frontend-01.log').read_text(encoding='utf-8')
    assert 'pass 336' in frontend and 'fail 0' in frontend
    modes = []
    for mode in ['demo','development']:
        edge = read(f'runtime-01/{mode}/edge/result.json')
        restart = read(f'runtime-01/{mode}/edge/restart.json')
        assert edge['passed'] and restart['passed'] and restart['plans'] == edge['finalPlans']
        assert len(edge['positives']['third_member']['plans']) == 2 and edge['positives']['third_member']['registration'] is None
        assert Counter(c['identity'] for c in edge['nfr1']) == {i:12 for i in expected}
        for c in edge['nfr1']:
            assert c['shared_registrations'] == c['research_groups'] == c['emails'] == 0
            if 'status' in c:
                assert c['status'] == c['expected'] == expected[c['identity']]
        modes.append(dict(mode=mode, edge=edge['version']['product'], identities=8, nfr1_checks=96, third_member_positive_rows=2, restart_plans_equal=True, checks=edge['checks']))
    prior = read('prior-2-2-runtime-01/results.json')
    assert all(m['restart_persistent'] for m in prior['modes']) and {m['mode'] for m in prior['modes']} == {'demo','development'}
    result = dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(), backend_regression_passed=623, focused_repeat_passed=25, frontend_passed=336, api_nfr1_checks=96, snapshot_orders=10, nfr2_categories={'A':10,'B':10,'C':10}, modes=modes, prior_2_2_modes_restarted=True, counts_not_added=True, human_acceptance=None, git_checkout_six_tests='not executed', D22_01='medium/defer unchanged')
    write('verification-audit.json', result)
    print(json.dumps(result, ensure_ascii=False))

if __name__ == '__main__':
    main()

"""Compare saved business snapshots and complete restoration fingerprints."""
from pathlib import Path
import json
import sys
ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
def read(p): return json.loads(p.read_text(encoding='utf-8'))
def main():
    runtime = ROOT/sys.argv[1]
    rows = []
    for mode in ['demo', 'development']:
        local = runtime/mode; edge = local/'edge'
        disabled = read(edge/'after-disable.json'); enabled = read(edge/'after-enable.json')
        repeated = read(edge/'after-repeat.json'); new = read(edge/'after-new-N.json')
        old_requests = read(edge/'after-old-requests.json'); cycle = read(edge/'after-cycle.json')
        final = read(edge/'final-state.json'); restart = read(edge/'restart-state.json')
        restored_source = read(edge/'restored-source-state.json')
        assert enabled['registrations'] == disabled['registrations']
        assert enabled == repeated and new == old_requests
        assert cycle['registrations'][:len(disabled['registrations'])] == disabled['registrations']
        changed = [k for k in disabled if disabled[k] != enabled[k]]
        assert changed == ['servers'], changed
        changed_servers = [(a,b) for a,b in zip(disabled['servers'],enabled['servers']) if a != b]
        assert len(changed_servers) == 1
        before, after = changed_servers[0]
        assert after == before | dict(enabled=1,version=before['version']+1,updated_at=after['updated_at'])
        assert final == restart == restored_source
        backup = read(local/'backup-restoration.json')
        assert len({backup[k] for k in ['source','backup','restored']}) == 3
        assert backup['full_before'] == backup['full_restored']
        assert backup['full_before']['foreign_keys'] and backup['full_before']['integrity'] == 'ok'
        assert 'WHERE ended_at IS NULL' in backup['full_before']['partial_index']
        assert backup['full_before']['tables']['administration_head']['rows'] == 1
        for name in ['result','restart','restored']:
            assert read(edge/(name+'.json'))['passed']
        for method in ['GET','POST']:
            for failure in ['false','true']:
                for back in ['false','true']:
                    late = read(edge/f'late-{method}-{failure}-{back}.json')
                    assert late['passed'] and late['before'] == late['after']
        assert '退出码：0' in (local/'restored-business.log').read_text(encoding='utf-8')
        rows.append(dict(mode=mode,changed_keys=changed,server_id=after['id'],old_records_preserved=len(disabled['registrations']),late_scenarios=8,full_tables=sorted(backup['full_before']['tables']),restart_and_restore=True,restored_business=True))
    result = dict(runtime=str(runtime),modes=rows,passed=True)
    (OUT/(runtime.name+'-audit.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__ == '__main__': main()

"""Independently inspect actual run traces and original delivery fingerprints."""
from pathlib import Path
import collections
from datetime import datetime, timezone, timedelta
import hashlib
import json
import re
import sqlite3
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent
def read(path):return json.loads(path.read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    logs=(OUT/'backend-all-01.log').read_text(encoding='utf-8')
    def extracts(prefix):
        return [json.loads(line.split(prefix+' ',1)[1]) for line in logs.splitlines() if prefix+' {' in line]
    orders=extracts('UPDATE_ORDER');assert len(orders)==3
    for result in orders:
        events=result['trace']
        begins=[e for e in events if e['sql']=='BEGIN IMMEDIATE'];assert len(begins)==2
        commit=next(e for e in events if e['sql']=='COMMIT' and e['connection']==begins[0]['connection'])
        assert begins[1]['ns']<commit['ns']
        assert begins[0]['connection']!=begins[1]['connection'] and begins[0]['thread']!=begins[1]['thread']
        row=result['third_connection_rows'][0]
        if result['first'] in ['update','end']:
            assert row['end_kind']=='self' and row['ended_by']==row['account_id']
            assert row['ended_at']==row['updated_at'] and row['ended_at']>=row['created_at']
            assert row['version']==(3 if result['first']=='update' else 2)
        else:assert row['version']==2 and row['ended_at'] is None
    nfr1=extracts('UPDATE_NFR1');assert len(nfr1)==8
    assert all(not r['registration'] and not r['group'] and not r['email'] for v in nfr1 for r in v['requests'])
    nfr2=extracts('NFR2');assert len(nfr2)==30 and all(v['passed'] for v in nfr2)
    assert collections.Counter(v['category'] for v in nfr2)==dict(A=10,B=10,C=10)
    manifest=read(ROOT/'evidence/acceptance/2.5/delivery/manifest.json')
    groups={}
    for group in ['source_files','build_files','protected']:
        values=manifest[group];groups[group]=dict(count=len(values),mismatches=[x['path'] for x in values if sha(ROOT/x['path'])!=x['sha256']])
        assert not groups[group]['mismatches']
    evidence=read(ROOT/'evidence/acceptance/2.5/delivery/evidence-manifest.json')
    assert all(sha(ROOT/x['path'])==x['sha256'] for x in evidence)
    versions={}
    for mode in ['demo','development']:
        main=read(OUT/f'runtime-main-01/{mode}/edge/result.json')
        restart=read(OUT/f'runtime-main-01/{mode}/edge/restart.json')
        pending=read(OUT/f'pending-edge-01/{mode}/result.json')
        assert main['passed'] and restart['passed']
        assert len(pending['checks'])==4 and all(x['reproduced'] and x['recoveredAfterRelease'] for x in pending['checks'])
        versions[mode]=main['version']
    commands=[dict(label=p.name,**read(p)) for p in sorted(OUT.glob('*-command.json'))]
    spec=ROOT/'_bmad-output/implementation-artifacts/spec-2-5-update-own-plan.md'
    approval=read(ROOT/'evidence/acceptance/2.5/spec-approval.json')
    frozen=re.search(r'<frozen-after-approval[\s\S]*?</frozen-after-approval>',spec.read_text(encoding='utf-8')).group()
    assert hashlib.sha256(frozen.encode()).hexdigest()==approval['frozen_block_sha256']
    index=Path(subprocess.check_output(['git','rev-parse','--git-path','index'],cwd=ROOT,text=True).strip())
    if not index.is_absolute():index=ROOT/index
    assert sha(index)==manifest['git_index_sha256']
    assert not subprocess.check_output(['git','diff','--cached'],cwd=ROOT).strip()
    report=dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),python=sys.version,sqlite=sqlite3.sqlite_version,
        baseline=manifest['baseline'],head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        index_sha256=sha(index),index_unchanged=True,original_delivery_groups=groups,original_evidence_files_preserved=len(evidence),
        frozen_block_unchanged=True,spec_current_sha256=sha(spec),spec_delivery_sha256=next(x['sha256'] for x in manifest['changes'] if x['path'].endswith('spec-2-5-update-own-plan.md')),
        product_modified_by_reviewer=False,human_acceptance=None,story_status_changed=False,
        backend_passed=730,frontend_existing_passed=423,independent_pending_tests=dict(total=4,failed=4,interpretation='Product regression reproduced; not an infrastructure failure'),
        nfr1_new_entry_identities=8,nfr1_new_entry_requests=32,nfr2_rounds=dict(collections.Counter(x['category'] for x in nfr2)),
        controlled_orders=orders,edge_versions=versions,pending_edge_reproductions=8,commands=commands,
        exclusions=['backend/tests/test_git_checkout.py: six tests not executed; D22-01 medium/defer remains open','No manual acceptance','No real server disable/reenable/management-close/role workflows','No personal database/credentials/real mail/AutoDL'],
        original_specialized_edge_regressions='Reviewed same-fingerprint development evidence for create/shared/end and 40 late-response cases; not independently rerun as separate legacy scripts',
        actual_independent_edge='2.5 complete main flow + both restarts; 8 newly authored pending-target cases',
        remaining_observation='Experiment A remains open until 2026-12-07T19:56:03+08:00; R1-R3 in-progress')
    name='final-evidence-audit.json' if '--final' in sys.argv else 'technical-evidence-audit.json'
    path=OUT/name;assert not path.exists();path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:report[k] for k in ['backend_passed','frontend_existing_passed','nfr2_rounds','pending_edge_reproductions','original_delivery_groups','original_evidence_files_preserved','index_unchanged','frozen_block_unchanged']},ensure_ascii=False))
if __name__=='__main__':main()

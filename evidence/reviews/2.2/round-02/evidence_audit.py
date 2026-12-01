"""Audit observable runtime records and unchanged Git supplements; no test rerun claims."""
from pathlib import Path
from collections import Counter
import hashlib
import json

ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).parent
REPAIR=ROOT/'evidence/acceptance/2.2/repair-01'
def load(p): return json.loads(p.read_text(encoding='utf-8'))
def normalize(p):
    return p.read_text(encoding='utf-8-sig').replace('parents[5]','parents[4]').strip()
old_script=ROOT/'evidence/reviews/2.2/round-01/session-02/git_filter_probe.py'
new_script=REPAIR/'git_filter_supplement.py'
assert normalize(old_script)==normalize(new_script)
git_results=[]
for folder in [old_script.parent,REPAIR]:
    result=load(folder/'git-filter-supplement.json')
    assert result['original_six_tests_executed'] is False
    assert [x['case'] for x in result['cases']]==['protected-true','protected-input','protected-false','unprotected','incoming-crlf','future-crlf']
    for case in result['cases']:
        assert case['passed'] and case['temporary_index_created'] is False
        for item in case['all_migrations']:
            if item['path'].endswith('0009_review_probe.sql'):
                assert case['case']=='future-crlf'
            else:
                assert hashlib.sha256((ROOT/item['path']).read_bytes()).hexdigest()==item['source_sha256']
            if case['attributes']:
                assert item['crlf_count']==0
                if not item['path'].endswith('0009_review_probe.sql'):
                    assert item['source_sha256']==item['blob_sha256']==item['filtered_sha256']
            else:
                assert item['crlf_count']>0 and item['filtered_sha256']!=item['source_sha256']
    git_results.append(dict(path=str((folder/'git-filter-supplement.json').relative_to(ROOT)),six_supplemental_cases=True,
                            original_six_executed=False,all_current_sql_bytes_match=True))

browser=[]
for run in ['runtime-01','runtime-02']:
    results=load(OUT/run/'results.json')
    assert results['personal_database_used'] is False and results['real_mail_attempts']==0
    assert [m['mode'] for m in results['modes']]==['demo','development']
    for mode in results['modes']:
        assert mode['restart_persistent']
        edge=load(OUT/run/mode['mode']/'edge/result.json')
        restart=load(OUT/run/mode['mode']/'edge/restart.json')
        assert edge['passed'] and restart['passed']
        assert any('R22-01' in x for x in edge['checks']) and any('R22-02' in x for x in edge['checks'])
        assert len(edge['nfr1'])==49 and all(x['leaked_fields']==0 for x in edge['nfr1'])
        assert Counter(x['identity'] for x in edge['nfr1'])=={s:7 for s in ['anonymous','none','pending','rejected','revoked','reapply_pending','reapply_rejected']}
        assert restart['persisted']['registration']['id']==edge['first']['id']
        assert restart['persisted']['registration']['account_id']==edge['first']['account_id']
        assert mode['before']['head']==mode['after']['head']
        browser.append(dict(run=run,mode=mode['mode'],version=edge['version']['product'],nfr1_checks=49,
            r22_01_focus_pageshow_retry=True,r22_02_logout_gate_keyboard_login=True,restart_same_registration=True))
prior_nfr=load(ROOT/'evidence/reviews/2.2/round-01/session-02/nfr2-independent.json')
assert Counter(x['category'] for x in prior_nfr)=={'A':10,'B':10,'C':10}
assert all(x['passed'] for x in prior_nfr)
summary=dict(browser=browser,git_supplements=git_results,git_supplement_script_same_except_root_depth=True,
             original_git_six_executed=False,deferred_issue='D22-01 remains open; real checkout-index path not executed',
             prior_nfr2_reused_rounds=30,nfr2_rerun_this_round=False)
(OUT/'evidence-audit.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('2 unmodified runtime executions x 2 modes/restart verified; each mode has 49 NFR1 checks.')
print('Original and repair Git supplements match current SQL and methods; original six remain NOT EXECUTED.')

"""只读取本故事证据/公共源码/Git状态，提取实际矩阵并核对历史/索引保护。"""
from collections import Counter
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / name).read_text(encoding='utf-8'))


def write(name, value):
    (HERE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def main():
    log = (HERE/'backend-regression-01.log').read_text(encoding='utf-8')
    assert '623 passed' in log and '"personal_file_or_database_or_network_attempts_blocked": []' in log
    frontend = (HERE/'frontend-02.log').read_text(encoding='utf-8')
    assert 'pass 336' in frontend and 'fail 0' in frontend
    def records(prefix):
        return [json.loads(line.split(prefix, 1)[1]) for line in log.splitlines() if prefix in line]
    nfr1 = records('NFR1_23 ')
    assert len(nfr1) == 8 and sum(len(r['checks']) for r in nfr1) == 96
    for row in nfr1:
        assert len(row['positive_ids']) == 2
        assert all(c['shared_registrations'] == c['research_groups'] == c['emails'] == 0 for c in row['checks'])
    snapshots = records('SNAPSHOT23 ')
    assert len(snapshots) == 10 and len({(r['change'], r['snapshot_first']) for r in snapshots}) == 10
    nfr2 = records('NFR2 ')
    assert len(nfr2) == 30 and Counter(r['category'] for r in nfr2) == dict(A=10, B=10, C=10)
    assert all(r['passed'] for r in nfr2)
    write('nfr1-api.json', nfr1); write('snapshot-results.json', snapshots); write('nfr2-regression.json', nfr2)
    runtime = read('runtime-02/results.json')
    modes = []
    for mode in ['demo', 'development']:
        edge = read(f'runtime-02/{mode}/edge/result.json')
        restart = read(f'runtime-02/{mode}/edge/restart.json')
        assert edge['passed'] and restart['passed'] and len(edge['nfr1']) == 96
        assert len(set(r['identity'] for r in edge['nfr1'])) == 8
        assert all(r['shared_registrations'] == r['research_groups'] == r['emails'] == 0 for r in edge['nfr1'])
        assert restart['plans'] == edge['finalPlans']
        modes.append(dict(mode=mode, edge=edge['version']['product'], nfr1_checks=96, restart_persistent=True,
                          browser_timezone=edge['browser_timezone'], contrast=edge['contrast']))
    base = read('preflight-baseline.json')
    def git(*args): return subprocess.check_output(['git', *args], cwd=ROOT, stderr=subprocess.PIPE)
    index = Path(git('rev-parse', '--git-path', 'index').decode().strip())
    if not index.is_absolute(): index = ROOT/index
    assert hashlib.sha256(index.read_bytes()).hexdigest() == base['git_index_sha256']
    assert not git('diff', '--cached', '--name-only').strip()
    assert git('rev-parse', 'HEAD').decode().strip() == base['head']
    for item in base['protected']:
        assert hashlib.sha256((ROOT/item['path']).read_bytes()).hexdigest() == item['sha256']
    assert not git('diff', '--name-only', '--', 'AGENTS.md', '_bmad-output/project-context.md',
                   'evidence/acceptance/2.2', 'evidence/reviews/2.2', 'evidence/experiment-a').strip()
    spec = (ROOT/'_bmad-output/implementation-artifacts/spec-2-3-shared-server-plans.md').read_text(encoding='utf-8')
    block = spec.split('<frozen-after-approval', 1)[1].split('</frozen-after-approval>')[0]
    assert hashlib.sha256(block.encode()).hexdigest() == read('spec-approval.json')['frozen_block_sha256']
    manual = read('manual-preflight.json')
    assert manual['passed'] and manual['stopped'] and manual['human_checks'] == []
    write('verification-summary.json', dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
        baseline=base['head'], backend_passed=623, frontend_passed=336, backend_new_story_tests=24,
        nfr1_api_checks=96, snapshot_orders=10, nfr2_rounds=dict(A=10, B=10, C=10), modes=modes,
        protected_count=len(base['protected']), git_index_unchanged=True, old_evidence_unchanged=True,
        approved_frozen_block_unchanged=True, manual_preflight_passed=True, human_acceptance=None,
        independent_review=None, real_mail_attempts=0, personal_database_used=False,
        exclusions=[dict(module='backend/tests/test_git_checkout.py', count=6, status='未执行', issue='D22-01 medium/defer保留')]))
    print('2.3实际矩阵/快照/30轮及两模式、人工环境预检、原证据/冻结块/索引保护核对通过。')


if __name__ == '__main__': main()

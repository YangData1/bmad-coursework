"""人工反馈后的只读核对；仅访问已限定虚构库，不读口令，不发业务请求。"""
from contextlib import closing
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'scripts'))
import end_registration_manual as manual


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True, encoding='utf-8').strip()


def main():
    target = OUT / 'finalcheck.json'
    assert not target.exists(), '旧核对结果不可覆盖'
    before = read('evidence/acceptance/2.4/manual-session-01/preflight.json')
    reviewed = read('evidence/reviews/2.4/round-02/final-state.json')
    manifest = read('evidence/acceptance/2.4/repair-01/delivery/manifest.json')
    assert git('rev-parse', 'HEAD') == before['head'] == reviewed['head'] == manifest['baseline']
    assert git('branch', '--show-current') == before['branch'] == 'main'
    index = Path(git('rev-parse', '--git-path', 'index'))
    if not index.is_absolute():
        index = ROOT / index
    assert sha(index) == before['index_sha256'] == reviewed['index_sha256']
    assert not git('diff', '--cached', '--name-only')
    verified = {}
    for group in ['source_files', 'build_files', 'protected']:
        entries = manifest[group]
        assert all(sha(ROOT / e['path']) == e['sha256'] for e in entries), group
        assert all(e['matches'] for e in reviewed['checks'][group])
        verified[group] = len(entries)
    for filename, expected in manifest['patches'].items():
        assert sha(ROOT / 'evidence/acceptance/2.4/repair-01/delivery' / filename) == expected
    assert sha(ROOT / 'evidence/reviews/2.4/round-02/report.md') == before['review_report_sha256']
    assert sha(ROOT / 'evidence/reviews/2.4/round-02/final-state.json') == before['review_final_state_sha256']
    assert sha(ROOT / 'evidence/acceptance/2.4/repair-01/delivery/manifest.json') == before['source_build_manifest_sha256']
    assert all(sha(ROOT / e['path']) == e['sha256'] for e in reviewed['review_evidence'])
    workspace = manual.workspace()
    assert str(workspace) == before['workspace']
    assert manual.own_process(workspace) is None
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 8024))
    database = workspace / 'instance/app.sqlite3'
    database_before = sha(database)
    with closing(sqlite3.connect(database.as_uri() + '?mode=ro', uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA query_only=ON')
        db.execute('BEGIN')
        assert not db.execute('PRAGMA foreign_key_check').fetchall()
        business = {name: [dict(row) for row in db.execute(sql)] for name, sql in {
            'registrations': 'SELECT * FROM registrations ORDER BY id',
            'servers': 'SELECT * FROM servers ORDER BY id',
            'accounts': 'SELECT id,login_name,membership_status,management_role,auth_version FROM accounts ORDER BY id',
            'head': 'SELECT * FROM administration_head',
        }.items()}
        db.rollback()
    assert sha(database) == database_before
    rows = {r['id']: r for r in business['registrations']}
    assert set(rows) == {1, 2, 3, 4}
    old = read('evidence/acceptance/2.4/manual-session-01/after-user-confirm-01.json')
    assert rows[1] == old['registrations'][0] and rows[2] == old['registrations'][1]
    assert rows[3] == dict(id=3, account_id=2, server_id=1, estimate_kind='unknown',
        expected_end_at=None, change_note='', version=1, created_at=1796227805662,
        updated_at=1796227805662, ended_at=None, end_kind=None, end_reason=None, ended_by=None)
    assert rows[4] == dict(id=4, account_id=2, server_id=2, estimate_kind='unknown',
        expected_end_at=None, change_note='', version=2, created_at=1796227916038,
        updated_at=1796227943001, ended_at=1796227943001, end_kind='self',
        end_reason='本人结束', ended_by=2)
    assert business['servers'] == before['business']['servers']
    assert business['head'] == before['business']['head']
    assert business['accounts'] == before['business']['accounts']
    attachment = Path('C:/Users/A/.codex/attachments/d030f41b-d5ac-4e85-9586-a18c1dae9d91/Pasted text.txt')
    pasted = attachment.read_text(encoding='utf-8-sig')
    submitted, _ = json.JSONDecoder().raw_decode(pasted[pasted.index('{'):])
    assert submitted['workspace'] == str(workspace) and submitted['process'] is None
    assert submitted['business'] == business
    preserved = OUT / 'user-terminal-01.txt'
    assert not preserved.exists()
    preserved.write_bytes(attachment.read_bytes())
    assert sha(index) == before['index_sha256']
    result = dict(observed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
        scope='A已完成M15后的限定虚构库只读与版本核对；不是新一轮产品测试或独立评审',
        head=before['head'], branch='main', verified=verified, patches_verified=manifest['patches'],
        review_evidence_verified=len(reviewed['review_evidence']),
        review_report_unchanged=True, review_final_state_unchanged=True,
        index_sha256=sha(index), index_unchanged=True, staged_files=[],
        working_changes=git('diff', '--name-only').splitlines(),
        untracked=git('ls-files', '--others', '--exclude-standard').splitlines(),
        workspace=str(workspace), workspace_app_migrations_build_match=True,
        process=None, port_8024_bindable=True, database_open_mode='ro + query_only',
        database_sha256_before=database_before, database_sha256_after=sha(database),
        business=business, user_terminal_matches=True, user_terminal_sha256=sha(preserved),
        original_1_and_other_2_full_rows_unchanged=True, new_3_unchanged=True,
        other_target_4_self_preserved=True, head_and_servers_unchanged=True,
        accounts_back_to_original_active_roles=True, private_login_file_read=False,
        personal_database_used=False, write_requests_sent=0, real_mail_attempts=0,
        autodl_operations=0, story_status='review', human_acceptance=None,
        accepted_story_count=12, accepted_points=86)
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: result[k] for k in ['verified', 'review_evidence_verified',
        'process', 'user_terminal_matches', 'original_1_and_other_2_full_rows_unchanged',
        'new_3_unchanged', 'other_target_4_self_preserved', 'story_status', 'human_acceptance']}, ensure_ascii=False))


if __name__ == '__main__':
    main()

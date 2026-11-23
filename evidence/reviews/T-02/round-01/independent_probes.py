"""Review-only counterexamples. All successful prerequisites use original public APIs."""
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from contextlib import contextmanager
from datetime import datetime, timezone, timedelta
from pathlib import Path
from threading import Barrier, Event
import json
import re
import secrets
import smtplib
import sys
from unittest.mock import patch

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
sys.path.insert(0, str(ROOT / 'backend'))
from app import create_app
from app.data.database import opened, transaction
from app.services import administration as service

TABLES = ('accounts', 'membership_applications', 'verified_profiles', 'administration_head', 'email_flows', 'email_challenges')
SOURCE = '独立评审虚构人选；只核对测试申请，不代表现实核对'
GROUP = '独立评审虚构组'
now = lambda: datetime.now(timezone(timedelta(hours=8))).isoformat()
events = []

def forbidden(*a, **k):
    raise AssertionError('Real SMTP is forbidden')

@contextmanager
def isolated():
    with patch.object(smtplib, 'SMTP', forbidden), patch.object(smtplib, 'SMTP_SSL', forbidden):
        app = create_app({'APP_MODE': 'test'})
        try:
            yield app
        finally:
            app.extensions['test_directory'].cleanup()

def post(client, route, payload):
    token = client.get('/api/auth/csrf').json['data']['csrf_token']
    result = client.post('/api/' + route, json=payload, headers={'X-CSRFToken': token})
    assert result.status_code == 200, result.json
    return result.json['data']

def prepare(app, suffix):
    client = app.test_client()
    name, email, platform = 'Review_' + suffix, 'review-' + suffix + '@example.org', 'Fictional_' + suffix
    password = secrets.token_urlsafe(24)
    flow = post(client, 'auth/register/start', dict(login_name=name, email=email, password=password))
    code = re.search(r'验证码：([0-9]{6})', app.extensions['mail'].deliveries[-1]['body']).group(1)
    post(client, 'auth/register/complete', {k: flow[k] for k in ('flow_id', 'flow_token', 'generation', 'submission_version', 'email')} | {'code': code})
    identity = post(client, 'auth/login', dict(identifier=name, password=password))
    post(client, 'me/membership-application', dict(platform_account=platform, research_group=GROUP, expected_version=None))
    return dict(id=identity['account']['account_id'], name=name, platform=platform, client=client)

def initialize(db, person, name=None):
    return service.initialize(db, 'bootstrap', name or person['name'], application_version=1,
        platform_account=person['platform'], research_group=GROUP, verification_source=SOURCE)

def snapshot(path):
    with opened(path) as db:
        return {t: [dict(r) for r in db.execute('SELECT * FROM ' + t + ' ORDER BY 1')] for t in TABLES}

def redacted(state):
    # Full rows are compared in memory. Credentials and flow capabilities are never exported.
    return {t: [{k: v for k, v in row.items() if k not in {'password_hash', 'code_mac', 'flow_token_hash', 'draft_password_hash'}}
                for row in rows] for t, rows in state.items() if t not in {'email_flows', 'email_challenges'}}

def race(round_number):
    with isolated() as app:
        people = [prepare(app, 'a'), prepare(app, 'b')]
        path = app.config['DATABASE_PATH']
        before = snapshot(path)
        barrier = Barrier(2)
        def attempt(person):
            with opened(path) as db:
                entered = []
                db.set_trace_callback(lambda sql: entered.append(now()) if sql == 'BEGIN IMMEDIATE' else None)
                barrier.wait(timeout=10)
                try:
                    result = initialize(db, person)
                    return {'id': person['id'], 'code': 'OK', 'result_id': result['account_id'], 'connection': id(db), 'begin': entered, 'finished': now()}
                except service.BootstrapError as error:
                    return {'id': person['id'], 'code': error.code, 'connection': id(db), 'begin': entered, 'finished': now()}
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(attempt, p) for p in people]
            results = [f.result(timeout=15) for f in futures]
        assert len({r['connection'] for r in results}) == 2
        assert sorted(r['code'] for r in results) == ['HEAD_EXISTS', 'OK']
        assert all(r['begin'] for r in results)
        winner = next(r['id'] for r in results if r['code'] == 'OK')
        loser = next(r['id'] for r in results if r['code'] != 'OK')
        after = snapshot(path)  # New third connection; exact identities and complete row comparisons.
        assert after['administration_head'] == [dict(slot=1, account_id=winner, version=1)]
        for person in people:
            account = next(a for a in after['accounts'] if a['id'] == person['id'])
            old_account = next(a for a in before['accounts'] if a['id'] == person['id'])
            application = next(a for a in after['membership_applications'] if a['account_id'] == person['id'])
            old_app = next(a for a in before['membership_applications'] if a['account_id'] == person['id'])
            profiles = [p for p in after['verified_profiles'] if p['account_id'] == person['id']]
            if person['id'] == loser:
                assert account == old_account and application == old_app and profiles == []
            else:
                assert account == old_account | dict(membership_status='active', management_role='admin')
                assert len(profiles) == 1 and profiles[0]['platform_key'] == person['platform']
                assert profiles[0]['research_group'] == GROUP and profiles[0]['verified_by'] == winner
                assert application == old_app | dict(status='approved', version=2, reviewer_id=winner, reviewed_at=profiles[0]['verified_at'])
        assert after['email_flows'] == before['email_flows'] and after['email_challenges'] == before['email_challenges']
        events.append(dict(case='race-' + str(round_number), results=results, winner=winner, loser=loser,
                           full_winner_loser_rows_checked=True, state=redacted(after), passed=True))

def locked_recheck(case, expected):
    with isolated() as app:
        person, other = prepare(app, 'a'), prepare(app, 'b')
        path = app.config['DATABASE_PATH']
        with opened(path) as db:
            assert service.preview(db, 'bootstrap', person['name'])['account_id'] == person['id']
        entered = Event()
        times = {}
        def waiting():
            with opened(path) as db:
                def trace(sql):
                    if sql == 'BEGIN IMMEDIATE':
                        times['waiter_begin'] = now(); entered.set()
                db.set_trace_callback(trace)
                try:
                    initialize(db, person)
                    return 'OK'
                except service.BootstrapError as error:
                    return error.code
        with ThreadPoolExecutor(max_workers=1) as pool:
            with opened(path) as writer, transaction(writer):
                future = pool.submit(waiting)
                assert entered.wait(10)
                try:
                    future.result(timeout=.05)
                    raise AssertionError('Waiter did not block')
                except TimeoutError:
                    pass
                if case == 'email-consumption': writer.execute('UPDATE email_challenges SET consumed_at=NULL WHERE flow_id IN (SELECT id FROM email_flows WHERE account_id=?)', (person['id'],))
                elif case == 'closed-flow': writer.execute('UPDATE email_flows SET closed_at=NULL WHERE account_id=?', (person['id'],))
                elif case == 'email-binding': writer.execute("UPDATE accounts SET email='changed@example.org',email_key='changed@example.org',email_version=email_version+1 WHERE id=?", (person['id'],))
                elif case == 'application-missing': writer.execute('DELETE FROM membership_applications WHERE account_id=?', (person['id'],))
                elif case == 'application-version': writer.execute('UPDATE membership_applications SET version=version+1 WHERE account_id=?', (person['id'],))
                elif case == 'application-content': writer.execute("UPDATE membership_applications SET proposed_research_group='Changed fixture group' WHERE account_id=?", (person['id'],))
                elif case == 'application-state': writer.execute("UPDATE membership_applications SET status='rejected',reason='review fixture',reviewer_id=?,reviewed_at=1 WHERE account_id=?", (other['id'], person['id']))
                elif case == 'existing-head':
                    writer.execute("UPDATE accounts SET membership_status='active',management_role='admin' WHERE id=?", (other['id'],))
                    writer.execute('INSERT INTO administration_head VALUES(1,?,1)', (other['id'],))
                else: raise AssertionError(case)
                expected_state = {t: [dict(r) for r in writer.execute('SELECT * FROM ' + t + ' ORDER BY 1')] for t in TABLES}
                times['writer_before_commit'] = now()
            actual = future.result(timeout=10)
        assert actual == expected, (case, actual)
        assert snapshot(path) == expected_state
        events.append(dict(case='lock-' + case, expected=expected, actual=actual, times=times,
                           real_lock_wait_observed=True, all_tables_unchanged_after_other_commit=True, passed=True,
                           fixture='Only the invalidating concurrent change uses labelled SQL fixture; initial candidate came through original APIs'))

def extra_guards():
    with isolated() as app:
        person = prepare(app, 'alias')
        path = app.config['DATABASE_PATH']
        with opened(path) as db:
            assert service.preview(db, 'bootstrap', '  rEVIEW_ALIAS  ')['account_id'] == person['id']
            initialize(db, person, '  rEVIEW_ALIAS  ')
            db.execute('DROP TRIGGER head_account_update_guard')
            db.execute("UPDATE accounts SET management_role='member' WHERE id=?", (person['id'],))
        before = snapshot(path)
        with opened(path) as db:
            try:
                initialize(db, person)
                raise AssertionError('Invalid existing head was overwritten')
            except service.BootstrapError as error:
                assert error.code == 'HEAD_EXISTS'
        assert snapshot(path) == before
        events.append(dict(case='normalized-login-and-invalid-existing-head', original_id=person['id'],
                           normalized_login_resolved_original_id=True, invalid_existing_head_refused='HEAD_EXISTS', passed=True))

def main():
    result_path = OUT / 'independent-probes.json'
    if result_path.exists(): raise RuntimeError('Preserve prior probe results')
    for number in range(3): race(number)
    for case, expected in [('email-consumption', 'EMAIL_NOT_VERIFIED'), ('closed-flow', 'EMAIL_NOT_VERIFIED'),
            ('email-binding', 'EMAIL_NOT_VERIFIED'), ('application-missing', 'APPLICATION_REQUIRED'),
            ('application-version', 'APPLICATION_VERSION_CONFLICT'), ('application-content', 'VERIFICATION_MISMATCH'),
            ('application-state', 'APPLICATION_STATE_CONFLICT'), ('existing-head', 'HEAD_EXISTS')]:
        locked_recheck(case, expected)
    extra_guards()
    result = dict(recorded_at=now(), cases=events, real_smtp_attempts=0, personal_database_used=False,
                  human_acceptance=None, changed_product_files=0)
    result_path.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print('Independent review probes:', len(events), 'passed; 3 races, 8 lock rechecks, normalized login and invalid existing head.')

if __name__ == '__main__': main()

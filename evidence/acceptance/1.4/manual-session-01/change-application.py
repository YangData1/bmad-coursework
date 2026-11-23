"""隔离人工前置：倒计时后经真实审核/本人补正API推进申请版本。"""
import argparse
from datetime import datetime, timezone, timedelta
import json
import os
from pathlib import Path
import sqlite3
import sys
import time

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'scripts'))
from verify_review_runtime import checked_workspace, isolated_app
from verify_bootstrap_runtime import clean_env


def now():
    return datetime.now(timezone(timedelta(hours=8))).isoformat()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', type=Path)
    parser.add_argument('--delay', type=int, default=60)
    parser.add_argument('--selfcheck', action='store_true')
    args = parser.parse_args()
    if not 0 <= args.delay <= 180 or (args.delay == 0 and not args.selfcheck):
        parser.error('人工倒计时为1—180秒，0秒仅供隔离自检')
    workspace = checked_workspace(args.workspace or Path(json.loads((HERE / 'environment.json').read_text(encoding='utf-8'))['workspace']))
    database_path = workspace / 'instance/app.sqlite3'
    if not database_path.is_file():
        raise RuntimeError('本轮隔离库不存在，不创建数据库')
    environment = clean_env()
    environment['DATABASE_PATH'] = str(database_path)
    for key in ['DB_BUSY_TIMEOUT_MS', 'COOKIE_SECURE']:
        environment.pop(key, None)
    os.environ.clear()
    os.environ.update(environment)
    private = json.loads((workspace / 'private-login.json').read_text(encoding='utf-8'))
    app = isolated_app(workspace, 'demo')
    clients = {'head': app.test_client(), 'applicant': app.test_client()}
    result = dict(started_at=now(), workspace=str(workspace), account_id=6, selfcheck=args.selfcheck,
                  preparation='仅正常登录/当前审核/本人补正API，无SQL状态fixture，不是本人操作或接受',
                  calls=[], personal_database_used=False, real_mail_attempts=0, human_result=None)
    destination = HERE / 'version-change-events'
    destination.mkdir(exist_ok=True)
    output = destination / (datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.json')

    def call(actor, path, body=None):
        client = clients[actor]
        if body is None:
            response = client.get(path)
        else:
            token = client.get('/api/auth/csrf').json['data']['csrf_token']
            response = client.post(path, json=body, headers={'X-CSRFToken': token})
        payload = response.get_json()
        result['calls'].append(dict(actor=actor, method='GET' if body is None else 'POST',
                                    path=path, status=response.status_code, code=payload['code']))
        if response.status_code != 200:
            raise RuntimeError(f"{actor} {path}: {response.status_code}/{payload['code']}")
        return payload['data']

    try:
        actor = call('head', '/api/auth/login', dict(identifier='Review_主管', password=private['password']))
        if actor['account']['account_id'] != 1 or actor['account']['role'] != 'head':
            raise RuntimeError('必须为本轮T-02合法初始主管理员')
        before = call('head', '/api/management/members/applications/6')
        if (before['account']['login_name'] != 'Review_长字段检查' or before['account']['membership_status'] != 'none'
                or before['application']['status'] != 'pending'):
            raise RuntimeError('ID6当前不是约定的虚构待审核账号，请核对现状')
        result['before'] = before
        version = before['application']['version']
        print(f'目标Review_长字段检查（ID6），当前待审核版本{version}。', flush=True)
        if not args.selfcheck:
            input(f'读完本批说明后按Enter，启动{args.delay}秒倒计时：')
        result['countdown_started_at'] = now()
        print(f'COUNTDOWN_STARTED：{args.delay}秒后正常审核/补正；现在回原Edge填写旧版草稿并等提示。', flush=True)
        time.sleep(args.delay)
        rejected = call('head', '/api/management/members/applications/6/review',
                        dict(expected_version=version, decision='rejected', reason='明确虚构：另一合法审核会话要求补正旧版资料。'))
        result['other_session_rejection'] = rejected
        if rejected['application']['version'] != version + 1 or rejected['application']['status'] != 'rejected':
            raise RuntimeError('另一审核会话结果不符')
        applicant = call('applicant', '/api/auth/login', dict(identifier='Review_长字段检查', password=private['password']))
        if applicant['account']['account_id'] != 6:
            raise RuntimeError('申请人原账号不符')
        result['applicant_read_reason'] = call('applicant', '/api/me/membership-application')
        corrected = call('applicant', '/api/me/membership-application',
                         dict(expected_version=version + 1, platform_account='ManualCorrectedPlatform14',
                              research_group='明确虚构长字段检查课题组（新版补正）'))
        result['corrected'] = corrected
        if corrected['application']['status'] != 'pending' or corrected['application']['version'] != version + 2:
            raise RuntimeError('本人补正未得到新的待审核版本')
        result['head_reads_new_version'] = call('head', '/api/management/members/applications/6')
        database = sqlite3.connect((workspace / 'instance/app.sqlite3').as_uri() + '?mode=ro', uri=True)
        database.row_factory = sqlite3.Row
        try:
            database.execute('BEGIN')
            result['third_connection'] = dict(
                account=dict(database.execute('SELECT id,login_name,membership_status,management_role,auth_version FROM accounts WHERE id=6').fetchone()),
                application=dict(database.execute('SELECT * FROM membership_applications WHERE account_id=6').fetchone()),
                profile_count=database.execute('SELECT count(*) FROM verified_profiles WHERE account_id=6').fetchone()[0],
                head=[dict(row) for row in database.execute('SELECT * FROM administration_head')])
        finally:
            database.close()
        if result['third_connection']['head'] != [dict(slot=1, account_id=1, version=1)]:
            raise RuntimeError('唯一主管理员关系不符')
        result.update(finished_at=now(), outcome='normal-api-preparation-complete')
        with output.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
        print(f'NEW_VERSION_READY：本人已补正为待审核版本{version + 2}。现在在原页点列表同一账号的“核对申请”。', flush=True)
        if sys.platform == 'win32' and not args.selfcheck:
            import winsound
            for _ in range(2):
                winsound.Beep(1000, 400)
                time.sleep(.15)
    except Exception as error:
        result.update(finished_at=now(), outcome='preparation-failed', error=str(error))
        if not output.exists():
            with output.open('x', encoding='utf-8') as stream:
                stream.write(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
        raise


if __name__ == '__main__':
    main()

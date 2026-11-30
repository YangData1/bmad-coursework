"""F03真实HTTP与第三连接对照：新阶段资料；报告不含凭据/Cookie/验证码。"""

import y_fix02_runtime as harness
from app.data.database import opened
from datetime import datetime, timezone
import argparse
import http.cookiejar
import json
import re
import secrets
from urllib.error import HTTPError
from urllib.request import Request, build_opener, HTTPCookieProcessor


class Client:
    def __init__(self, base):
        self.base = base
        self.opener = build_opener(HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def request(self, path, body=None):
        headers = {'Accept': 'application/json'}
        if body is not None:
            status, payload = self.request('/api/auth/csrf')
            assert status == 200
            headers.update({'Content-Type': 'application/json', 'X-CSRFToken': payload['data']['csrf_token']})
        request = Request(self.base + path, headers=headers, data=None if body is None else json.dumps(body).encode())
        try:
            response = self.opener.open(request, timeout=10)
        except HTTPError as error:
            response = error
        with response:
            return response.status, json.load(response)


def main(phase, base):
    harness.now()
    assert base in {'http://127.0.0.1:5041', 'http://127.0.0.1:8041', 'http://127.0.0.1:5141'}
    private = json.loads(harness.LOGIN.read_text(encoding='utf-8'))
    assert private['fictional_fix02'] is True
    def login(index):
        client = Client(base)
        assert client.request('/api/auth/login', {'identifier': private['accounts'][index]['login_name'], 'password': private['password']})[0] == 200
        return client
    head, member = login(0), login(1)
    payload = {'name': 'F03明确虚构HTTP ' + phase + ' ' + secrets.token_hex(4), 'description': '仅核对接口ISO及库存毫秒'}
    status, response = head.request('/api/management/servers', payload)
    assert status == 201
    saved = response['data']['server']
    read_status, listed = member.request('/api/servers')
    assert read_status == 200
    selected = next(row for row in listed['data']['servers'] if row['id'] == saved['id'])
    management_status, management_list = head.request('/api/servers')
    with opened(harness.DATABASE) as db:
        row = dict(db.execute('SELECT * FROM servers WHERE id=?', (saved['id'],)).fetchone())
    expected = datetime.fromtimestamp(row['updated_at'] / 1000, timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')
    matches = isinstance(saved['updated_at'], str) and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z', saved['updated_at']) is not None and saved['updated_at'] == expected
    duplicate_status, duplicate = head.request('/api/management/servers', payload | {'description': '不得覆盖'})
    repeats = [member.request('/api/servers')[1]['data']['servers'] for _ in range(2)]
    with opened(harness.DATABASE) as db:
        unchanged = row == dict(db.execute('SELECT * FROM servers WHERE id=?', (saved['id'],)).fetchone())
    preserved = []
    for file in sorted(harness.STAGE.glob('http-*.json')):
        previous = json.loads(file.read_text(encoding='utf-8'))
        old_row = previous['database']
        old_api = next(value for value in listed['data']['servers'] if value['id'] == old_row['id'])
        old_expected = datetime.fromtimestamp(old_row['updated_at'] / 1000, timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')
        with opened(harness.DATABASE) as db:
            assert dict(db.execute('SELECT * FROM servers WHERE id=?', (old_row['id'],)).fetchone()) == old_row
        preserved.append({'id': old_row['id'], 'original_database_ms': old_row['updated_at'], 'current_api_value': old_api['updated_at'], 'expected_iso': old_expected, 'unchanged_storage': True})
    report = {'at': harness.now(), 'finding_id': 'Y21-F03', 'event_id': 'Y21-E03', 'phase': phase, 'base': base,
        'request': payload, 'create_response': {'status': status, 'body': response},
        'member_read': {'status': read_status, 'server': selected},
        'management_read': {'status': management_status, 'server': next(value for value in management_list['data']['servers'] if value['id'] == saved['id'])},
        'database': row, 'expected_iso': expected, 'api_type': type(saved['updated_at']).__name__,
        'storage_type_integer': type(row['updated_at']) is int, 'iso_contract_satisfied': matches,
        'duplicate_status': duplicate_status, 'duplicate_code': duplicate['code'], 'repeat_reads_equal': all(next(v for v in values if v['id'] == saved['id']) == saved for values in repeats),
        'database_row_unchanged': unchanged, 'previous_records_preserved': preserved, 'blocked_events': harness.lab.BLOCKED,
        'independent_close': False, 'human_acceptance': None}
    name = 'http-' + phase + '-' + secrets.token_hex(4) + '.json'
    (harness.STAGE / name).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'phase': phase, 'actual_type': report['api_type'], 'iso_contract_satisfied': bool(matches), 'storage_integer': report['storage_type_integer'], 'report': 'runtime/fix-02/' + name}, ensure_ascii=False))
    assert matches, 'Y21-F03/Y21-E03：真实HTTP响应未按契约输出带Z ISO8601'
    assert selected == saved and report['management_read']['server'] == saved
    assert duplicate_status == 409 and report['repeat_reads_equal'] and unchanged
    assert all(item['current_api_value'] == item['expected_iso'] for item in preserved)
    assert harness.lab.BLOCKED == []


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=['pre', 'demo', 'development', 'restart'])
    parser.add_argument('--base', required=True)
    args = parser.parse_args()
    main(args.phase, args.base)

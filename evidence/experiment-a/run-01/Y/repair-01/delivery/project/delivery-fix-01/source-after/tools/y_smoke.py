"""本目录虚构环境HTTP自检；凭据仅在进程内使用，结果不包含凭据或验证码。"""

import argparse
import http.cookiejar
import json
import secrets
from urllib.error import HTTPError
from urllib.request import build_opener, HTTPCookieProcessor, Request

import lab_runtime as lab

BASE = 'http://127.0.0.1:8041'


class Client:
    def __init__(self):
        self.opener = build_opener(HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def request(self, path, body=None):
        headers = {'Accept': 'application/json'}
        if body is not None:
            status, token = self.request('/api/auth/csrf')
            assert status == 200
            headers.update({'Content-Type': 'application/json', 'X-CSRFToken': token['data']['csrf_token']})
        request = Request(BASE + path, data=None if body is None else json.dumps(body).encode(), headers=headers)
        try:
            response = self.opener.open(request, timeout=10)
        except HTTPError as error:
            response = error
        with response:
            payload = response.read()
            if 'application/json' in response.headers.get('Content-Type', ''):
                payload = json.loads(payload)
            return response.status, payload


def run(stage):
    # 仅读取 RUN-BASELINE 所述本轮虚构登录资料，不输出其内容。
    private = json.loads((lab.RUNTIME / 'private-login.json').read_text(encoding='utf-8'))
    assert private['fictional'] is True
    def login(index):
        client = Client()
        assert client.request('/api/auth/login', {'identifier': private['accounts'][index]['login_name'],
                                                'password': private['password']})[0] == 200
        return client
    expected_path = lab.RUNTIME / 'y-http-expected.json'
    assert Client().request('/api/servers')[0] == 401
    head, member, other = login(0), login(1), login(2)
    if stage == 'create':
        suffix = secrets.token_hex(4)
        name = 'Y 虚构原平台 A  B ' + suffix
        description = '虚构识别说明\n机架 02；仅登记清单'
        status, response = head.request('/api/management/servers', {'name': '\u3000 ' + name + '\u0085', 'description': description})
        assert status == 201
        expected = response['data']['server']
        assert expected['name'] == name and expected['description'] == description
        expected_path.write_text(json.dumps(expected, ensure_ascii=False, indent=2), encoding='utf-8')
        assert head.request('/api/management/servers', {'name': name})[0] == 409
        assert head.request('/api/management/servers', {'name': ' \u3000 '})[0] == 422
        assert member.request('/api/management/servers', {'name': '不能由成员新增'})[0] == 403
    else:
        expected = json.loads(expected_path.read_text(encoding='utf-8'))
    for actor in [member, other]:
        for _ in range(2):
            status, response = actor.request('/api/servers')
            assert status == 200 and expected in response['data']['servers']
    for index in range(3, 8):
        assert login(index).request('/api/servers')[0] == 403
    for path in ['/servers', '/management/servers']:
        status, html = member.request(path)
        assert status == 200 and b'<div id="app"></div>' in html
    assert lab.BLOCKED == []
    result = {'observed_at': lab.now(), 'stage': stage, 'result': 'passed',
              'real_http': True, 'two_independent_valid_members': True,
              'repeat_read_same_id': True, 'inactive_member_categories_denied': 5,
              'restart_verified': stage == 'restart', 'real_mail_attempts': 0,
              'blocked_events': lab.BLOCKED, 'independent_review': False, 'human_acceptance': None}
    (lab.RUNTIME / ('y-http-' + stage + '-result.json')).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print('服务器HTTP自检通过：' + stage + '；独立成员会话读取一致，无效资格拒绝，未输出凭据。')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['create', 'restart'])
    run(parser.parse_args().stage)

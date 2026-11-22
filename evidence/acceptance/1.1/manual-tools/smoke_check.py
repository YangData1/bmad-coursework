"""只验证人工验收工具装配；不替代A操作或再次宣称故事全量通过。"""

from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

from server import ROOT, create_manual_app

output = Path(sys.argv[1]).resolve()
output.mkdir(parents=True, exist_ok=False)
observed = datetime.now(timezone(timedelta(hours=8)))
state_dir = ROOT / '.analysis' / ('s11-manual-smoke-' + observed.strftime('%Y%m%dT%H%M%S%f'))
result = {'recorded_at': observed.isoformat(), 'kind': '验收工具自检，不是A人工验收',
          'baseline': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
          'checks': [], 'real_mail_sent': False, 'manual_acceptance': None}


def check(condition, message):
    if not condition:
        raise AssertionError(message)
    result['checks'].append(message)


try:
    app = create_manual_app(state_dir)
    client = app.test_client()
    response = client.get('/__manual')
    check(response.status_code == 200, '验收面板可打开')
    rendered = response.get_data(as_text=True)
    csrf = client.get('/api/auth/csrf').get_json()['data']['csrf_token']
    script = re.search(r'<script>([\s\S]+)</script>', rendered).group(1)
    syntax_file = state_dir / 'rendered-panel.js'
    syntax_file.write_text(script, encoding='utf-8')
    syntax = subprocess.run(['node', '--check', str(syntax_file)], capture_output=True, text=True)
    check(syntax.returncode == 0, '面板渲染后的JavaScript语法检查通过')
    check(client.get('/register').status_code == 200, '原Vue注册页由同一隔离应用提供')
    csrf_rejection = client.post('/__manual/control', json={'advance_seconds': 60})
    result['missing_csrf_response'] = {'status': csrf_rejection.status_code,
                                       'code': csrf_rejection.get_json()['code']}
    check(csrf_rejection.status_code == 422 and csrf_rejection.get_json()['code'] == 'CSRF_INVALID',
          '工具控制请求也独立要求CSRF')
    headers = {'X-CSRFToken': csrf}

    def post(path, values):
        return client.post(path, json=values, headers=headers)

    def control(**values):
        reply = post('/__manual/control', values)
        check(reply.status_code == 200, '工具控制生效：' + ','.join(values))

    def begin(name):
        reply = post('/api/auth/register/start', {'login_name': name,
                     'email': name + '@例子。中国', 'password': 'FictionalPassword_01'})
        check(reply.status_code == 200, '虚构IDNA地址进入验证码步骤：' + name)
        return reply.get_json()['data']

    def complete(flow, code):
        return post('/api/auth/register/complete', {key: flow[key] for key in
                    ('flow_id', 'flow_token', 'generation', 'submission_version', 'email')} | {'code': code})

    def state():
        return client.get('/__manual/state').get_json()

    def inbox():
        return state()['audit']['mock_mail'][-1]['test_code']

    control(delay_seconds=0)
    flow = begin('Smoke_01')
    check(inbox() == '001234', '第一封仅模拟验证码包含前导零')
    check(complete(flow, inbox()).get_json()['code'] == 'REGISTERED', '原注册服务使用模拟邮件完成')
    flow = begin('Smoke_02')
    code = inbox()
    control(advance_seconds=600)
    check(complete(flow, code).get_json()['code'] == 'CODE_UNAVAILABLE', '测试时钟推进后原有效期检查拒绝')
    control(mail_state='failed')
    flow = begin('Smoke_03')
    check(flow['send_state'] == 'failed' and inbox() is None, '模拟明确失败不提供可用Mock邮件')
    control(mail_state='unknown')
    flow = begin('Smoke_04')
    check(flow['send_state'] == 'unknown', '模拟提交无确认返回unknown')
    control(interrupt_complete_once=True)
    check(complete(flow, inbox()).status_code == 502, '仅测试响应模拟为空502')
    binding = {key: flow[key] for key in ('flow_id', 'flow_token', 'generation', 'submission_version', 'email')}
    check(post('/api/auth/register/status', binding).get_json()['data']['registered'],
          '模拟丢失可解析响应后可手动核对已保存结果')
    control(mail_configured=False)
    reply = post('/api/auth/register/start', {'login_name': 'Smoke_05',
                 'email': 'smoke05@example.org', 'password': 'FictionalPassword_01'})
    check(reply.get_json()['code'] == 'MAIL_NOT_CONFIGURED', '未配置分支如实拒绝且未假发码')
    audit = state()['audit']
    check(audit['mode'] == 'test' and audit['transport'] == 'MockSMTP' and audit['real_smtp_attempts'] == 0,
          'test临时库与MockSMTP；真实SMTP尝试0')
    check(audit['account_count'] == 2, '仅两个预期完成的虚构账号，独立于真实库')
    check(audit['measurements'] == [], '自检没有冒记A的视口/键盘验收')
    result.update(outcome='passed', real_smtp_attempts=audit['real_smtp_attempts'],
                  mock_mail_count=len(audit['mock_mail']), temporary_account_count=audit['account_count'])
except Exception as error:
    result.update(outcome='failed', failure_type=type(error).__name__, failure=str(error))
    raise
finally:
    result['finished_at'] = datetime.now(timezone(timedelta(hours=8))).isoformat()
    result['tool_sha256'] = {name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
                             for name in ('server.py', 'panel.html', 'smoke_check.py')}
    (output / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))

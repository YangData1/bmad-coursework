"""故事1.1人工验收专用工具。只装配test临时库/MockSMTP，不属于正式应用。"""

import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import smtplib
import sqlite3
import sys
import threading
import time
import uuid

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'backend'))


def create_manual_app(state_dir):
    from flask import jsonify, make_response, render_template_string, request
    from flask_wtf.csrf import generate_csrf
    from app import create_app
    from app.data.database import get_db
    from app.infrastructure.mail import MockSMTP
    from app.services import registration

    state_dir = Path(state_dir).resolve()
    if not state_dir.is_relative_to((ROOT / '.analysis').resolve()):
        raise RuntimeError('人工工具状态必须在项目.analysis中，与真实配置/数据库分开。')
    state_dir.mkdir(parents=True, exist_ok=True)
    guard = threading.RLock()  # 仅保护验收工具元数据，不串行化业务请求。
    options = {'mail_state': 'accepted', 'mail_configured': True, 'offset_ms': 0,
               'delay_seconds': 2, 'interrupt_complete_once': False}
    audit = {'mode': 'test', 'transport': 'MockSMTP', 'real_smtp_attempts': 0,
             'measurements': [], 'mock_mail': [], 'events': [], 'generated_count': 0}

    def save():
        with guard:
            target = state_dir / 'state.json'
            temporary = target.with_name(str(uuid.uuid4()) + '.tmp')
            temporary.write_text(json.dumps({'options': options, 'audit': audit}, ensure_ascii=False, indent=2), encoding='utf-8')
            temporary.replace(target)

    def forbidden_smtp(*_args, **_kwargs):
        with guard:
            audit['real_smtp_attempts'] += 1
            save()
        raise AssertionError('人工验收工具禁止真实SMTP连接')

    smtplib.SMTP = smtplib.SMTP_SSL = forbidden_smtp
    app = create_app({'APP_MODE': 'test'})
    assert isinstance(app.extensions['mail'], MockSMTP)
    assert app.config['WTF_CSRF_ENABLED'] is True

    def clock():
        with guard:
            offset = options['offset_ms']
        return time.time_ns() // 1_000_000 + offset

    def next_test_code(_upper):
        with guard:
            value = (1234 + 4444 * audit['generated_count']) % 1_000_000
            audit['generated_count'] += 1
            return value

    registration.now_ms = clock
    registration.secrets.randbelow = next_test_code

    class ScenarioMail(MockSMTP):
        @property
        def configured(self):
            with guard:
                return options['mail_configured']

        def send(self, *, recipient, subject, body):
            with guard:
                state, delay = options['mail_state'], options['delay_seconds']
            time.sleep(delay)
            if state != 'failed':
                super().send(recipient=recipient, subject=subject, body=body)
            # 这里只显示明确虚构的Mock邮件。真实邮箱配置从未读取。
            mock_code = re.search(r'验证码：([0-9]{6})', body).group(1)
            with guard:
                audit['mock_mail'].append({'recipient': recipient, 'test_code': mock_code if state != 'failed' else None,
                                           'state': state, 'generated_at_ms': clock()})
                save()
            return state

    app.extensions['mail'] = ScenarioMail()
    panel = (Path(__file__).with_name('panel.html')).read_text(encoding='utf-8')

    @app.get('/__manual')
    def manual_panel():
        return render_template_string(panel, csrf=generate_csrf())

    @app.get('/__manual/state')
    def manual_state():
        with guard:
            return jsonify(options=options, audit=audit, server_now_ms=clock())

    @app.post('/__manual/control')
    def manual_control():
        values = request.get_json()
        if not isinstance(values, dict):
            return jsonify(error='工具字段无效'), 422
        with guard:
            if set(values) - {'mail_state', 'mail_configured', 'advance_seconds', 'delay_seconds', 'interrupt_complete_once'}:
                return jsonify(error='不支持的工具字段'), 422
            if 'mail_state' in values:
                if values['mail_state'] not in {'accepted', 'failed', 'unknown'}:
                    return jsonify(error='邮件模拟状态无效'), 422
                options['mail_state'] = values['mail_state']
            if 'mail_configured' in values:
                if type(values['mail_configured']) is not bool:
                    return jsonify(error='配置模拟状态无效'), 422
                options['mail_configured'] = values['mail_configured']
            if 'advance_seconds' in values:
                if values['advance_seconds'] not in {60, 600}:
                    return jsonify(error='仅支持推进60或600秒，不改验证码规则'), 422
                options['offset_ms'] += values['advance_seconds'] * 1000
            if 'delay_seconds' in values:
                if values['delay_seconds'] not in {0, 2, 5}:
                    return jsonify(error='仅支持指定模拟延迟'), 422
                options['delay_seconds'] = values['delay_seconds']
            if 'interrupt_complete_once' in values:
                if type(values['interrupt_complete_once']) is not bool:
                    return jsonify(error='响应模拟状态无效'), 422
                options['interrupt_complete_once'] = values['interrupt_complete_once']
            audit['events'].append({'tool_control': values, 'recorded_at': datetime.now(timezone(timedelta(hours=8))).isoformat()})
            save()
        return jsonify(ok=True)

    @app.post('/__manual/measurement')
    def measurement():
        values = request.get_json()
        fields = {'requested_width', 'requested_height', 'inner_width', 'inner_height', 'ratio', 'visual_scale', 'path'}
        if not isinstance(values, dict) or set(values) != fields:
            return jsonify(error='测量字段无效'), 422
        if values['path'] not in {'/register', '/login', '/setup', '/'}:
            return jsonify(error='不是当期页面'), 422
        with guard:
            audit['measurements'].append({**values, 'recorded_at': datetime.now(timezone(timedelta(hours=8))).isoformat()})
            save()
        return jsonify(ok=True)

    @app.after_request
    def observe_and_simulate(response):
        if request.path.startswith('/__manual'):
            return response
        payload = response.get_json(silent=True) if response.is_json else None
        if request.path.startswith('/api/auth/register/'):
            db = get_db()
            flow_states = [dict(row) for row in db.execute(
                'SELECT f.id,f.target_email,f.current_generation,f.closed_at,c.failed_attempts,'
                'c.send_state,c.expires_at,c.consumed_at,c.invalidated_at '
                'FROM email_flows f LEFT JOIN email_challenges c '
                'ON c.flow_id=f.id AND c.generation=f.current_generation ORDER BY f.id')]
            with guard:
                audit['flow_states'] = flow_states
                audit['account_count'] = db.execute('SELECT count(*) FROM accounts').fetchone()[0]
                audit['events'].append({'path': request.path, 'method': request.method,
                                        'status': response.status_code, 'code': payload.get('code') if payload else None,
                                        'recorded_at': datetime.now(timezone(timedelta(hours=8))).isoformat()})
                if request.path.endswith('/complete') and options['interrupt_complete_once']:
                    options['interrupt_complete_once'] = False
                    audit['events'].append({'simulation': '提交处理后将响应变为空502，页面无法解析；不冒充实际网络断线'})
                    response = make_response('', 502)
                save()
        return response

    audit['database_path'] = str(app.config['DATABASE_PATH'])
    save()
    return app


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8001)
    parser.add_argument('--state-dir', required=True)
    args = parser.parse_args()
    from waitress import serve
    application = create_manual_app(args.state_dir)
    print(f'仅人工模拟验收：http://127.0.0.1:{args.port}/__manual；test临时库/MockSMTP，禁止真实发信。', flush=True)
    serve(application, host='127.0.0.1', port=args.port)

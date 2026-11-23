"""故事1.2隔离运行/人工工具：真实注册虚构账号、临时文件库、强制MockSMTP。"""

import argparse
from datetime import datetime, timezone, timedelta
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from verify_runtime import ROOT, free_port, http, run, server, wait_url

ACCOUNTS = [('Login_甲', 'A.B+X@example.org'), ('Login_乙', 'long.' + 'x'*50 + '@example.org')]
PASSWORD = 'FictionalAuth_甲'  # 仅此工具的虚构测试密码，与个人账号无关。


def worker(port):
    sys.path.insert(0, str(ROOT/'backend'))
    from app import create_app
    from waitress import serve
    app = create_app({'APP_MODE': 'test'})  # 读取个人配置前即隔离；强制MockSMTP/临时库/CSRF。
    app.config['APP_MODE'] = 'bootstrap'  # 与当前无head本人范围一致，不能开放共享/管理。
    client = app.test_client()
    def post(path, payload):
        token = client.get('/api/auth/csrf').json['data']['csrf_token']
        return client.post('/api/auth/register/' + path, json=payload, headers={'X-CSRFToken': token})
    for name, email in ACCOUNTS:
        response = post('start', dict(login_name=name, email=email, password=PASSWORD))
        assert response.status_code == 200
        flow = response.json['data']
        code = re.search(r'验证码：([0-9]{6})', app.extensions['mail'].deliveries[-1]['body']).group(1)
        payload = {k: flow[k] for k in ('flow_id','flow_token','generation','submission_version','email')}
        assert post('complete', payload | {'code': code}).json['code'] == 'REGISTERED'
    print('隔离1.2测试：两账号经真实注册API创建；强制MockSMTP；临时库；关闭后丢弃。', flush=True)
    serve(app, host='127.0.0.1', port=port)


def verify(destination):
    if destination.exists():
        raise RuntimeError('输出目录已存在；请指定新的轮次，保留失败。')
    destination.mkdir(parents=True)
    env = {k:v for k,v in os.environ.items() if not k.startswith('SMTP_') and k not in {'APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY'}}
    env['PYTHONIOENCODING'] = 'utf-8'
    npm = shutil.which('npm.cmd' if os.name == 'nt' else 'npm')
    node = shutil.which('node')
    run([npm,'--prefix','frontend','run','build'], ROOT, env, destination, 'build')
    port, vite_port = free_port(), free_port()
    with server([sys.executable,str(Path(__file__).resolve()),'--worker','--port',str(port)], ROOT, env, destination/'waitress.log'):
        base = f'http://127.0.0.1:{port}'
        wait_url(base+'/api/system/status')
        for page in ['/login','/account','/register']:
            assert http(base+page)[0] == 200
        assert http(base+'/api/me/account')[0] == 401
        assert http(base+'/api/not-delivered')[0] == 404
        run([node,'scripts/verify_auth_edge.mjs',base,str(destination/'waitress-edge')], ROOT, env, destination, 'waitress-edge')
        env['BACKEND_PORT'] = str(port)
        with server([npm,'--prefix','frontend','run','dev','--','--port',str(vite_port)], ROOT, env, destination/'vite.log'):
            vite = f'http://127.0.0.1:{vite_port}'
            wait_url(vite)
            run([node,'scripts/verify_auth_edge.mjs',vite,str(destination/'vite-edge'),'--smoke'], ROOT, env, destination, 'vite-edge')
    result = dict(recorded_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
        baseline_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        code_state='1.2未提交工作区，准确指纹见本轮review manifest',python=sys.version,
        locks={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ['uv.lock','frontend/package-lock.json']},
        checks=['临时库/MockSMTP真实注册两虚构账号','Waitress同源完整Edge操作','Vite代理Edge登录/本人/退出'],
        real_mail_attempts=0,independent_review=False,human_acceptance=None)
    (destination/'runtime-results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output');parser.add_argument('--worker',action='store_true')
    parser.add_argument('--port',type=int,default=8012)
    args=parser.parse_args()
    if args.worker: worker(args.port)
    elif args.output: verify(Path(args.output).resolve())
    else: parser.error('请指定--output新轮次，或--worker启动隔离人工测试工具。')

"""课程虚构演示：新目录准备、查看虚构账号及前台运行；不连接真实邮件。"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import smtplib
import socket
import subprocess
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[1]
MARKER = 'course-demo.json'
NAMES = ['Demo_Head', 'Demo_Admin', 'Demo_Member', 'Demo_Pending']
CONFIG_KEYS = {'APP_MODE', 'SECRET_KEY', 'OTP_HMAC_KEY', 'DATABASE_PATH'}


class DemoError(RuntimeError):
    pass


def clean_env():
    return {k: v for k, v in os.environ.items()
            if not k.upper().startswith(('SMTP_', 'PYTHON')) and k.upper() not in {
                'APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY',
                'COOKIE_SECURE', 'DB_BUSY_TIMEOUT_MS', 'VIRTUAL_ENV', 'UV_PROJECT_ENVIRONMENT'}} | {
                    'PYTHONIOENCODING': 'utf-8', 'PYTHONNOUSERSITE': '1'}


def no_links(path):
    for item in (path, *path.parents):
        if item.is_symlink() or item.is_junction():
            raise DemoError('拒绝符号链接或目录联接，请使用普通本机目录。')


def directory(value, *, new=False):
    path = Path(os.path.abspath(value))
    if str(path).startswith(('\\\\', '//')):
        raise DemoError('拒绝网络路径。')
    no_links(path)
    path = path.resolve()
    if path.is_relative_to(ROOT) or ROOT.is_relative_to(path):
        raise DemoError('演示目录须在源码仓库之外，且不能是仓库祖先。')
    if new and path.exists():
        raise DemoError('演示目录已存在；保留原件，请换全新目录。')
    if new and not path.parent.is_dir():
        raise DemoError('演示目录的父目录须已存在。')
    return path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


REBUILD = '请先运行 npm.cmd --prefix frontend run build；保留原演示目录，再用全新目录prepare。'
RECOVER = '请保留现场，不删除或覆盖原数据；回到源码目录，用全新目录重新prepare。'


def build_inputs():
    files = [ROOT / p for p in ['frontend/index.html', 'frontend/package.json',
        'frontend/package-lock.json', 'frontend/vite.config.js', 'scripts/build_frontend.mjs']]
    for folder in ['frontend/src', 'frontend/public']:
        base = ROOT / folder
        if folder == 'frontend/src' and not base.is_dir():
            raise DemoError('缺少前端源码。' + REBUILD)
        if base.exists():
            no_links(base)
            for p in base.rglob('*'):
                no_links(p)
                if p.is_file():
                    files.append(p)
    for p in files:
        no_links(p)
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in sorted(files)}


def hash_map(value):
    return isinstance(value, dict) and bool(value) and all(
        isinstance(k, str) and isinstance(v, str) and re.fullmatch('[0-9a-f]{64}', v)
        for k, v in value.items())


def verified_frontend_build():
    try:
        marker = ROOT / 'frontend/dist/course-build.json'
        no_links(marker)
        record = json.loads(marker.read_text(encoding='utf-8'))
        if not isinstance(record, dict) or record.get('kind') != 'course-frontend-build' or record.get('version') != 1:
            raise DemoError('前端构建来源记录无效。' + REBUILD)
        if not hash_map(record.get('inputs')) or not hash_map(record.get('outputs')):
            raise DemoError('前端构建来源记录字段无效。' + REBUILD)
        current = build_inputs()
        if record['inputs'] != current:
            raise DemoError('前端源码或构建输入已变化，不能使用旧构建。' + REBUILD)
        outputs = {}
        for p in (ROOT / 'frontend/dist').rglob('*'):
            no_links(p)
            if p.is_file() and p != marker:
                outputs[p.relative_to(ROOT).as_posix()] = digest(p)
        if outputs != record['outputs'] or 'frontend/dist/index.html' not in outputs:
            raise DemoError('前端产物与构建来源记录不符。' + REBUILD)
        return current
    except (OSError, ValueError):
        raise DemoError('前端构建来源记录缺失或损坏。' + REBUILD) from None


def source_files():
    verified_frontend_build()
    files = [ROOT / 'backend/manage.py']
    for folder in ['backend/app', 'backend/migrations', 'frontend/dist']:
        base = ROOT / folder
        if not base.is_dir():
            raise DemoError('缺少应用文件或构建；先按锁安装并构建前端。')
        files.extend(p for p in base.rglob('*') if p.is_file()
                     and '__pycache__' not in p.parts and p.suffix not in {'.pyc', '.pyo'})
    if not (ROOT / 'frontend/dist/index.html').is_file():
        raise DemoError('缺少前端构建，请先 npm.cmd --prefix frontend run build。')
    for p in files:
        no_links(p)
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in sorted(files)}


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def validated(path):
    if not path.is_dir():
        raise DemoError('演示目录不存在，请先prepare。')
    no_links(path)
    for p in path.rglob('*'):
        no_links(p)
    try:
        data = json.loads((path / MARKER).read_text(encoding='utf-8'))
        if not isinstance(data, dict) or not hash_map(data.get('files')) or not hash_map(data.get('frontend_inputs')) or not isinstance(data.get('tool_sha256'), str):
            raise DemoError('演示元数据类型或字段无效。' + RECOVER)
        if data.get('kind') != 'fictional-course-demo' or data.get('state') != 'ready':
            raise DemoError('演示目录未完成准备；保留现场，使用全新目录。')
        files = source_files()
        if data['files'] != files or data['frontend_inputs'] != build_inputs() or data['tool_sha256'] != digest(Path(__file__)):
            raise DemoError('源码/构建版本已变化，请保留原目录并另行prepare。')
        if any(digest(path / p) != h for p, h in files.items()):
            raise DemoError('演示应用文件发生变化，拒绝运行。')
        config = tomllib.loads((path / 'instance/config.toml').read_text(encoding='utf-8'))
        if set(config) != CONFIG_KEYS or config['DATABASE_PATH'] != 'instance/app.sqlite3' or config['APP_MODE'] != 'bootstrap':
            raise DemoError('演示配置不符，拒绝读取其他数据库或邮件配置。')
        if not (path / 'instance/app.sqlite3').is_file():
            raise DemoError('演示数据库缺失。')
        return data
    except (OSError, ValueError, KeyError):
        raise DemoError('演示目录不完整、配置格式或元数据无效。' + RECOVER) from None


def protect(path):
    # 工具进程自身也不读主仓库的个人instance或.env；sqlite仅此虚构库。
    def guard(event, args):
        if event == 'open' and isinstance(args[0], (str, bytes, os.PathLike)):
            p = Path(os.fsdecode(args[0])).resolve()
            if p.is_relative_to(ROOT / 'instance') or p.is_relative_to(ROOT / 'backend/instance') or (p.parent == ROOT and p.name.startswith('.env')):
                raise DemoError('拒绝访问源码仓库的个人材料。')
        if event == 'sqlite3.connect':
            db = path / 'instance/app.sqlite3'
            if str(args[0]) not in {str(db), db.as_uri() + '?mode=rw', db.as_uri() + '?mode=rwc'}:
                raise DemoError('数据库目标不属于本虚构演示。')
        if event == 'smtplib.connect':
            raise DemoError('课程虚构演示禁止真实SMTP。')
    sys.addaudithook(guard)
    def forbidden(*_args, **_kwargs):
        raise DemoError('课程虚构演示禁止真实SMTP。')
    smtplib.SMTP = smtplib.SMTP_SSL = forbidden
    for key in list(os.environ):
        if key.upper().startswith('SMTP_') or key.upper() in {'APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY', 'COOKIE_SECURE', 'DB_BUSY_TIMEOUT_MS', 'PYTHONPATH'}:
            del os.environ[key]


def application(path, mode):
    sys.path.insert(0, str(path / 'backend'))
    from app import create_app
    from app.config import PROJECT_ROOT
    if PROJECT_ROOT.resolve() != path:
        raise DemoError('应用导入根错误。')
    from app.config import ConfigurationError
    from app.data.migrations import MigrationError
    import sqlite3
    try:
        app = create_app({'APP_MODE': mode})
    except ConfigurationError:
        raise DemoError('演示配置无效，不能启动。' + RECOVER) from None
    except (MigrationError, sqlite3.DatabaseError):
        raise DemoError('演示数据库损坏或结构校验失败，不能启动。' + RECOVER) from None
    if app.config['SMTP_CONFIGURED'] or app.config['DATABASE_PATH'] != path / 'instance/app.sqlite3':
        raise DemoError('演示隔离配置错误。')
    return app


class Session:
    def __init__(self, app):
        self.client = app.test_client()

    def request(self, method, route, body=None, expected=200):
        headers = {}
        if method != 'GET':
            headers['X-CSRFToken'] = self.client.get('/api/auth/csrf').json['data']['csrf_token']
        response = self.client.open('/api/' + route, method=method, json=body, headers=headers)
        if response.status_code != expected:
            raise DemoError(f'虚构数据准备失败：{route}，HTTP {response.status_code}。')
        return response.json['data']

    def post(self, route, body, expected=200):
        return self.request('POST', route, body, expected)

    def login(self, name, password):
        return self.post('auth/login', {'identifier': name, 'password': password})['account']


def prepare(path):
    files = source_files()  # 写入前检查源及构建；不复制配置/数据库/历史副本。
    path.mkdir(exist_ok=False)
    write_json(path / MARKER, {'kind': 'fictional-course-demo', 'state': 'preparing'})
    for relative in files:
        target = path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relative, target)
    for command in ['configure-local', 'init-db']:
        result = subprocess.run([sys.executable, '-B', str(path / 'backend/manage.py'), command],
                                cwd=path, env=clean_env(), capture_output=True, text=True, encoding='utf-8')
        if result.returncode:
            raise DemoError(f'{command}失败，已保留未完成目录；未覆盖旧数据。')
        print(result.stdout.strip(), flush=True)
    protect(path)
    app = application(path, 'bootstrap')
    from app.infrastructure.mail import MockSMTP
    app.extensions['mail'] = MockSMTP()
    password = secrets.token_urlsafe(24)
    accounts = []
    for i, name in enumerate(NAMES):
        session = Session(app)
        flow = session.post('auth/register/start', {'login_name': name, 'email': f'fictional-demo-{i}@example.org', 'password': password})
        code = re.search(r'验证码：([0-9]{6})', app.extensions['mail'].deliveries[-1]['body']).group(1)
        session.post('auth/register/complete', {k: flow[k] for k in ['flow_id', 'flow_token', 'generation', 'submission_version', 'email']} | {'code': code})
        account = session.login(name, password)
        session.post('me/membership-application', {'platform_account': f'FictionalDemo{i}', 'research_group': '明确虚构演示组', 'expected_version': None})
        accounts.append(account)
    result = app.test_cli_runner().invoke(args=['bootstrap-head', '--login', NAMES[0],
        '--application-version', '1', '--platform-account', 'FictionalDemo0', '--research-group', '明确虚构演示组',
        '--verification-source', '本工具新建虚构申请；无现实人员核对', '--confirm'])
    if result.exit_code:
        raise DemoError('虚构初始head的原CLI引导失败，保留目录。')
    mock_verifications = len(app.extensions['mail'].deliveries)
    app = application(path, 'demo')
    head = Session(app)
    head.login(NAMES[0], password)
    for i in [1, 2]:
        head.post(f'management/members/applications/{accounts[i]["account_id"]}/review', {'decision': 'approved', 'expected_version': 1, 'reason': ''})
    snap = head.request('GET', f'management/administrators/{accounts[1]["account_id"]}')
    target = snap['target']
    head.post(f'management/administrators/{accounts[1]["account_id"]}/appoint', {
        'expected_head_version': snap['head']['version'], 'expected_revocation_seq': target['revocation_seq'],
        'expected_demotion_seq': target['demotion_seq'], 'expected_membership_status': 'active', 'expected_management_role': 'member'})
    servers = [head.post('management/servers', {'name': name, 'description': '明确虚构；不连接AutoDL、不代表真实资源'}, 201)['server']
               for name in ['虚构演示服务器甲', '虚构演示服务器乙']]
    for name in [NAMES[0], NAMES[2]]:
        session = Session(app)
        session.login(name, password)
        session.post(f'servers/{servers[0]["id"]}/registrations', {'estimate_kind': 'unknown', 'expected_end_at': None}, 201)
    roles = []
    for name in NAMES:
        roles.append({'login_name': name, 'role': Session(app).login(name, password)['role']})
    write_json(path / 'instance/fictional-credentials.json', {'fictional_only': True, 'password': password, 'accounts': roles})
    summary = {'fictional_only': True, 'accounts': roles, 'servers': servers,
               'mock_verifications': mock_verifications, 'real_mail_attempts': 0,
               'head_initialization': '原CLI bootstrap-head', 'writes': '原API/CSRF；无直接业务SQL fixture',
               'normal_runtime_mail': 'unconfigured'}
    write_json(path / 'preparation-summary.json', summary)
    write_json(path / MARKER, {'kind': 'fictional-course-demo', 'state': 'ready', 'files': files,
                             'frontend_inputs': build_inputs(), 'tool_sha256': digest(Path(__file__)), 'fictional_only': True})
    print('虚构演示准备完成：4账号、2服务器、甲上2条共享计划；模拟验证4，真实发信0。')
    print('虚构口令仅在该目录保存；使用credentials命令本机查看，不上传此目录。')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'credentials', 'serve'])
    parser.add_argument('--directory', required=True, type=Path)
    parser.add_argument('--port', type=int, default=8000)
    args = parser.parse_args()
    try:
        path = directory(args.directory, new=args.action == 'prepare')
        if args.action == 'prepare':
            prepare(path)
        elif args.action == 'credentials':
            validated(path)
            value = json.loads((path / 'instance/fictional-credentials.json').read_text(encoding='utf-8'))
            if not isinstance(value, dict) or value.get('fictional_only') is not True or not isinstance(value.get('password'), str) or not isinstance(value.get('accounts'), list):
                raise DemoError('虚构账号元数据无效。' + RECOVER)
            print('仅本机虚构账号；请勿录入公开日志、录屏或交付包。')
            print(json.dumps(value, ensure_ascii=False, indent=2))
        else:
            if not 1024 <= args.port <= 65535:
                raise DemoError('端口须为1024—65535。')
            validated(path)
            protect(path)
            # 提前拒绝占用，不结束其他进程；Waitress仍执行最终独占绑定。
            with socket.socket() as probe:
                if os.name == 'nt':
                    probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                try:
                    probe.bind(('127.0.0.1', args.port))
                except OSError:
                    raise DemoError('端口已占用；保留现有进程，使用--port指定另一空闲端口。') from None
            app = application(path, 'demo')
            from waitress import serve
            print(f'明确虚构课程演示：http://127.0.0.1:{args.port}/login；邮件未配置。Ctrl+C停止本服务。', flush=True)
            serve(app, host='127.0.0.1', port=args.port)
    except KeyboardInterrupt:
        print('课程演示已停止。', flush=True)
        return 0
    except (DemoError, OSError, ValueError) as error:
        print(f'课程演示拒绝：{error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    raise SystemExit(main())

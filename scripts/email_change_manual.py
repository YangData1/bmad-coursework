"""1.8本人检查辅助：仅虚构隔离副本、MockSMTP，人工反馈始终另记。"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from verify_runtime import ROOT, flags, free_port, server, wait_url
from verify_bootstrap_runtime import clean_env
from verify_email_change_runtime import prepare, state, serve, checked_workspace

LOCATION = ROOT / '.analysis/email-change-manual-location.json'


def workspace():
    location = json.loads(LOCATION.read_text(encoding='utf-8'))
    path = checked_workspace(Path(location['workspace']))
    for folder in ['backend/app', 'backend/migrations', 'frontend/dist']:
        def hashes(base):
            return {p.relative_to(base).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in (base / folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
        if hashes(ROOT) != hashes(path):
            raise RuntimeError('源码/构建与隔离副本不一致，请另prepare；旧副本保留。')
    return path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['prepare', 'start', 'status', 'open-login', 'open-inbox', 'open-browser', 'smoke'])
    p.add_argument('--profile', choices=['head', 'member', 'target'], default='member')
    p.add_argument('--port', type=int, default=8018); p.add_argument('--output')
    args = p.parse_args()
    if args.action == 'prepare':
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        output = Path(args.output).resolve() if args.output else ROOT / '.analysis' / ('email-change-manual-' + stamp)
        if not (output.is_relative_to(ROOT / 'evidence/acceptance/1.8') or output.is_relative_to(ROOT / '.analysis')):
            raise RuntimeError('只允许本故事证据或.analysis下的新目录。')
        output.mkdir(parents=True, exist_ok=False)
        path = ROOT / '.analysis' / ('review-isolated-email-change-manual-' + stamp)
        prepare(path, output)
        LOCATION.write_text(json.dumps(dict(workspace=str(path), preparation_output=str(output)), ensure_ascii=False), encoding='utf-8')
        (output / 'preparation.json').write_text(json.dumps(dict(observed_at=datetime.now(timezone.utc).isoformat(),
            initial=state(path), setup='正式原API/CLI及审核；未撤销/换邮箱', real_mail_attempts=0,
            mock_registration_deliveries=5, human_acceptance=None), ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print('虚构隔离前置准备完成；真实邮件0。原口令只在本机open-login查看，所有换邮箱及撤销留待本人操作。')
        return
    path = workspace()
    if args.action in {'open-login', 'open-inbox'}:
        file = path / ('private-login.json' if args.action == 'open-login' else 'private-email-change-inbox.json')
        if not file.exists():
            raise RuntimeError('尚无Mock邮件，请先在隔离P05获取验证码。')
        # 仅本人显式执行才打开；新生成工具口令/虚构验证码不打印到证据。
        subprocess.Popen(['notepad.exe', str(file)], cwd=ROOT)
    elif args.action == 'open-browser':
        edge = next((x for x in [Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'), Path('C:/Program Files/Microsoft/Edge/Application/msedge.exe')] if x.is_file()), None)
        if edge is None: raise RuntimeError('未找到稳定Edge。')
        subprocess.Popen([str(edge), '--no-first-run', '--no-default-browser-check', f'--user-data-dir={path / ("edge-manual-" + args.profile)}',
                          f'http://127.0.0.1:{args.port}/login'], cwd=ROOT)
    elif args.action == 'status':
        print(json.dumps(state(path), ensure_ascii=False, indent=2))
    elif args.action == 'smoke':
        output = Path(args.output).resolve()
        if not output.is_relative_to(ROOT / 'evidence/acceptance/1.8'):
            raise RuntimeError('smoke只允许本故事新证据目录。')
        output.mkdir(parents=True, exist_ok=False)
        before = state(path); port = free_port()
        command = [sys.executable, str(Path(__file__).resolve()), 'start', '--port', str(port)]
        with server(command, ROOT, clean_env(), output / 'server.log'):
            wait_url(f'http://127.0.0.1:{port}/api/system/status')
        assert state(path) == before
        (output / 'results.json').write_text(json.dumps(dict(normal_demo_started=True, business_unchanged=True,
             real_mail_attempts=0, human_acceptance=None), ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print('隔离副本启动smoke通过；未更换邮箱/撤销，不是本人验收。')
    else:
        print(f'仅虚构隔离库/MockSMTP：http://127.0.0.1:{args.port}/login 。当前进程直接运行服务，Ctrl+C停止；重启沿用同库。', flush=True)
        # 不再包一层等待子进程，Ctrl+C交给当前Waitress进程处理。
        try: serve(path, 'demo', args.port)
        except KeyboardInterrupt: print('本次隔离服务已停止。')


if __name__ == '__main__': main()

"""2.2本人检查工具：新虚构副本、MockSMTP、已验证指纹和限定进程启停。"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from verify_runtime import ROOT, wait_url, flags
from verify_bootstrap_runtime import clean_env
from verify_usage_registration_runtime import prepare, serve, state, checked_workspace

LOCATION = ROOT / '.analysis/usage-registration-manual-location.json'


def workspace(*, check_fingerprint=True):
    location = json.loads(LOCATION.read_text(encoding='utf-8'))
    path = checked_workspace(Path(location['workspace']))
    for folder in (['backend/app', 'backend/migrations', 'frontend/dist'] if check_fingerprint else []):
        def fingerprint(base):
            return {file.relative_to(base).as_posix(): hashlib.sha256(file.read_bytes()).hexdigest()
                    for file in (base / folder).rglob('*') if file.is_file() and '__pycache__' not in file.parts}
        if fingerprint(ROOT) != fingerprint(path):
            raise RuntimeError('源码/构建与当前工作区不一致；旧副本保持，请另prepare新副本。')
    return path


def own_process(path):
    saved = path / 'usage-process.json'
    if not saved.exists(): return None
    value = json.loads(saved.read_text(encoding='utf-8'))
    pid = value['pid']
    if type(pid) is not int or pid < 1: raise RuntimeError('进程记录无效')
    result = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
        f'[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new(); Get-CimInstance Win32_Process -Filter "ProcessId = {pid}" | Select-Object ProcessId,CommandLine | ConvertTo-Json -Compress'],
        capture_output=True, text=True, encoding='utf-8', errors='replace', **flags())
    if result.returncode: raise RuntimeError('未能核对进程，拒绝盲目停止')
    if not result.stdout.strip(): return None
    current = json.loads(result.stdout)
    command = current.get('CommandLine') or ''
    if str(Path(__file__).resolve()) not in command or str(path) not in command or '--worker' not in command:
        raise RuntimeError('PID已不属于本副本，拒绝停止')
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'start', 'stop', 'status', 'open-login', 'open-browser'])
    parser.add_argument('--port', type=int, default=8022)
    parser.add_argument('--profile', choices=['head', 'member', 'other', 'pending'], default='member')
    parser.add_argument('--worker', action='store_true')
    parser.add_argument('--workspace', type=Path)
    args = parser.parse_args()
    if args.worker:
        if args.action != 'start' or args.workspace is None: raise RuntimeError('无效worker')
        serve(checked_workspace(args.workspace), 'demo', args.port)
        return
    if args.action == 'prepare':
        if LOCATION.exists():
            prior = checked_workspace(Path(json.loads(LOCATION.read_text(encoding='utf-8'))['workspace']))
            if own_process(prior): raise RuntimeError('先停止本故事旧副本，不覆盖运行记录。')
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        output = ROOT / '.analysis' / ('usage-manual-preparation-' + stamp)
        output.mkdir(parents=True, exist_ok=False)
        path = ROOT / '.analysis' / ('review-isolated-usage-manual-' + stamp)
        prepare(path, output)
        LOCATION.write_text(json.dumps({'workspace': str(path), 'preparation_output': str(output)}, ensure_ascii=False), encoding='utf-8')
        (output / 'preparation.json').write_text(json.dumps({'state': state(path), 'real_mail_attempts': 0,
            'human_checks': [], 'human_acceptance': None}, ensure_ascii=False, indent=2), encoding='utf-8')
        print('已新建2.2虚构副本，尚无使用登记；角色前置/源码及构建将在start时再次核对。')
        return
    # 源码变化仍必须能安全停止已核对的旧副本；启动/浏览器操作才要求当前指纹一致。
    path = workspace(check_fingerprint=args.action not in ['stop', 'status'])
    if args.action == 'start':
        if not 1024 <= args.port <= 65535: raise RuntimeError('请选择本机1024—65535端口')
        if own_process(path): raise RuntimeError('本副本已运行，请先status或stop。')
        log = path / 'manual-server.log'
        command = [sys.executable, str(Path(__file__).resolve()), 'start', '--worker', '--workspace', str(path), '--port', str(args.port)]
        with log.open('a', encoding='utf-8') as stream:
            child = subprocess.Popen(command, cwd=ROOT, env=clean_env(), stdin=subprocess.DEVNULL, stdout=stream, stderr=subprocess.STDOUT, **flags())
        value = {'pid': child.pid, 'port': args.port, 'observed_at': datetime.now(timezone.utc).isoformat()}
        (path / 'usage-process.json').write_text(json.dumps(value), encoding='utf-8')
        wait_url(f'http://127.0.0.1:{args.port}/api/system/status')
        if child.poll() is not None: raise RuntimeError('启动进程已退出，请看本副本manual-server.log')
        print(f'2.2虚构副本已启动：http://127.0.0.1:{args.port}/login；PID {child.pid}。停止请运行本工具stop。')
    elif args.action == 'stop':
        value = own_process(path)
        if value is None:
            print('本副本没有仍在运行的已核对进程。'); return
        result = subprocess.run(['taskkill', '/PID', str(value['pid']), '/T', '/F'], capture_output=True, **flags())
        if result.returncode: raise RuntimeError('本副本停止失败，请保留记录核对')
        print('已只停止本副本已核对PID及其进程树；同库可重启。')
    elif args.action == 'open-login':
        subprocess.Popen(['notepad.exe', str(path / 'private-login.json')], cwd=ROOT)
    elif args.action == 'open-browser':
        value = own_process(path)
        if value is None: raise RuntimeError('先start本副本')
        edge = next((candidate for candidate in [Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'), Path('C:/Program Files/Microsoft/Edge/Application/msedge.exe')] if candidate.is_file()), None)
        if edge is None: raise RuntimeError('没有找到稳定Edge')
        subprocess.Popen([str(edge), '--no-first-run', '--no-default-browser-check', f'--user-data-dir={path / ("edge-manual-" + args.profile)}',
                          f'http://127.0.0.1:{value["port"]}/login'], cwd=ROOT)
    else:
        print(json.dumps({'workspace': str(path), 'process': own_process(path), 'business': state(path)}, ensure_ascii=False, indent=2))


if __name__ == '__main__': main()

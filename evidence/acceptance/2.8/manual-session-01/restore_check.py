"""A本人执行的2.8隔离备份恢复辅助；不改原库、不输出凭据、不计为A已操作。"""
import argparse
from contextlib import closing
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'scripts'))
from server_enabling_manual import workspace, own_process
from verify_server_enabling_runtime import database_fingerprint
from verify_review_runtime import checked_workspace
from verify_usage_registration_runtime import serve
from verify_bootstrap_runtime import clean_env
from verify_runtime import flags, wait_url

PORT = 8038
RECORD = HERE/'restore-location.json'


def observed():
    return datetime.now(timezone(timedelta(hours=8))).isoformat()


def write(name, value):
    path = HERE/name
    if path.exists():
        raise RuntimeError('证据已存在，请停下反馈，不覆盖历史：'+name)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def source_path():
    path = workspace()
    approved = json.loads((HERE/'preflight.json').read_text(encoding='utf-8'))
    if path != Path(approved['workspace']).resolve():
        raise RuntimeError('当前副本与本次人工验收预检不符')
    if own_process(path) is not None:
        raise RuntimeError('原8028服务仍在运行，请先按原工具stop')
    return path


def paths(path):
    return path/'instance/app.sqlite3', path/'instance/manual28-current-backup.sqlite3', path/'instance/manual28-restored.sqlite3'


def process():
    record = HERE/'restore-process.json'
    if not record.exists():
        return None
    value = json.loads(record.read_text(encoding='utf-8'))
    pid = value['pid']
    if type(pid) is not int or pid < 1:
        raise RuntimeError('无效PID')
    result = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
        f'[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new(); Get-CimInstance Win32_Process -Filter "ProcessId = {pid}" | Select-Object ProcessId,CommandLine | ConvertTo-Json -Compress'],
        capture_output=True, text=True, encoding='utf-8', errors='replace', **flags())
    if result.returncode:
        raise RuntimeError('不能核对恢复服务PID，拒绝操作')
    if not result.stdout.strip():
        return None
    command = json.loads(result.stdout).get('CommandLine') or ''
    if str(Path(__file__).resolve()) not in command or '--worker' not in command or value['workspace'] not in command:
        raise RuntimeError('PID不属于本恢复副本，拒绝操作')
    return value


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['check', 'backup', 'restore', 'start', 'open-browser', 'stop', 'status'])
    parser.add_argument('--worker', type=Path)
    args = parser.parse_args()
    if args.worker is not None:
        path = checked_workspace(args.worker)
        if args.action != 'start' or path != Path(json.loads(RECORD.read_text(encoding='utf-8'))['workspace']):
            raise RuntimeError('恢复worker路径不符')
        import os
        os.environ['DATABASE_PATH'] = str(paths(path)[2])
        serve(path, 'demo', PORT)
        return

    path = source_path()
    original, backup, restored = paths(path)
    if args.action == 'check':
        if backup.exists() or restored.exists():
            raise RuntimeError('恢复文件已存在，请保留现场并反馈')
        current = database_fingerprint(original)
        print('只读预检通过：原8028已停止；备份/恢复目标均不存在；原库结构、外键及完整性正常。')
        print('原库：'+str(original)); print('备份目标：'+str(backup)); print('恢复目标：'+str(restored))
        return
    if args.action == 'backup':
        if backup.exists() or restored.exists():
            raise RuntimeError('目标已存在，不覆盖，请反馈')
        before = database_fingerprint(original)
        with closing(sqlite3.connect(original.as_uri()+'?mode=ro', uri=True)) as src, closing(sqlite3.connect(backup)) as dst:
            src.backup(dst)
        assert database_fingerprint(original) == before == database_fingerprint(backup)
        write('restore-location.json', dict(workspace=str(path), original=str(original), backup=str(backup), restored=str(restored)))
        write('manual-backup-result.json', dict(observed_at=observed(), action='A调用辅助命令创建SQLite备份，实际人工反馈另记',
            full_original=before, original_unchanged=True, method='SQLite Connection.backup', human_acceptance=None))
        print('备份成功；原库未修改。'); print('备份：'+str(backup)); return
    if not RECORD.exists():
        raise RuntimeError('请先完成backup并反馈，不跳过前置')
    location = json.loads(RECORD.read_text(encoding='utf-8'))
    if location != dict(workspace=str(path), original=str(original), backup=str(backup), restored=str(restored)):
        raise RuntimeError('恢复记录路径不符')
    baseline = json.loads((HERE/'manual-backup-result.json').read_text(encoding='utf-8'))['full_original']
    assert database_fingerprint(original) == baseline, '原库现状已变，暂停'
    if args.action == 'restore':
        if restored.exists() or process() is not None:
            raise RuntimeError('恢复目标已存在或服务已运行，不覆盖')
        assert database_fingerprint(backup) == baseline
        with closing(sqlite3.connect(backup.as_uri()+'?mode=ro', uri=True)) as src, closing(sqlite3.connect(restored)) as dst:
            src.backup(dst)
        result = database_fingerprint(restored)
        assert result == baseline == database_fingerprint(original)
        write('manual-restoration-result.json', dict(observed_at=observed(), action='A调用辅助命令恢复至另路径，实际人工反馈另记',
            restored=str(restored), full_restored=result, original_unchanged=True, all_tables_and_schema_match=True, human_acceptance=None))
        print('另路径恢复成功；全表、结构、外键和完整性核对通过；原库未覆盖。')
        print('恢复副本：'+str(restored)); return
    if not restored.exists():
        raise RuntimeError('先完成restore')
    if args.action == 'start':
        if process() is not None:
            raise RuntimeError('恢复服务已运行，不重复启动')
        with socket.socket() as probe:
            probe.bind(('127.0.0.1', PORT))
        command = [sys.executable, str(Path(__file__).resolve()), 'start', '--worker', str(path)]
        with (HERE/'restored-server.log').open('a', encoding='utf-8') as log:
            child = subprocess.Popen(command, cwd=ROOT, env=clean_env(), stdin=subprocess.DEVNULL,
                stdout=log, stderr=subprocess.STDOUT, **flags())
        (HERE/'restore-process.json').write_text(json.dumps(dict(pid=child.pid, workspace=str(path), port=PORT)), encoding='utf-8')
        wait_url(f'http://127.0.0.1:{PORT}/api/system/status')
        if child.poll() is not None or process() is None:
            raise RuntimeError('恢复副本启动失败，保留日志并反馈')
        print('恢复副本已启动：http://127.0.0.1:8038/login；原8028保持停止。'); return
    if args.action == 'open-browser':
        if process() is None:
            raise RuntimeError('先start恢复副本')
        edge = next((p for p in [Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'),
            Path('C:/Program Files/Microsoft/Edge/Application/msedge.exe')] if p.is_file()), None)
        if edge is None:
            raise RuntimeError('未找到稳定Edge')
        subprocess.Popen([str(edge), '--no-first-run', '--no-default-browser-check',
            f'--user-data-dir={path/"edge-manual-restored-head"}', f'http://127.0.0.1:{PORT}/login'], cwd=ROOT)
        return
    if args.action == 'stop':
        value = process()
        if value is None:
            print('恢复副本无运行中的已核对进程。'); return
        stopped = subprocess.run(['taskkill', '/PID', str(value['pid']), '/T', '/F'], capture_output=True, **flags())
        if stopped.returncode:
            raise RuntimeError('停止失败，请反馈')
        assert database_fingerprint(original) == baseline
        write('manual-restore-stop-result.json', dict(observed_at=observed(), original_unchanged=True,
            restored_fingerprint=database_fingerprint(restored), stopped=True, human_acceptance=None))
        print('已仅停止恢复副本进程；原库未修改，原库/备份/恢复副本全部保留。'); return
    print(json.dumps(dict(original_unchanged=True, restored_matches_backup=database_fingerprint(restored)==baseline,
        process=process(), base='http://127.0.0.1:8038'), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

"""故事1.4人工检查入口；只运行本轮隔离副本，清除外部应用/邮件配置。"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'scripts'))
from verify_bootstrap_runtime import clean_env
from verify_review_runtime import checked_workspace


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8014)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error('端口无效')
    location = json.loads(Path(__file__).with_name('environment.json').read_text(encoding='utf-8'))
    workspace = checked_workspace(Path(location['workspace']))
    config = tomllib.loads((workspace / 'instance/config.toml').read_text(encoding='utf-8'))
    database = (workspace / config.get('DATABASE_PATH', 'instance/app.sqlite3')).resolve()
    if database != workspace / 'instance/app.sqlite3' or not database.is_file():
        raise RuntimeError('本轮隔离数据库路径不符，拒绝启动。')
    print('故事1.4隔离人工检查：demo / MockSMTP', flush=True)
    print(f'登录地址：http://127.0.0.1:{args.port}/login', flush=True)
    print(f'隔离数据库：{database}', flush=True)
    print('虚构账号：Review_主管、Review_甲、Review_乙。口令仅在副本private-login.json中本机查看。', flush=True)
    print('保持此终端运行；Ctrl+C停止服务。', flush=True)
    command = [sys.executable, str(ROOT / 'scripts/verify_review_runtime.py'), '--serve',
               '--workspace', str(workspace), '--mode', 'demo', '--port', str(args.port)]
    environment = clean_env()
    environment['DATABASE_PATH'] = str(database)
    for key in ['DB_BUSY_TIMEOUT_MS', 'COOKIE_SECURE']:
        environment.pop(key, None)
    child = subprocess.Popen(command, cwd=workspace, env=environment)
    try:
        return child.wait()
    except KeyboardInterrupt:
        return 0
    finally:
        if child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()


if __name__ == '__main__':
    sys.exit(main())

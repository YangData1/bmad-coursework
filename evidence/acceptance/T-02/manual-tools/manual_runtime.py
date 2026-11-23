"""T-02人工验收辅助器；仅操作.analysis内的独立应用副本，不修改产品源码。"""

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import sqlite3
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
STATE = ROOT / '.analysis/t02-manual-current.json'
PUBLIC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from verify_runtime import server, wait_url, free_port, flags
from verify_bootstrap_runtime import clean_env, LOGIN, PLATFORM, GROUP


def load_state():
    state = json.loads(STATE.read_text(encoding='utf-8'))
    workspace = Path(state['workspace']).resolve()
    if not workspace.is_relative_to((ROOT / '.analysis').resolve()) or not workspace.name.startswith('t02-isolated-manual-'):
        raise RuntimeError('隔离工作区不符合路径限制。')
    return state, workspace


def snapshot(workspace):
    path = (workspace / 'instance/app.sqlite3').resolve()
    db = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)
    db.row_factory = sqlite3.Row
    try:
        account = db.execute('SELECT id,login_name,email,membership_status,management_role FROM accounts').fetchone()
        application = db.execute('SELECT proposed_platform_account,proposed_research_group,status,version FROM membership_applications').fetchone()
        heads = [dict(r) for r in db.execute('SELECT * FROM administration_head')]
        return dict(database_path=str(path), account=dict(account) if account else None,
                    application=dict(application) if application else None, heads=heads,
                    schema_version=db.execute('PRAGMA user_version').fetchone()[0])
    finally:
        db.close()


def prepare():
    if STATE.exists():
        raise RuntimeError('已有本次人工验收工作区；不覆盖，请先查看status。')
    manifest = json.loads((ROOT / 'evidence/reviews/T-02/delivery-02/manifest.json').read_text(encoding='utf-8'))
    for entry in manifest['files']:
        if entry['kind'] == 'source':
            if hashlib.sha256((ROOT / entry['path']).read_bytes()).hexdigest() != entry['sha256']:
                raise RuntimeError('产品/原工具相对已评审源码发生变化，请先核对。')
    if not (ROOT / 'frontend/dist/index.html').is_file():
        raise RuntimeError('请先在项目根运行npm.cmd --prefix frontend run build。')
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    workspace = ROOT / '.analysis' / ('t02-isolated-manual-' + stamp + '-' + secrets.token_hex(3))
    workspace.mkdir(parents=True)
    shutil.copytree(ROOT / 'backend/app', workspace / 'backend/app', ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copytree(ROOT / 'backend/migrations', workspace / 'backend/migrations')
    shutil.copy2(ROOT / 'backend/manage.py', workspace / 'backend/manage.py')
    shutil.copytree(ROOT / 'frontend/dist', workspace / 'frontend/dist')
    evidence = PUBLIC / ('manual-preparation-' + stamp)
    evidence.mkdir()
    env = clean_env()
    for command in ('configure-local', 'init-db'):
        result = subprocess.run([sys.executable, 'backend/manage.py', command], cwd=workspace,
                                env=env, capture_output=True, text=True, encoding='utf-8', **flags())
        (evidence / (command + '.log')).write_text(result.stdout + result.stderr, encoding='utf-8')
        if result.returncode:
            raise RuntimeError('隔离准备失败：' + command)
    credential = workspace / 'private-test-login.json'
    port = free_port()
    # 原工具worker通过真实注册/验证/登录/本人申请API构造，全部MockSMTP。
    with server([sys.executable, str(ROOT / 'scripts/verify_bootstrap_runtime.py'), '--worker',
                 '--workspace', str(workspace), '--credentials-file', str(credential), '--port', str(port)],
                workspace, env, evidence / 'prepare-original-api.log'):
        wait_url(f'http://127.0.0.1:{port}/api/system/status')
    state = dict(workspace=str(workspace), credentials_file=str(credential),
                 prepared_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
                 baseline_commit=manifest['baseline_commit'], source_fingerprints_verified=20,
                 copied_source_files={str(p.relative_to(workspace)).replace('\\', '/'): hashlib.sha256(p.read_bytes()).hexdigest()
                                      for p in sorted((workspace / 'backend').rglob('*')) if p.is_file() and '__pycache__' not in p.parts},
                 personal_database_used=False, real_mail_attempts=0, human_results=None)
    observed = snapshot(workspace)
    assert observed['account']['membership_status'] == 'none' and observed['account']['management_role'] == 'member'
    assert observed['application']['status'] == 'pending' and observed['application']['version'] == 1
    assert not observed['heads']
    STATE.parent.mkdir(exist_ok=True)
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    # 不导出密码、cookie、验证码、签名密钥、密码hash。
    report = {k: v for k, v in state.items() if k not in {'credentials_file', 'copied_source_files'}} | observed
    (evidence / 'preparation.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('人工验收前置已准备；这是工具准备，尚无A人工通过或head。')
    print(json.dumps(observed, ensure_ascii=False, indent=2))
    print('随机演示密码仅在本机文件：' + str(credential))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('prepare', 'status', 'check-no-head', 'start-bootstrap', 'head', 'start-normal'))
    parser.add_argument('--port', type=int, default=8020)
    args = parser.parse_args()
    if args.command == 'prepare':
        prepare(); return 0
    state, workspace = load_state()
    for name, digest in state['copied_source_files'].items():
        if hashlib.sha256((workspace / name).read_bytes()).hexdigest() != digest:
            raise RuntimeError('隔离应用副本源码变化，拒绝继续：' + name)
    if args.command == 'status':
        print(json.dumps(snapshot(workspace), ensure_ascii=False, indent=2)); return 0
    if args.command == 'check-no-head' and snapshot(workspace)['heads']:
        raise RuntimeError('该检查仅用于尚无head的前置；已引导时不再运行。')
    command = [sys.executable, str(workspace / 'backend/manage.py')]
    if args.command == 'head':
        command += ['bootstrap-head', '--mode', 'bootstrap', '--login', LOGIN]
    else:
        command += ['serve', '--mode', 'bootstrap' if args.command == 'start-bootstrap' else 'demo', '--port', str(args.port)]
    print('仅使用隔离数据库：' + str(workspace / 'instance/app.sqlite3'), flush=True)
    return subprocess.call(command, cwd=workspace, env=clean_env())


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RuntimeError) as error:
        print('人工验收辅助器已停止：' + str(error), file=sys.stderr)
        raise SystemExit(1)

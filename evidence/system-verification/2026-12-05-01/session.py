"""本轮隔离验证记录器：先核实路径，保留各轮命令和主项目保护清单。"""
import argparse
from datetime import datetime, timezone, timedelta
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
TZ = timezone(timedelta(hours=8))
APP_KEYS = {'APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY',
            'DB_BUSY_TIMEOUT_MS', 'COOKIE_SECURE', 'PYTHONPATH', 'PYTEST_ADDOPTS',
            'PYTEST_PLUGINS', 'PYTHONSTARTUP', 'PYTHONHOME'}


def now():
    return datetime.now(TZ).isoformat()


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=True, indent=2) + '\n', encoding='utf-8')


def git(*args):
    return subprocess.check_output(['git', '-C', str(ROOT), *args])


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def init():
    if (OUT / 'baseline.json').exists():
        raise RuntimeError('已有本轮基线，拒绝覆盖。')
    scratch = (ROOT.parent / '_codex-isolated-validation' / ('d22-20261205-' + uuid.uuid4().hex[:12])).resolve()
    if scratch.is_relative_to(ROOT) or ROOT.is_relative_to(scratch) or scratch.exists():
        raise RuntimeError('临时根必须全新且位于主项目之外。')
    scratch.mkdir(parents=True)
    empty = scratch / 'empty-config'
    empty.write_bytes(b'')
    accepted = json.loads((ROOT / 'evidence/acceptance/3.3/accepted-manifest.json').read_text(encoding='utf-8'))
    paths = {f['path'] for group in ['source_files', 'build_files', 'accepted_document_files'] for f in accepted[group]}
    paths.update(['AGENTS.md', '_bmad-output/project-context.md', '_bmad-output/implementation-artifacts/sprint-status.yaml',
                  '_bmad-output/implementation-artifacts/sprint-2-plan-v1.1.md', 'decision-log.md'])
    paths.update(p.relative_to(ROOT).as_posix() for p in (ROOT / '_bmad-output/planning-artifacts').rglob('*.md'))
    index = Path(git('rev-parse', '--git-path', 'index').decode().strip())
    if not index.is_absolute():
        index = ROOT / index
    value = dict(observed_at=now(), root=str(ROOT), scratch=str(scratch),
        head=git('rev-parse', 'HEAD').decode().strip(), branch=git('branch', '--show-current').decode().strip(),
        status=git('status', '--porcelain=v1').decode('utf-8'), index=str(index.resolve()), index_sha256=digest(index),
        files={p:digest(ROOT / p) for p in sorted(paths)},
        authorization='仅本次新建隔离临时仓库git init/add/checkout-index；主项目不暂存提交推送改配置历史。',
        personal_materials_used=False, real_mail_attempts=0, independent_review=False)
    dump(OUT / 'baseline.json', value)
    (OUT / 'before').mkdir()
    for p in ['backend/tests/test_git_checkout.py', 'backend/tests/conftest.py']:
        target = OUT / 'before' / Path(p).name
        target.write_bytes((ROOT / p).read_bytes())
    print(json.dumps(dict(root=str(ROOT), scratch=str(scratch), protected_files=len(paths), head=value['head']), ensure_ascii=True))


def run(label, targets, guarded=True):
    baseline = json.loads((OUT / 'baseline.json').read_text(encoding='utf-8'))
    scratch = Path(baseline['scratch']).resolve()
    stage = scratch / label
    if stage.exists() or (OUT / (label + '-command.json')).exists():
        raise RuntimeError('轮次已存在，另用新label。')
    stage.mkdir()
    env = {k:v for k,v in os.environ.items() if k not in APP_KEYS and not k.startswith(('SMTP_', 'GIT_'))}
    env.update(PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', PYTEST_DISABLE_PLUGIN_AUTOLOAD='1',
               GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=str(scratch / 'empty-config'),
               GIT_ATTR_NOSYSTEM='1', TEMP=str(stage), TMP=str(stage))
    entry = [str(OUT / 'pytest_guard.py'), str(scratch), str(OUT / (label + '-operations.jsonl'))] if guarded else ['-m', 'pytest']
    command = [sys.executable, '-B', *entry, '-vv', '-s',
               '--basetemp', str(stage / 'pytest'), '--junitxml', str(OUT / (label + '.xml')), *targets]
    meta = dict(started_at=now(), label=label, cwd=str(ROOT), command=command, outer_guard=guarded,
                verified_temporary_root=str(stage.resolve()),
                source_sha256={str(p.relative_to(ROOT)):digest(p) for p in (ROOT / 'backend/tests').glob('*.py')})
    dump(OUT / (label + '-command.json'), meta)
    with (OUT / (label + '.log')).open('wb') as log:
        completed = subprocess.run(command, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT,
                                   creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
    meta.update(finished_at=now(), returncode=completed.returncode)
    dump(OUT / (label + '-command.json'), meta)
    print(json.dumps(dict(label=label, returncode=completed.returncode, log=str(OUT / (label + '.log')))))


def audit():
    b = json.loads((OUT / 'baseline.json').read_text(encoding='utf-8'))
    changes = [p for p,h in b['files'].items() if not (ROOT / p).is_file() or digest(ROOT / p)!=h]
    value = dict(observed_at=now(), changed_protected_files=changes,
        index_unchanged=digest(Path(b['index']))==b['index_sha256'],
        head_unchanged=git('rev-parse', 'HEAD').decode().strip()==b['head'],
        staged_paths=git('diff', '--cached', '--name-only').decode('utf-8'),
        status=git('status', '--porcelain=v1').decode('utf-8'))
    dump(OUT / 'protection-current.json', value)
    print(json.dumps(value, ensure_ascii=True))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['init', 'run', 'ordinary', 'audit'])
    parser.add_argument('label', nargs='?')
    parser.add_argument('targets', nargs='*')
    args = parser.parse_args()
    if args.action=='init': init()
    elif args.action=='audit': audit()
    else: run(args.label, args.targets, guarded=args.action!='ordinary')

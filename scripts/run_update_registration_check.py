"""2.5检查留证：新日志、命令/退出码及源码指纹；空npm配置，不覆盖历史。"""
import argparse
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from verify_bootstrap_runtime import clean_env
from verify_runtime import ROOT, flags


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('label'); parser.add_argument('command', nargs=argparse.REMAINDER)
    a = parser.parse_args(); command = a.command
    if command and command[0] == '--': command = command[1:]
    output = ROOT/'evidence/acceptance/2.5'; output.mkdir(parents=True, exist_ok=True)
    log = output/(a.label+'.log'); record = output/(a.label+'-command.json')
    if log.exists() or record.exists(): raise RuntimeError('本轮已存在，请用新label保留历史')
    config = ROOT/'.analysis/update-empty-npm-config'; config.mkdir(parents=True, exist_ok=True)
    for name in ['user.npmrc','global.npmrc']:
        (config/name).touch(exist_ok=True)
    env = clean_env()
    env.update(NPM_CONFIG_USERCONFIG=str(config/'user.npmrc'), NPM_CONFIG_GLOBALCONFIG=str(config/'global.npmrc'), NPM_CONFIG_CACHE=str(config/'cache'))
    if command[0] == 'python': command[0] = sys.executable
    elif command[0] == 'npm': command[0] = shutil.which('npm.cmd')
    sources = sorted([p for folder in ['backend/app','frontend/src','scripts','backend/tests','frontend/tests'] for p in (ROOT/folder).rglob('*')
                      if p.is_file() and '__pycache__' not in p.parts])
    started = datetime.now(timezone(timedelta(hours=8))).isoformat()
    with log.open('w', encoding='utf-8') as stream:
        result = subprocess.run(command, cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT, **flags())
    record.write_text(json.dumps(dict(started_at=started, ended_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
        cwd=str(ROOT), command=command, returncode=result.returncode,
        baseline=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        source_fingerprints={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(label=a.label,exit_code=result.returncode,log=str(log)),ensure_ascii=False))
    print(log.read_text(encoding='utf-8')[-4500:])
    raise SystemExit(result.returncode)


if __name__ == '__main__': main()

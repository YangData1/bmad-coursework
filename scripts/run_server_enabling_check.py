"""2.8顺序检查留证；空npm配置及新日志，不覆盖历史。"""
import argparse
from datetime import datetime, timezone, timedelta
import hashlib
import json
import shutil
import subprocess
import sys
from verify_bootstrap_runtime import clean_env
from verify_runtime import ROOT, flags


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repair',action='store_true');p.add_argument('label');p.add_argument('command',nargs=argparse.REMAINDER)
    a=p.parse_args();command=a.command[1:] if a.command[:1]==['--'] else a.command
    output=ROOT/'evidence/acceptance/2.8'
    if a.repair:output=output/'repair-01'
    output.mkdir(parents=True,exist_ok=True)
    log=output/(a.label+'.log');record=output/(a.label+'-command.json')
    if log.exists() or record.exists():raise RuntimeError('请使用新label保留失败历史')
    config=ROOT/'.analysis/enabling-empty-npm-config';config.mkdir(parents=True,exist_ok=True)
    for name in ['user.npmrc','global.npmrc']:(config/name).touch(exist_ok=True)
    env=clean_env();env.update(NPM_CONFIG_USERCONFIG=str(config/'user.npmrc'),NPM_CONFIG_GLOBALCONFIG=str(config/'global.npmrc'),NPM_CONFIG_CACHE=str(config/'cache'))
    if command[0]=='python':command[0]=sys.executable
    elif command[0]=='npm':command[0]=shutil.which('npm.cmd')
    sources=sorted(x for folder in ['backend/app','frontend/src','backend/tests','frontend/tests','scripts'] for x in (ROOT/folder).rglob('*') if x.is_file() and '__pycache__' not in x.parts)
    started=datetime.now(timezone(timedelta(hours=8))).isoformat()
    with log.open('w',encoding='utf-8') as stream:
        result=subprocess.run(command,cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT,**flags())
    record.write_text(json.dumps(dict(started_at=started,ended_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
        cwd=str(ROOT),command=command,returncode=result.returncode,baseline=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        source_fingerprints={x.relative_to(ROOT).as_posix():hashlib.sha256(x.read_bytes()).hexdigest() for x in sources}),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(label=a.label,exit_code=result.returncode,log=str(log)),ensure_ascii=False));print(log.read_text(encoding='utf-8')[-3800:])
    raise SystemExit(result.returncode)


if __name__=='__main__':main()

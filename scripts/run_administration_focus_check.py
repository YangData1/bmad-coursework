"""R31-01修复独立日志；清外部配置，不覆写首评/原开发材料。"""
import argparse
from datetime import datetime,timezone,timedelta
import hashlib,json,shutil,subprocess,sys
from verify_bootstrap_runtime import clean_env
from verify_runtime import ROOT,flags


def main():
    sys.stdout.reconfigure(encoding='utf-8');p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('label');p.add_argument('command',nargs=argparse.REMAINDER);a=p.parse_args()
    command=a.command[1:] if a.command[:1]==['--'] else a.command
    output=ROOT/'evidence/reviews/3.1/fix-001';output.mkdir(parents=True,exist_ok=True)
    log=output/(a.label+'.log');record=output/(a.label+'-command.json')
    assert not log.exists() and not record.exists(),'使用新标签保留失败'
    config=ROOT/'.analysis/administration-focus-empty-npm-config';config.mkdir(parents=True,exist_ok=True)
    for name in ['user.npmrc','global.npmrc']:(config/name).touch(exist_ok=True)
    env=clean_env();env.update(NPM_CONFIG_USERCONFIG=str(config/'user.npmrc'),NPM_CONFIG_GLOBALCONFIG=str(config/'global.npmrc'),NPM_CONFIG_CACHE=str(config/'cache'))
    if command[0]=='python':command[0]=sys.executable
    elif command[0]=='npm':command[0]=shutil.which('npm.cmd')
    sources={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
        for folder in ['backend/app','frontend/src','backend/tests','frontend/tests','scripts']
        for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    now=lambda:datetime.now(timezone(timedelta(hours=8))).isoformat();start=now()
    with log.open('w',encoding='utf-8') as stream:r=subprocess.run(command,cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT,**flags())
    record.write_text(json.dumps(dict(started_at=start,ended_at=now(),cwd=str(ROOT),command=command,returncode=r.returncode,
        head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),source_fingerprints=sources),ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(log.read_text(encoding='utf-8')[-3500:]);raise SystemExit(r.returncode)


if __name__=='__main__':main()

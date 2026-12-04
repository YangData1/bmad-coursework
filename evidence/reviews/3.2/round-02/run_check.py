"""Independent commands, clean environment, immutable labels, review-only logs."""
import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'scripts'))
from verify_bootstrap_runtime import clean_env
from verify_runtime import flags

label, *command = sys.argv[1:]
if command[:1] == ['--']: command = command[1:]
log, record = OUT/(label+'.log'), OUT/(label+'-command.json')
assert not log.exists() and not record.exists(), 'Use a new label; preserve failures'
config = OUT/'empty-npm-config'
config.mkdir(exist_ok=True)
for name in ['user.npmrc','global.npmrc']: (config/name).touch(exist_ok=True)
env = clean_env()
env.update(NPM_CONFIG_USERCONFIG=str(config/'user.npmrc'),NPM_CONFIG_GLOBALCONFIG=str(config/'global.npmrc'),NPM_CONFIG_CACHE=str(ROOT/'.analysis/independent-review-3-2-round-02-npm-cache'),PYTHONIOENCODING='utf-8')
if command[0] == 'python': command[0] = sys.executable
if command[0] == 'npm': command[0] = shutil.which('npm.cmd')
paths = subprocess.check_output(['git','ls-files','-co','--exclude-standard','--','backend','frontend','scripts','pyproject.toml','uv.lock'],cwd=ROOT,text=True).splitlines()
fingerprints = {p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in sorted(set(paths)) if (ROOT/p).is_file()}
now = lambda: datetime.now(timezone(timedelta(hours=8))).isoformat()
start = now()
with log.open('w',encoding='utf-8') as stream:
    run = subprocess.run(command,cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT,**flags())
record.write_text(json.dumps(dict(started_at=start,ended_at=now(),command=command,cwd=str(ROOT),returncode=run.returncode,source_fingerprints=fingerprints),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
sys.stdout.reconfigure(encoding='utf-8')
print(log.read_text(encoding='utf-8')[-4500:])
raise SystemExit(run.returncode)

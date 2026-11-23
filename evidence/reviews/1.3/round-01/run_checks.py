"""Sequential review checks with complete logs and actual environment metadata."""
from datetime import datetime, timezone, timedelta
from importlib.metadata import version
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
def now(): return datetime.now(timezone(timedelta(hours=8))).isoformat()

def main():
    env = {k:v for k,v in os.environ.items() if not k.startswith('SMTP_') and k not in {'APP_MODE','DATABASE_PATH','SECRET_KEY','OTP_HMAC_KEY'}}
    env['PYTHONIOENCODING'] = 'utf-8'
    npm = shutil.which('npm.cmd')
    commands = [('backend', [sys.executable, '-m', 'pytest', '-q', '-s']), ('frontend', [npm, '--prefix', 'frontend', 'test']), ('build', [npm, '--prefix', 'frontend', 'run', 'build'])]
    metadata = {'started_at': now(), 'python': sys.version, 'python_executable': sys.executable, 'sqlite': sqlite3.sqlite_version, 'packages': {p:version(p) for p in ['Flask','Werkzeug','Flask-WTF','waitress','pytest','email-validator']}, 'node': subprocess.check_output(['node','--version'],text=True).strip(), 'npm': subprocess.check_output([npm,'--version'],text=True).strip(), 'uv': subprocess.check_output(['uv','--version'],text=True).strip(), 'lock_fingerprints': {p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ['uv.lock','frontend/package-lock.json']}, 'source_reference':'baseline.json#source_fingerprints', 'checks':[], 'personal_database_used':False, 'real_smtp_attempts':0}
    for label, command in commands:
        log = OUT / (label+'.log')
        if log.exists(): raise RuntimeError('Refuse to overwrite prior check output')
        started = now()
        with log.open('w',encoding='utf-8') as f:
            result = subprocess.run(command,cwd=ROOT,env=env,stdout=f,stderr=subprocess.STDOUT)
        metadata['checks'].append({'name':label,'command':command,'started_at':started,'ended_at':now(),'exit_code':result.returncode,'log':log.name})
        (OUT/'checks.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print(label, 'exit=',result.returncode,flush=True)
        print('\n'.join(log.read_text(encoding='utf-8').splitlines()[-8:]),flush=True)
    metadata['ended_at'] = now()
    (OUT/'checks.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

if __name__ == '__main__': main()

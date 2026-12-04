"""Independent recheck: new logs, before/after fingerprints, empty npm config."""
from datetime import datetime, timezone, timedelta
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
FIX = ROOT / 'evidence/reviews/3.1/fix-001'

def fingerprints():
    manifest = json.loads((FIX / 'delivery/manifest.json').read_text(encoding='utf-8'))
    return {x['path']: hashlib.sha256((ROOT / x['path']).read_bytes()).hexdigest()
            for x in manifest['source_files'] + manifest['build_files'] + manifest['changes']}

def main():
    sys.stdout.reconfigure(encoding='utf-8')
    label, *command = sys.argv[1:]
    log, record = OUT / (label + '.log'), OUT / (label + '-command.json')
    assert not log.exists() and not record.exists(), 'Preserve previous executions'
    env = {k: v for k, v in os.environ.items() if not k.startswith('SMTP_') and k not in
           {'APP_MODE', 'DATABASE_PATH', 'SECRET_KEY', 'OTP_HMAC_KEY', 'PYTHONPATH'}}
    env['PYTHONIOENCODING'] = 'utf-8'
    config = ROOT / '.analysis/independent-review-3-1-round-02-empty-npm'
    config.mkdir(parents=True, exist_ok=True)
    for name in ['user.npmrc', 'global.npmrc']:
        (config / name).touch(exist_ok=True)
    env.update(NPM_CONFIG_USERCONFIG=str(config / 'user.npmrc'),
               NPM_CONFIG_GLOBALCONFIG=str(config / 'global.npmrc'), NPM_CONFIG_CACHE=str(config / 'cache'))
    before = fingerprints()
    now = lambda: datetime.now(timezone(timedelta(hours=8))).isoformat()
    start = now()
    with log.open('x', encoding='utf-8') as stream:
        result = subprocess.run(command, cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT,
                                creationflags=subprocess.CREATE_NO_WINDOW)
    after = fingerprints()
    record.write_text(json.dumps(dict(started_at=start, ended_at=now(), cwd=str(ROOT), command=command,
        returncode=result.returncode, source_fingerprints=before,
        changed_during_execution=[p for p in before if before[p] != after[p]],
        baseline=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()),
        ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(log.read_text(encoding='utf-8')[-3000:])
    raise SystemExit(result.returncode)

if __name__ == '__main__':
    main()

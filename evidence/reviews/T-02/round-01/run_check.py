"""Run an explicitly selected review check and retain its raw output and exit code."""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import json
import os
import subprocess
import sys
import time

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]

def main():
    name, *command = sys.argv[1:]
    log = OUT / (name + '.log')
    meta = OUT / (name + '.invocation.json')
    if log.exists() or meta.exists():
        raise RuntimeError('Output exists; use a new name')
    env = os.environ.copy()
    env.update(PYTHONIOENCODING='utf-8', PYTHONUTF8='1', GIT_OPTIONAL_LOCKS='0')
    now = lambda: datetime.now(timezone(timedelta(hours=8))).isoformat()
    started, tick = now(), time.monotonic()
    with log.open('wb') as stream:
        result = subprocess.run(command, cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT)
    data = dict(command=command, cwd=str(ROOT), started_at=started, ended_at=now(),
                wall_seconds=round(time.monotonic()-tick, 3), exit_code=result.returncode,
                raw_output=log.relative_to(ROOT).as_posix(), personal_active_minutes=None)
    meta.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(data, ensure_ascii=False, indent=2))
    sys.exit(result.returncode)

if __name__ == '__main__':
    main()

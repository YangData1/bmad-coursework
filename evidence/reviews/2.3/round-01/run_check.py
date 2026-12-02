"""Capture independent commands without shell transcoding; never stages Git."""
from datetime import datetime, timezone, timedelta
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
name, *command = sys.argv[1:]
env = os.environ.copy()
env['PYTHONIOENCODING'] = 'utf-8'
start = datetime.now(timezone(timedelta(hours=8))).isoformat()
with (OUT / (name + '.log')).open('xb') as stream:
    result = subprocess.run(command, cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT)
record = dict(command=command, started_at=start, finished_at=datetime.now(timezone(timedelta(hours=8))).isoformat(), exit_code=result.returncode)
(OUT / (name + '.json')).write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print(json.dumps(record, ensure_ascii=False))
sys.exit(result.returncode)

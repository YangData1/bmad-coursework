"""Record this session's isolated preparation; never fills human acceptance."""
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
OUTPUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'scripts'))
from verify_bootstrap_runtime import clean_env
from verify_runtime import flags


def run(name, arguments):
    command = [str(ROOT / '.venv/Scripts/python.exe'), *arguments]
    record = dict(command=command, cwd=str(ROOT), started_at=datetime.now(timezone.utc).isoformat())
    log_path = OUTPUT / (name + '.log')
    command_path = OUTPUT / (name + '-command.json')
    if log_path.exists() or command_path.exists():
        raise RuntimeError('Refusing to overwrite an existing session command')
    with log_path.open('x', encoding='utf-8') as stream:
        result = subprocess.run(command, cwd=ROOT, env=clean_env(), stdout=stream,
                                stderr=subprocess.STDOUT, **flags())
    record.update(ended_at=datetime.now(timezone.utc).isoformat(), returncode=result.returncode)
    command_path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'{name}: exit {result.returncode}', flush=True)
    if result.returncode:
        raise RuntimeError(f'See {log_path}')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    run('prepare', ['scripts/administration_manual.py', 'prepare'])
    run('start', ['scripts/administration_manual.py', 'start'])
    run('preflight', ['scripts/verify_administration_manual_preflight.py', '--output',
                      str(OUTPUT / 'preflight-01')])
    run('stop', ['scripts/administration_manual.py', 'stop'])
    run('status-stopped', ['scripts/administration_manual.py', 'status'])

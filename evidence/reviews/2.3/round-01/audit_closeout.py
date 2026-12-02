"""Verify report references, installed versions and final index without application setup."""
from importlib.metadata import version
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
manifest = json.loads((ROOT/'evidence/acceptance/2.3/delivery/manifest.json').read_text(encoding='utf-8'))
packages = {p:version(p) for p in manifest['packages']}
assert packages == manifest['packages']
assert sys.version == manifest['python'] and sqlite3.sqlite_version == manifest['sqlite']
def run(*args):
    return subprocess.check_output(args, cwd=ROOT).decode('utf-8').strip()
idx = Path(run('git','rev-parse','--git-path','index'))
if not idx.is_absolute(): idx=ROOT/idx
assert hashlib.sha256(idx.read_bytes()).hexdigest() == manifest['git_index_sha256']
assert not run('git','diff','--cached','--name-only')
report = (OUT/'report.md').read_text(encoding='utf-8')
links = re.findall(r'\]\(([^)]+)\)', report)
missing = [p for p in links if not (OUT/p).is_file()]
assert not missing, missing
result = dict(python=sys.version, sqlite=sqlite3.sqlite_version, packages=packages, node=run('node','--version'), npm=run('npm.cmd','--version'), uv=run('uv','--version'), report_links_checked=len(links), missing_links=missing, index_unchanged=True, staged_diff_empty=True, human_acceptance=None)
(OUT/'closeout-check.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print(json.dumps(result, ensure_ascii=False))

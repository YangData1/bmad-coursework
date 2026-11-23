"""仅在本项目 .analysis/review-isolated-* 临时库持锁，不写业务数据。"""
import sqlite3
import sys
import time
from pathlib import Path

root = Path(__file__).resolve().parents[4]
workspace = Path(sys.argv[1]).resolve()
assert workspace.is_relative_to(root / '.analysis') and workspace.name.startswith('review-isolated-')
database = workspace / 'instance/app.sqlite3'
connection = sqlite3.connect(database.as_uri() + '?mode=rw', uri=True, autocommit=True)
try:
    connection.execute('BEGIN IMMEDIATE')
    (workspace / 'lock-ready').write_text('temporary isolation lock acquired', encoding='utf-8')
    deadline = time.monotonic() + 25
    while time.monotonic() < deadline and not (workspace / 'lock-release').exists():
        time.sleep(.05)
finally:
    if connection.in_transaction:
        connection.execute('ROLLBACK')
    connection.close()

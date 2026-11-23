"""人工观察数据库忙：仅锁定.analysis隔离库，无业务写入，回车释放。"""
import argparse
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import time

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent


def now():
    return datetime.now(timezone(timedelta(hours=8))).isoformat()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', type=Path)
    parser.add_argument('--seconds', type=float, default=0,
                        help='仅自检使用的自动释放秒数；默认由本人按回车释放')
    args = parser.parse_args()
    if not 0 <= args.seconds <= 600:
        parser.error('自动释放秒数须在0—600内')
    workspace = (args.workspace or Path(json.loads((HERE / 'environment.json').read_text(encoding='utf-8'))['workspace'])).resolve()
    if not workspace.is_relative_to((ROOT / '.analysis').resolve()) or not workspace.name.startswith('review-isolated-'):
        raise RuntimeError('只能锁定本项目.analysis/review-isolated-*隔离副本。')
    database = workspace / 'instance/app.sqlite3'
    if not database.is_file():
        raise RuntimeError('隔离库不存在，不创建数据库。')
    logs = HERE / 'lock-events'
    logs.mkdir(exist_ok=True)
    log = logs / (datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.jsonl')
    digest = hashlib.sha256(database.read_bytes()).hexdigest()
    with log.open('x', encoding='utf-8') as output:
        def record(event, **fields):
            output.write(json.dumps(dict(recorded_at=now(), event=event, workspace=str(workspace),
                                         business_writes=False, human_result=None, **fields), ensure_ascii=False) + '\n')
            output.flush()
        connection = sqlite3.connect(database.as_uri() + '?mode=rw', uri=True, autocommit=True, timeout=5)
        try:
            connection.execute('BEGIN IMMEDIATE')
            record('lock-acquired', database_sha256_before=digest)
            print('LOCK_ACQUIRED：隔离库已锁定；没有修改申请或资格。', flush=True)
            print(f'数据库：{database}', flush=True)
            if args.seconds:
                time.sleep(args.seconds)
            else:
                print('现在切回Edge完成“保存→数据库忙→主动核对→观察草稿”。', flush=True)
                input('观察完后再回此窗口按Enter释放锁：')
        except (KeyboardInterrupt, EOFError):
            record('user-stopped')
        finally:
            if connection.in_transaction:
                connection.execute('ROLLBACK')
            connection.close()
            after = hashlib.sha256(database.read_bytes()).hexdigest()
            record('lock-released', database_sha256_after=after, raw_database_unchanged=digest == after)
            print('LOCK_RELEASED：已释放隔离库锁。', flush=True)


if __name__ == '__main__':
    main()

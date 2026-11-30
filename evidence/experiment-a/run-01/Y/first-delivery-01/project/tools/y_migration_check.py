"""只比较本轮虚构库及其自动备份；不输出记录内容。"""

from contextlib import closing
import json
import sqlite3

import lab_runtime as lab


def main():
    backups = sorted(lab.RUNTIME.glob('baseline.sqlite3.*.bak'))
    assert backups, '缺少自动迁移备份'
    with closing(sqlite3.connect(backups[-1])) as before, closing(sqlite3.connect(lab.checked_database('baseline.sqlite3'))) as after:
        assert before.execute('PRAGMA user_version').fetchone()[0] == 5
        assert after.execute('PRAGMA user_version').fetchone()[0] == 6
        old_tables = {row[0] for row in before.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        new_tables = {row[0] for row in after.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert new_tables - old_tables == {'servers'}
        checks = {}
        for table in sorted(old_tables - {'schema_migrations'}):
            # 名称仅来自已知虚构数据库的结构元数据，不接收外部输入。
            quoted = '"' + table.replace('"', '""') + '"'
            checks[table] = before.execute('SELECT * FROM ' + quoted + ' ORDER BY rowid').fetchall() == after.execute('SELECT * FROM ' + quoted + ' ORDER BY rowid').fetchall()
        assert all(checks.values())
        assert after.execute('PRAGMA quick_check').fetchone()[0] == 'ok'
        assert after.execute('PRAGMA foreign_key_check').fetchall() == []
        server_count = after.execute('SELECT count(*) FROM servers').fetchone()[0]
    assert lab.BLOCKED == []
    result = {'observed_at': lab.now(), 'result': 'passed', 'backup_version': 5, 'version': 6,
              'old_tables_unchanged': checks, 'fictional_server_count': server_count,
              'quick_check': 'ok', 'foreign_key_violations': 0, 'blocked_events': lab.BLOCKED}
    (lab.RUNTIME / 'y-migration-result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'虚构库迁移核对通过：自动备份v5→v6，全部原业务表数据保持，虚构服务器{server_count}项，完整性/外键正常。')


if __name__ == '__main__':
    main()

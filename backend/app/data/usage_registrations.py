"""使用登记的数据操作，不负责事务、权限或响应。"""


def own_open(db, account_id, server_id):
    row = db.execute('SELECT * FROM registrations WHERE account_id=? AND server_id=? AND ended_at IS NULL',
                     (account_id, server_id)).fetchone()
    return dict(row) if row is not None else None


def insert(db, account_id, server_id, kind, expected, now):
    db.execute('INSERT INTO registrations(account_id,server_id,estimate_kind,expected_end_at,created_at,updated_at) '
               'VALUES(?,?,?,?,?,?)', (account_id, server_id, kind, expected, now, now))
    return own_open(db, account_id, server_id)

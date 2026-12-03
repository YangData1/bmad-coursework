"""使用登记的数据操作，不负责事务、权限或响应。"""


def own_open(db, account_id, server_id):
    row = db.execute('SELECT * FROM registrations WHERE account_id=? AND server_id=? AND ended_at IS NULL',
                     (account_id, server_id)).fetchone()
    return dict(row) if row is not None else None


def by_id(db, registration_id):
    row = db.execute('SELECT * FROM registrations WHERE id=?', (registration_id,)).fetchone()
    return dict(row) if row is not None else None


def update_plan(db, registration_id, kind, expected, note, now):
    db.execute('UPDATE registrations SET estimate_kind=?,expected_end_at=?,change_note=?,version=version+1,updated_at=? '
               'WHERE id=? AND ended_at IS NULL', (kind, expected, note, now, registration_id))
    return by_id(db, registration_id)


def end_self(db, registration_id, account_id, now):
    db.execute("UPDATE registrations SET ended_at=?,end_kind='self',end_reason='本人结束',ended_by=?,"
               'version=version+1,updated_at=? WHERE id=? AND ended_at IS NULL',
               (now, account_id, now, registration_id))
    return by_id(db, registration_id)


def open_count(db, server_id):
    return db.execute('SELECT count(*) FROM registrations WHERE server_id=? AND ended_at IS NULL',
                      (server_id,)).fetchone()[0]


def close_for_disabled_server(db, server_id, actor_id, now):
    """仅供服务器停用事务编排；取锁内全部未结束，不过滤成员资格。"""
    ids = [row[0] for row in db.execute(
        'SELECT id FROM registrations WHERE server_id=? AND ended_at IS NULL ORDER BY id', (server_id,))]
    for registration_id in ids:
        db.execute("UPDATE registrations SET ended_at=?,end_kind='server_disabled',end_reason='服务器停用',"
                   'ended_by=?,version=version+1,updated_at=? WHERE id=? AND server_id=? AND ended_at IS NULL',
                   (now, actor_id, now, registration_id, server_id))
    return len(ids)


def shared_open(db, server_id):
    """按稳定ID取当前联系，不过滤目标资格，也不读取申请草稿。"""
    return db.execute(
        '''SELECT r.id, r.account_id, r.server_id, r.estimate_kind, r.expected_end_at,
                  r.change_note, r.updated_at, p.platform_account, p.research_group,
                  a.email, a.membership_status
           FROM registrations AS r JOIN accounts AS a ON a.id = r.account_id
           LEFT JOIN verified_profiles AS p ON p.account_id = r.account_id
           WHERE r.server_id = ? AND r.ended_at IS NULL ORDER BY r.id''', (server_id,),
    ).fetchall()


def insert(db, account_id, server_id, kind, expected, now):
    db.execute('INSERT INTO registrations(account_id,server_id,estimate_kind,expected_end_at,created_at,updated_at) '
               'VALUES(?,?,?,?,?,?)', (account_id, server_id, kind, expected, now, now))
    return own_open(db, account_id, server_id)

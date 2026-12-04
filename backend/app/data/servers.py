"""服务器清单只登记名称及识别说明，不连接真实服务器。"""


def public(row):
    return {key: row[key] for key in ('id', 'name', 'description', 'version', 'updated_at')} | {
        'enabled': bool(row['enabled']),
    }


def listing(db):
    return [public(row) for row in db.execute(
        'SELECT id, name, description, enabled, version, updated_at FROM servers ORDER BY id')]


def by_id(db, server_id):
    row = db.execute('SELECT id, name, description, enabled, version, updated_at FROM servers WHERE id=?',
                     (server_id,)).fetchone()
    return public(row) if row is not None else None


def insert(db, name, description, actor_id, now):
    cursor = db.execute(
        'INSERT INTO servers(name, description, created_by, created_at, enabled, version, updated_at) '
        'VALUES(?, ?, ?, ?, 1, 1, ?)',
        (name, description, actor_id, now, now),
    )
    return {'id': cursor.lastrowid, 'name': name, 'description': description,
            'enabled': True, 'version': 1, 'updated_at': now}


def other_named(db, name, server_id):
    return db.execute('SELECT 1 FROM servers WHERE name=? AND id<>?', (name, server_id)).fetchone() is not None


def correct(db, server_id, name, description, now):
    db.execute('UPDATE servers SET name=?, description=?, version=version+1, updated_at=? WHERE id=?',
               (name, description, now, server_id))
    return by_id(db, server_id)


def disable(db, server_id, now):
    db.execute('UPDATE servers SET enabled=0, version=version+1, updated_at=? WHERE id=?',
               (now, server_id))
    return by_id(db, server_id)


def enable(db, server_id, now):
    """仅修改原清单行；不写任何登记。事务由最外层服务负责。"""
    db.execute('UPDATE servers SET enabled=1, version=version+1, updated_at=? WHERE id=?',
               (now, server_id))
    return by_id(db, server_id)

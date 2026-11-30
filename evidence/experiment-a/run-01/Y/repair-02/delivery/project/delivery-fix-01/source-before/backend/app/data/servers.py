"""服务器清单只登记名称及识别说明，不连接真实服务器。"""


def listing(db):
    return db.execute('SELECT id, name, description FROM servers ORDER BY id').fetchall()


def insert(db, name, description, actor_id, now):
    cursor = db.execute(
        'INSERT INTO servers(name, description, created_by, created_at) VALUES(?, ?, ?, ?)',
        (name, description, actor_id, now),
    )
    return {'id': cursor.lastrowid, 'name': name, 'description': description}

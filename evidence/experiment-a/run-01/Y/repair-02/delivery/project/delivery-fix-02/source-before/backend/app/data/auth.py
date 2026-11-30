"""认证查询；不提交、不返回数据库整行给浏览器。"""


def by_identifier(db, column, key):
    if column not in {'email_key', 'login_key'}:
        raise ValueError('不支持的登录标识。')
    return db.execute(f'SELECT * FROM accounts WHERE {column} = ?', (key,)).fetchone()


def by_id(db, account_id):
    return db.execute('SELECT * FROM accounts WHERE id = ?', (account_id,)).fetchone()


def head_id(db):
    # bootstrap尚无归属时不能因此授予权限；正常模式另有强制核验。
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='administration_head'").fetchone():
        return None
    row = db.execute(
        "SELECT h.account_id FROM administration_head h JOIN accounts a ON a.id=h.account_id "
        "WHERE h.slot=1 AND h.version>=1 AND a.membership_status='active' AND a.management_role='admin'"
    ).fetchone()
    return row['account_id'] if row else None

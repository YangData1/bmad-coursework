"""参数化数据操作；不提交、不发信、不产生HTTP响应。"""


def duplicate_field(db, login_key, email_key):
    if db.execute('SELECT id FROM accounts WHERE email_key=?', (email_key,)).fetchone():
        return 'email'
    if db.execute('SELECT id FROM accounts WHERE login_key=?', (login_key,)).fetchone():
        return 'login_name'
    return None


def scope(db, email_key):
    return db.execute("SELECT * FROM email_flows WHERE purpose='register' AND subject_key=? AND target_email_key=?", (email_key, email_key)).fetchone()


def flow(db, flow_id):
    return db.execute('SELECT * FROM email_flows WHERE id=?', (flow_id,)).fetchone()


def challenge(db, flow_id, generation):
    return db.execute('SELECT * FROM email_challenges WHERE flow_id=? AND generation=?', (flow_id, generation)).fetchone()


def create_account(db, current, now):
    return db.execute(
        "INSERT INTO accounts(login_name,login_key,email,email_key,password_hash,created_at) VALUES(?,?,?,?,?,?)",
        (current['draft_login_name'], current['draft_login_key'], current['target_email'], current['target_email_key'], current['draft_password_hash'], now),
    ).lastrowid

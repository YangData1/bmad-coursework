"""主管理员引导、任免和归属数据操作；不提交，不创建或复制账号。"""


def has_head(db):
    return db.execute('SELECT 1 FROM administration_head LIMIT 1').fetchone() is not None


def verified_email(db, account):
    # 1.1仅在正确消费注册验证码时创建账号并绑定关闭的flow。
    # prepared/unknown也可用正确码完成；SMTP的accepted本身不是验证证明。
    return db.execute(
        "SELECT 1 FROM email_flows f JOIN email_challenges c "
        "ON c.flow_id=f.id AND c.generation=f.current_generation "
        "WHERE f.purpose='register' AND f.account_id=? AND f.target_email_key=? "
        "AND f.closed_at IS NOT NULL AND c.consumed_at IS NOT NULL LIMIT 1",
        (account['id'], account['email_key']),
    ).fetchone() is not None


def save_profile(db, account_id, platform, group, now):
    db.execute(
        'INSERT INTO verified_profiles(account_id,platform_account,platform_key,research_group,version,verified_by,verified_at) '
        'VALUES(?,?,?,?,1,?,?) ON CONFLICT(account_id) DO UPDATE SET '
        'platform_account=excluded.platform_account,platform_key=excluded.platform_key,'
        'research_group=excluded.research_group,version=verified_profiles.version+1,'
        'verified_by=excluded.verified_by,verified_at=excluded.verified_at',
        (account_id, platform, platform, group, account_id, now),
    )


def activate(db, account_id):
    db.execute("UPDATE accounts SET membership_status='active',management_role='admin' WHERE id=?", (account_id,))


def approve(db, account_id, now):
    db.execute("UPDATE membership_applications SET status='approved',reason=NULL,version=version+1,reviewer_id=?,reviewed_at=? WHERE account_id=?",
               (account_id, now, account_id))


def establish(db, account_id):
    db.execute('INSERT INTO administration_head(slot,account_id,version) VALUES(1,?,1)', (account_id,))


def head_snapshot(db):
    return dict(db.execute('SELECT account_id,version FROM administration_head WHERE slot=1').fetchone())


def members(db):
    return db.execute("SELECT id FROM accounts WHERE membership_status IN ('active','revoked') ORDER BY id").fetchall()


def profile(db, account_id):
    return db.execute('SELECT platform_account,research_group FROM verified_profiles WHERE account_id=?',
                      (account_id,)).fetchone()


def appoint(db, account_id):
    # 前置由同一写事务内的服务核验；不改凭据、资格、提醒计数或head。
    db.execute("UPDATE accounts SET management_role='admin' WHERE id=?", (account_id,))


def demote(db, account_id):
    # 两次更新由同一外层事务共同提交；分步便于验证中段失败完整回滚。
    db.execute("UPDATE accounts SET management_role='member' WHERE id=?", (account_id,))
    record_demotion(db, account_id)


def record_demotion(db, account_id):
    db.execute('UPDATE accounts SET demotion_seq=demotion_seq+1 WHERE id=?', (account_id,))


def transfer_head(db, account_id):
    # 只替换固定归属；不删除、不重新引导、不触碰双方账号或登记。
    db.execute('UPDATE administration_head SET account_id=?,version=version+1 WHERE slot=1', (account_id,))

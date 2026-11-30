"""管理审核的数据操作；由最外层服务统一提交，不从申请草稿公开资料。"""


def pending(db):
    return db.execute(
        "SELECT m.account_id,a.login_name,m.proposed_platform_account,m.proposed_research_group,"
        "m.status,m.version,m.submitted_at FROM membership_applications m "
        "JOIN accounts a ON a.id=m.account_id WHERE m.status='pending' ORDER BY m.submitted_at,m.account_id"
    ).fetchall()


def profile(db, account_id):
    return db.execute('SELECT * FROM verified_profiles WHERE account_id=?', (account_id,)).fetchone()


def verify_profile(db, account_id, platform, group, actor_id, now):
    db.execute(
        'INSERT INTO verified_profiles(account_id,platform_account,platform_key,research_group,version,verified_by,verified_at) '
        'VALUES(?,?,?,?,1,?,?) ON CONFLICT(account_id) DO UPDATE SET '
        'platform_account=excluded.platform_account,platform_key=excluded.platform_key,'
        'research_group=excluded.research_group,version=verified_profiles.version+1,'
        'verified_by=excluded.verified_by,verified_at=excluded.verified_at',
        (account_id, platform, platform, group, actor_id, now),
    )


def activate_member(db, account_id):
    db.execute("UPDATE accounts SET membership_status='active',management_role='member' WHERE id=?", (account_id,))


def decide(db, account_id, decision, reason, actor_id, now):
    db.execute('UPDATE membership_applications SET status=?,reason=?,version=version+1,reviewer_id=?,reviewed_at=? WHERE account_id=?',
               (decision, reason, actor_id, now, account_id))

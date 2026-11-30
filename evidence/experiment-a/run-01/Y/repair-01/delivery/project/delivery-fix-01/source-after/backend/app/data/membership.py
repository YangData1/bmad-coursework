"""本人当前申请的数据操作；不提交、不修改账号或已核对资料。"""


def application(db, account_id):
    return db.execute('SELECT * FROM membership_applications WHERE account_id=?', (account_id,)).fetchone()


def occupied(db, key, account_id):
    return db.execute('SELECT 1 FROM verified_profiles WHERE platform_key=? AND account_id<>?',
                      (key, account_id)).fetchone() is not None


def save(db, account_id, platform, group, previous, now):
    if previous is None:
        db.execute("INSERT INTO membership_applications(account_id,proposed_platform_account,proposed_research_group,status,version,submitted_at) VALUES(?,?,?,'pending',1,?)",
                   (account_id, platform, group, now))
    else:
        db.execute("UPDATE membership_applications SET proposed_platform_account=?,proposed_research_group=?,status='pending',reason=NULL,version=version+1,reviewer_id=NULL,submitted_at=?,reviewed_at=NULL WHERE account_id=?",
                   (platform, group, now, account_id))

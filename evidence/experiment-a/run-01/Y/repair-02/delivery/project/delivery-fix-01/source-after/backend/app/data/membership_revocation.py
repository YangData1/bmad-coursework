"""资格撤销的数据操作；不改申请、profile或任何登记。"""


def members(db):
    return db.execute(
        "SELECT id FROM accounts WHERE membership_status IN ('active','revoked') ORDER BY id"
    ).fetchall()


def profile(db, account_id):
    return db.execute(
        'SELECT platform_account,research_group FROM verified_profiles WHERE account_id=?', (account_id,)
    ).fetchone()


def revoke(db, account_id):
    # 同一语句更新两个字段；异常也由外层事务完整回滚。
    db.execute("UPDATE accounts SET membership_status='revoked',revocation_seq=revocation_seq+1 WHERE id=?",
               (account_id,))

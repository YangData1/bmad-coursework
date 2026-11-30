"""共享联系信息的唯一读源：已核对关联及账号当前已验证邮箱。"""


def lookup(db, platform_key):
    return db.execute(
        '''SELECT p.platform_account, p.research_group, a.email, a.membership_status
           FROM verified_profiles AS p JOIN accounts AS a ON a.id = p.account_id
           WHERE p.platform_key = ?''', (platform_key,),
    ).fetchone()

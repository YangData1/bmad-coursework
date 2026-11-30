"""只维护原已核对资料；外层服务负责事务，不创建身份或资料副本。"""

from .membership_review import profile


def targets(db):
    return db.execute('SELECT account_id FROM verified_profiles ORDER BY account_id').fetchall()


def update(db, account_id, platform, group, version, actor_id, now):
    return db.execute(
        'UPDATE verified_profiles SET platform_account=?,platform_key=?,research_group=?,'
        'version=version+1,verified_by=?,verified_at=? WHERE account_id=? AND version=?',
        (platform, platform, group, actor_id, now, account_id, version),
    ).rowcount

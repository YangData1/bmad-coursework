"""换邮箱参数化数据操作；事务由最外层业务服务负责。"""


def scope(db, account_id, email_key):
    return db.execute("SELECT * FROM email_flows WHERE purpose='change_email' AND subject_key=? AND target_email_key=?",
                      (str(account_id), email_key)).fetchone()


def email_owner(db, email_key):
    return db.execute('SELECT id FROM accounts WHERE email_key=?', (email_key,)).fetchone()


def prepare_flow(db, account, address, key, capability_hash, previous, now):
    generation = previous['current_generation'] + 1 if previous else 1
    if previous:
        flow_id = previous['id']
        db.execute('UPDATE email_challenges SET invalidated_at=COALESCE(invalidated_at,?) WHERE flow_id=? AND consumed_at IS NULL', (now, flow_id))
        db.execute('''UPDATE email_flows SET target_email=?,current_generation=?,submission_version=?,flow_token_hash=?,
                      resend_at=?,email_version=?,auth_version=?,closed_at=NULL WHERE id=?''',
                   (address, generation, generation, capability_hash, now + 60_000, account['email_version'], account['auth_version'], flow_id))
    else:
        flow_id = db.execute('''INSERT INTO email_flows(purpose,subject_key,account_id,target_email,target_email_key,
                                current_generation,submission_version,flow_token_hash,resend_at,email_version,auth_version,created_at)
                                VALUES('change_email',?,?,?,?,?,?,?,?,?,?,?)''',
                             (str(account['id']), account['id'], address, key, generation, generation, capability_hash,
                              now + 60_000, account['email_version'], account['auth_version'], now)).lastrowid
    return db.execute('SELECT * FROM email_flows WHERE id=?', (flow_id,)).fetchone()


def replace_email(db, account_id, flow):
    db.execute('UPDATE accounts SET email=?,email_key=?,email_version=email_version+1 WHERE id=?',
               (flow['target_email'], flow['target_email_key'], account_id))


def consume(db, challenge_id, now):
    db.execute('UPDATE email_challenges SET consumed_at=? WHERE id=?', (now, challenge_id))


def close_old_capabilities(db, account_id, old_version, now):
    # 找回grant与换绑在同一事务失效；换邮箱保持auth_version。
    db.execute('''UPDATE reset_grants SET invalidated_at=COALESCE(invalidated_at,?) WHERE account_id=?
                  AND email_version<=? AND consumed_at IS NULL''', (now, account_id, old_version))
    db.execute('''UPDATE email_challenges SET invalidated_at=COALESCE(invalidated_at,?) WHERE consumed_at IS NULL
                  AND flow_id IN (SELECT id FROM email_flows WHERE account_id=? AND purpose IN ('change_email','reset_password')
                                  AND email_version<=? AND closed_at IS NULL)''', (now, account_id, old_version))
    db.execute('''UPDATE email_flows SET closed_at=? WHERE account_id=? AND purpose IN ('change_email','reset_password')
                  AND email_version<=? AND closed_at IS NULL''', (now, account_id, old_version))

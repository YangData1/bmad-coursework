"""找回的参数化数据操作；提交和回滚只由最外层服务负责。"""


def account_by_email(db, key):
    return db.execute('SELECT * FROM accounts WHERE email_key=?', (key,)).fetchone()


def account_by_id(db, account_id):
    return db.execute('SELECT * FROM accounts WHERE id=?', (account_id,)).fetchone()


def scope(db, account_id, key):
    return db.execute("SELECT * FROM email_flows WHERE purpose='reset_password' AND subject_key=? AND target_email_key=?",
                      (str(account_id), key)).fetchone()


def invalidate_grants(db, account_id, now):
    db.execute('''UPDATE reset_grants SET invalidated_at=COALESCE(invalidated_at,?)
                  WHERE account_id=? AND consumed_at IS NULL''', (now, account_id))


def prepare_flow(db, account, capability_hash, previous, now):
    invalidate_grants(db, account['id'], now)
    generation = previous['current_generation'] + 1 if previous else 1
    if previous:
        flow_id = previous['id']
        db.execute('UPDATE email_challenges SET invalidated_at=COALESCE(invalidated_at,?) WHERE flow_id=? AND consumed_at IS NULL',
                   (now, flow_id))
        db.execute('''UPDATE email_flows SET target_email=?,current_generation=?,submission_version=?,flow_token_hash=?,
                      resend_at=?,email_version=?,auth_version=?,closed_at=NULL WHERE id=?''',
                   (account['email'], generation, generation, capability_hash, now + 60_000,
                    account['email_version'], account['auth_version'], flow_id))
    else:
        flow_id = db.execute('''INSERT INTO email_flows(purpose,subject_key,account_id,target_email,target_email_key,
                                current_generation,submission_version,flow_token_hash,resend_at,email_version,auth_version,created_at)
                                VALUES('reset_password',?,?,?,?,?,?,?,?,?,?,?)''',
                             (str(account['id']), account['id'], account['email'], account['email_key'], generation, generation,
                              capability_hash, now + 60_000, account['email_version'], account['auth_version'], now)).lastrowid
    return db.execute('SELECT * FROM email_flows WHERE id=?', (flow_id,)).fetchone()


def consume_challenge(db, challenge_id, now):
    db.execute('UPDATE email_challenges SET consumed_at=? WHERE id=?', (now, challenge_id))


def issue_grant(db, digest, account, challenge):
    db.execute('''INSERT INTO reset_grants(token_hash,account_id,email_version,auth_version,challenge_id,expires_at)
                  VALUES(?,?,?,?,?,?)''', (digest, account['id'], account['email_version'], account['auth_version'],
                                          challenge['id'], challenge['expires_at']))


def grant(db, digest):
    return db.execute('''SELECT g.*,c.consumed_at AS code_consumed_at,c.invalidated_at AS code_invalidated_at,
                        c.generation,c.expires_at AS code_expires_at,f.purpose,f.account_id AS flow_account_id,
                        f.subject_key,f.target_email_key,f.current_generation,f.closed_at,
                        f.email_version AS flow_email_version,f.auth_version AS flow_auth_version
                        FROM reset_grants g JOIN email_challenges c ON c.id=g.challenge_id
                        JOIN email_flows f ON f.id=c.flow_id WHERE g.token_hash=?''', (digest,)).fetchone()


def consume_grant(db, grant_id, now):
    db.execute('UPDATE reset_grants SET consumed_at=? WHERE id=?', (now, grant_id))


def replace_password(db, account_id, password_hash):
    db.execute('UPDATE accounts SET password_hash=?,auth_version=auth_version+1 WHERE id=?', (password_hash, account_id))


def close_capabilities(db, account_id, now):
    invalidate_grants(db, account_id, now)
    db.execute('''UPDATE email_challenges SET invalidated_at=COALESCE(invalidated_at,?) WHERE consumed_at IS NULL
                  AND flow_id IN (SELECT id FROM email_flows WHERE account_id=? AND purpose='reset_password')''',
               (now, account_id))
    db.execute("UPDATE email_flows SET closed_at=? WHERE account_id=? AND purpose='reset_password' AND closed_at IS NULL",
               (now, account_id))

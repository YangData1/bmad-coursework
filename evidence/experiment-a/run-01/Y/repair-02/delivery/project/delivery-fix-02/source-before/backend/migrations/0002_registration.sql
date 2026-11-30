CREATE TABLE accounts (
    id INTEGER PRIMARY KEY,
    login_name TEXT NOT NULL,
    login_key TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL,
    email_key TEXT NOT NULL UNIQUE,
    email_version INTEGER NOT NULL DEFAULT 1 CHECK (email_version >= 1),
    password_hash TEXT NOT NULL,
    auth_version INTEGER NOT NULL DEFAULT 1 CHECK (auth_version >= 1),
    membership_status TEXT NOT NULL DEFAULT 'none' CHECK (membership_status IN ('none', 'active', 'revoked')),
    management_role TEXT NOT NULL DEFAULT 'member' CHECK (management_role IN ('member', 'admin')),
    revocation_seq INTEGER NOT NULL DEFAULT 0 CHECK (revocation_seq >= 0),
    demotion_seq INTEGER NOT NULL DEFAULT 0 CHECK (demotion_seq >= 0),
    created_at INTEGER NOT NULL,
    CHECK (management_role != 'admin' OR membership_status = 'active')
);

CREATE TABLE email_flows (
    id INTEGER PRIMARY KEY,
    purpose TEXT NOT NULL CHECK (purpose IN ('register', 'change_email', 'reset_password')),
    subject_key TEXT NOT NULL,
    account_id INTEGER REFERENCES accounts(id),
    target_email TEXT NOT NULL,
    target_email_key TEXT NOT NULL,
    current_generation INTEGER NOT NULL CHECK (current_generation >= 1),
    flow_token_hash TEXT NOT NULL,
    resend_at INTEGER NOT NULL,
    email_version INTEGER,
    auth_version INTEGER,
    created_at INTEGER NOT NULL,
    closed_at INTEGER,
    draft_login_name TEXT,
    draft_login_key TEXT,
    draft_password_hash TEXT,
    submission_version INTEGER NOT NULL CHECK (submission_version >= 1),
    UNIQUE (purpose, subject_key, target_email_key),
    CHECK (purpose != 'register' OR (draft_login_name IS NOT NULL AND draft_login_key IS NOT NULL AND draft_password_hash IS NOT NULL))
);

CREATE TABLE email_challenges (
    id INTEGER PRIMARY KEY,
    flow_id INTEGER NOT NULL REFERENCES email_flows(id),
    generation INTEGER NOT NULL CHECK (generation >= 1),
    code_mac TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    expires_at INTEGER NOT NULL,
    failed_attempts INTEGER NOT NULL DEFAULT 0 CHECK (failed_attempts BETWEEN 0 AND 5),
    consumed_at INTEGER,
    invalidated_at INTEGER,
    send_state TEXT NOT NULL CHECK (send_state IN ('prepared', 'accepted', 'failed', 'unknown')),
    send_finished_at INTEGER,
    UNIQUE (flow_id, generation),
    CHECK (expires_at > created_at)
);

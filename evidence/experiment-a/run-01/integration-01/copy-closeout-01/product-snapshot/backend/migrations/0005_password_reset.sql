CREATE TABLE reset_grants (
    id INTEGER PRIMARY KEY,
    token_hash TEXT NOT NULL UNIQUE,
    account_id INTEGER NOT NULL REFERENCES accounts(id),
    email_version INTEGER NOT NULL CHECK (email_version >= 1),
    auth_version INTEGER NOT NULL CHECK (auth_version >= 1),
    challenge_id INTEGER NOT NULL UNIQUE REFERENCES email_challenges(id),
    expires_at INTEGER NOT NULL,
    consumed_at INTEGER,
    invalidated_at INTEGER
);

CREATE INDEX ix_reset_grants_account ON reset_grants(account_id);

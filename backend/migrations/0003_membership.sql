CREATE TABLE membership_applications (
    account_id INTEGER PRIMARY KEY REFERENCES accounts(id),
    proposed_platform_account TEXT NOT NULL CHECK (length(trim(proposed_platform_account)) > 0),
    proposed_research_group TEXT NOT NULL CHECK (length(trim(proposed_research_group)) > 0),
    status TEXT NOT NULL CHECK (status IN ('pending', 'approved', 'rejected')),
    reason TEXT,
    version INTEGER NOT NULL CHECK (version >= 1),
    reviewer_id INTEGER REFERENCES accounts(id),
    submitted_at INTEGER NOT NULL,
    reviewed_at INTEGER,
    CHECK (
        (status = 'pending' AND reason IS NULL AND reviewer_id IS NULL AND reviewed_at IS NULL)
        OR (status = 'approved' AND reason IS NULL AND reviewer_id IS NOT NULL AND reviewed_at IS NOT NULL)
        OR (status = 'rejected' AND reason IS NOT NULL AND length(trim(reason)) > 0 AND reviewer_id IS NOT NULL AND reviewed_at IS NOT NULL)
    )
);

CREATE TABLE verified_profiles (
    account_id INTEGER PRIMARY KEY REFERENCES accounts(id),
    platform_account TEXT NOT NULL CHECK (length(trim(platform_account)) > 0),
    platform_key TEXT NOT NULL UNIQUE CHECK (platform_key = trim(platform_account)),
    research_group TEXT NOT NULL CHECK (length(trim(research_group)) > 0),
    version INTEGER NOT NULL CHECK (version >= 1),
    verified_by INTEGER NOT NULL REFERENCES accounts(id),
    verified_at INTEGER NOT NULL
);

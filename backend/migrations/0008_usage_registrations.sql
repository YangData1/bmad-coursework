CREATE TABLE registrations (
    id INTEGER PRIMARY KEY,
    account_id INTEGER NOT NULL REFERENCES accounts(id),
    server_id INTEGER NOT NULL REFERENCES servers(id),
    estimate_kind TEXT NOT NULL CHECK(estimate_kind IN ('at', 'unknown')),
    expected_end_at INTEGER,
    change_note TEXT NOT NULL DEFAULT '',
    version INTEGER NOT NULL DEFAULT 1 CHECK(version >= 1),
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL,
    ended_at INTEGER,
    end_kind TEXT CHECK(end_kind IN ('self', 'server_disabled')),
    end_reason TEXT,
    ended_by INTEGER REFERENCES accounts(id),
    CHECK((estimate_kind = 'at' AND expected_end_at IS NOT NULL)
       OR (estimate_kind = 'unknown' AND expected_end_at IS NULL)),
    CHECK((ended_at IS NULL AND end_kind IS NULL AND end_reason IS NULL AND ended_by IS NULL)
       OR (ended_at IS NOT NULL AND end_kind IS NOT NULL AND ended_by IS NOT NULL))
);

CREATE UNIQUE INDEX uq_registration_open_account_server
ON registrations(account_id, server_id)
WHERE ended_at IS NULL;

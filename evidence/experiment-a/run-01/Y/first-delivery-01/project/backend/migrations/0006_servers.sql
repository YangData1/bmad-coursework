CREATE TABLE servers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL COLLATE BINARY UNIQUE CHECK(length(name) > 0),
    description TEXT NOT NULL DEFAULT '',
    created_by INTEGER NOT NULL REFERENCES accounts(id),
    created_at INTEGER NOT NULL
);

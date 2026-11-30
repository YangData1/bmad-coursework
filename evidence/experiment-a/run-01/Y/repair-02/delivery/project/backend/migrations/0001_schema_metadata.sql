-- T-01仅建立结构版本元数据。业务表随对应故事加入。
CREATE TABLE schema_migrations (
    version INTEGER PRIMARY KEY CHECK (version > 0),
    script_hash TEXT NOT NULL CHECK (length(script_hash) = 64),
    applied_at INTEGER NOT NULL
);

-- 0006仅支持新增，没有历史修改事件。旧项更新时间回填已有created_at，
-- 表示目前唯一已知的持久化事件；不使用迁移时间冒充历史修改时间。
ALTER TABLE servers ADD COLUMN enabled INTEGER NOT NULL DEFAULT 1 CHECK(enabled IN (0, 1));
ALTER TABLE servers ADD COLUMN version INTEGER NOT NULL DEFAULT 1 CHECK(version >= 1);
ALTER TABLE servers ADD COLUMN updated_at INTEGER NOT NULL DEFAULT 0 CHECK(updated_at >= 0);
UPDATE servers SET updated_at = created_at;

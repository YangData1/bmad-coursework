"""编号、摘要和SQLite版本双重校验；维护命令须停服串行执行。"""

from datetime import datetime, timezone
import hashlib
from pathlib import Path
import re
import sqlite3
import time

from .database import opened, transaction

MIGRATIONS = Path(__file__).resolve().parents[2] / "migrations"


class MigrationError(RuntimeError):
    pass


def scripts(directory=MIGRATIONS):
    files = sorted(Path(directory).glob("*.sql"))
    result = []
    for version, path in enumerate(files, 1):
        if not re.fullmatch(rf"{version:04d}_[a-z0-9_]+\.sql", path.name):
            raise MigrationError("迁移编号必须从0001连续递增且文件名有效。")
        raw = path.read_bytes()
        result.append((version, hashlib.sha256(raw).hexdigest(), raw.decode("utf-8-sig")))
    if not result:
        raise MigrationError("找不到编号迁移脚本。")
    return result


def history(connection, chain):
    tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if "schema_migrations" not in tables:
        if tables or connection.execute("PRAGMA user_version").fetchone()[0] != 0:
            raise MigrationError("现有数据库缺少结构版本元数据，拒绝覆盖。")
        return []
    try:
        rows = connection.execute("SELECT version, script_hash, applied_at FROM schema_migrations ORDER BY version").fetchall()
        pairs = [(row[0], row[1]) for row in rows]
        if not rows or pairs != [(v, h) for v, h, _ in chain[:len(rows)]] or len(rows) > len(chain):
            raise MigrationError("结构版本或迁移脚本校验值不一致。")
        if connection.execute("PRAGMA user_version").fetchone()[0] != len(rows):
            raise MigrationError("SQLite user_version 与迁移记录不一致。")
        return rows
    except sqlite3.DatabaseError:
        raise MigrationError("结构版本元数据损坏或字段不完整。") from None


def validate(connection, directory=MIGRATIONS):
    chain = scripts(directory)
    rows = history(connection, chain)
    if len(rows) != len(chain):
        raise MigrationError("数据库尚未完成编号迁移；请停服运行 init-db。")
    if connection.execute("PRAGMA quick_check").fetchone()[0] != "ok":
        raise MigrationError("数据库完整性检查失败。")
    if connection.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise MigrationError("数据库外键检查失败。")
    return len(rows)


def statements(sql):
    buffer = ""
    for character in sql:
        buffer += character
        if character == ";" and sqlite3.complete_statement(buffer):
            # 脚本不能自己提交，避免破坏整体事务；不用executescript。
            clean = re.sub(r"/\*.*?\*/|--[^\n]*", " ", buffer, flags=re.S).strip()
            if re.match(r"(?i)(BEGIN|COMMIT|END|ROLLBACK|SAVEPOINT|RELEASE|PRAGMA|ATTACH|DETACH|VACUUM)\b", clean):
                raise MigrationError("迁移脚本含不允许的事务或连接控制语句。")
            yield buffer
            buffer = ""
    if re.sub(r"/\*.*?\*/|--[^\n]*", " ", buffer, flags=re.S).strip():
        raise MigrationError("迁移语句缺少结束分号。")


def upgrade(path, busy_timeout_ms=5000, directory=MIGRATIONS):
    """仅维护入口调用。旧库升级前通过backup生成独立备份；整批升级原子提交。"""
    path = Path(path).resolve()
    chain = scripts(directory)
    path.parent.mkdir(parents=True, exist_ok=True)
    backup = None
    with opened(path, busy_timeout_ms, create=True) as connection:
        rows = history(connection, chain)
        if len(rows) == len(chain):
            validate(connection, directory)
            return {"version": len(rows), "applied": 0, "backup": None}
        if rows:
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
            backup = path.with_name(f"{path.name}.{stamp}.bak")
            with opened(backup, create=True) as destination:
                connection.backup(destination)
        with transaction(connection):
            # 取得写锁后再次核验，避免沿用等待之前的版本。
            rows = history(connection, chain)
            applied = 0
            for version, digest, sql in chain[len(rows):]:
                for statement in statements(sql):
                    connection.execute(statement)
                connection.execute(
                    "INSERT INTO schema_migrations(version, script_hash, applied_at) VALUES (?, ?, ?)",
                    (version, digest, time.time_ns() // 1_000_000),
                )
                connection.execute(f"PRAGMA user_version = {version}")
                applied += 1
            validate(connection, directory)
    return {"version": len(chain), "applied": applied, "backup": backup}

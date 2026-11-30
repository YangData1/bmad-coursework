from contextlib import contextmanager
from pathlib import Path
import sqlite3

from flask import current_app, g


def connect(path, busy_timeout_ms=5000, *, create=False):
    path = Path(path).resolve()
    connection = sqlite3.connect(
        f"{path.as_uri()}?mode={'rwc' if create else 'rw'}", uri=True,
        autocommit=True, timeout=busy_timeout_ms / 1000,
    )
    try:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute(f"PRAGMA busy_timeout = {int(busy_timeout_ms)}")
        return connection
    except BaseException:
        connection.close()
        raise


def close(connection):
    try:
        if connection.in_transaction:
            connection.execute("ROLLBACK")
    finally:
        connection.close()


@contextmanager
def opened(path, busy_timeout_ms=5000, *, create=False):
    connection = connect(path, busy_timeout_ms, create=create)
    try:
        yield connection
    finally:
        close(connection)


@contextmanager
def transaction(connection, *, write=True):
    """只允许最外层服务拥有事务；子操作不得嵌套或提前提交。"""
    if connection.in_transaction:
        raise RuntimeError("不能嵌套事务；由最外层操作负责提交。")
    connection.execute("BEGIN IMMEDIATE" if write else "BEGIN")
    try:
        yield connection
        connection.execute("COMMIT")
    except BaseException:
        if connection.in_transaction:
            connection.execute("ROLLBACK")
        raise


def get_db():
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE_PATH"], current_app.config["DB_BUSY_TIMEOUT_MS"])
    return g.db


def teardown_db(_error=None):
    connection = g.pop("db", None)
    if connection is not None:
        close(connection)

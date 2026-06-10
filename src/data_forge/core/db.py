from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from data_forge.core.schema import COLLECTIONS_TABLE_DDL, VEC0_DROP_TPL, VEC0_TABLE_TPL


def connect(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    _load_vec_extension(conn)
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute(COLLECTIONS_TABLE_DDL)
    conn.commit()


def ensure_vec_table(conn: sqlite3.Connection, collection_id: str, dimensions: int) -> None:
    sql = VEC0_TABLE_TPL.format(collection_id=collection_id, dimensions=dimensions)
    conn.execute(sql)
    conn.commit()


def drop_vec_table(conn: sqlite3.Connection, collection_id: str) -> None:
    sql = VEC0_DROP_TPL.format(collection_id=collection_id)
    conn.execute(sql)
    conn.commit()


def table_exists(conn: sqlite3.Connection, table_name: str) -> bool:
    cursor = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
        (table_name,),
    )
    return cursor.fetchone() is not None


def get_row_count(conn: sqlite3.Connection, table_name: str) -> int:
    cursor = conn.execute(f"SELECT COUNT(*) FROM [{table_name}]")
    result = cursor.fetchone()
    if result is None:
        return 0
    return int(result[0])


def fetch_all_rows(
    conn: sqlite3.Connection,
    table_name: str,
    id_column: str,
    body_column: str,
) -> list[dict[str, Any]]:
    cursor = conn.execute(
        f"SELECT rowid AS _df_rowid, [{id_column}] AS _df_id, [{body_column}] AS body FROM [{table_name}]"
    )
    return [dict(row) for row in cursor.fetchall()]


def _load_vec_extension(conn: sqlite3.Connection) -> None:
    try:
        conn.enable_load_extension(True)
        import sqlite_vec

        sqlite_vec.load(conn)
        conn.enable_load_extension(False)
    except (ImportError, sqlite3.OperationalError):
        conn.enable_load_extension(False)

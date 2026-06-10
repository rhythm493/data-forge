from __future__ import annotations

from pathlib import Path

from data_forge.core.db import (
    _load_vec_extension,
    connect,
    drop_vec_table,
    ensure_vec_table,
    fetch_all_rows,
    get_row_count,
    init_db,
    table_exists,
)


def test_connect_creates_db_file(db_path: Path) -> None:
    conn = connect(db_path)
    try:
        assert db_path.exists()
        assert conn.row_factory is not None
    finally:
        conn.close()


def test_connect_enables_wal_and_fk(db_path: Path) -> None:
    conn = connect(db_path)
    try:
        cursor = conn.execute("PRAGMA journal_mode")
        assert cursor.fetchone()[0] == "wal"
        cursor = conn.execute("PRAGMA foreign_keys")
        assert cursor.fetchone()[0] == 1
    finally:
        conn.close()


def test_load_vec_extension_succeeds(db_path: Path) -> None:
    conn = connect(db_path)
    try:
        _load_vec_extension(conn)
        cursor = conn.execute("SELECT vec_version()")
        assert cursor.fetchone() is not None
    finally:
        conn.close()


def test_init_db_creates_collections_table(db_path: Path) -> None:
    conn = connect(db_path)
    try:
        init_db(conn)
        assert table_exists(conn, "_df_collections")
        cursor = conn.execute("PRAGMA table_info(_df_collections)")
        columns = {row[1] for row in cursor.fetchall()}
        assert "id" in columns
        assert "name" in columns
        assert "table_name" in columns
        assert "body_column" in columns
        assert "provider" in columns
        assert "dimensions" in columns
    finally:
        conn.close()


def test_init_db_is_idempotent(db_path: Path) -> None:
    conn = connect(db_path)
    try:
        init_db(conn)
        init_db(conn)  # second call should not raise
        assert table_exists(conn, "_df_collections")
    finally:
        conn.close()


def test_ensure_and_drop_vec_table(db_path: Path) -> None:
    conn = connect(db_path)
    try:
        ensure_vec_table(conn, "test123", 4)
        assert table_exists(conn, "_df_vec_test123")
        drop_vec_table(conn, "test123")
        assert not table_exists(conn, "_df_vec_test123")
    finally:
        conn.close()


def test_drop_nonexistent_vec_table_does_not_raise(db_path: Path) -> None:
    conn = connect(db_path)
    try:
        drop_vec_table(conn, "nonexistent")  # should not raise
    finally:
        conn.close()


def test_table_exists_returns_false_for_missing(db_path: Path) -> None:
    conn = connect(db_path)
    try:
        assert not table_exists(conn, "nonexistent_table")
    finally:
        conn.close()


def test_get_row_count(db_path: Path) -> None:
    conn = connect(db_path)
    try:
        conn.execute("CREATE TABLE test_count (id INTEGER PRIMARY KEY, val TEXT)")
        conn.execute("INSERT INTO test_count (val) VALUES ('a'), ('b'), ('c')")
        conn.commit()
        assert get_row_count(conn, "test_count") == 3
    finally:
        conn.close()


def test_get_row_count_empty_table(db_path: Path) -> None:
    conn = connect(db_path)
    try:
        conn.execute("CREATE TABLE empty_t (id INTEGER PRIMARY KEY, val TEXT)")
        conn.commit()
        assert get_row_count(conn, "empty_t") == 0
    finally:
        conn.close()


def test_fetch_all_rows(db_path: Path) -> None:
    conn = connect(db_path)
    try:
        conn.execute("CREATE TABLE test_fetch (id INTEGER PRIMARY KEY, name TEXT, body TEXT)")
        conn.execute("INSERT INTO test_fetch (name, body) VALUES ('Alice', 'Hello')")
        conn.execute("INSERT INTO test_fetch (name, body) VALUES ('Bob', 'World')")
        conn.commit()
        rows = fetch_all_rows(conn, "test_fetch", "id", "body")
        assert len(rows) == 2
        assert rows[0]["_df_id"] == 1
        assert rows[0]["body"] == "Hello"
        assert rows[1]["_df_id"] == 2
        assert rows[1]["body"] == "World"
    finally:
        conn.close()

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from data_forge.core.db import connect, fetch_all_rows, init_db
from tests.helpers import MockEmbeddingProvider


@pytest.fixture
def mock_provider() -> MockEmbeddingProvider:
    return MockEmbeddingProvider()


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "test.db"


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


@pytest.fixture
def seed_table(db_path: Path) -> dict[str, Any]:
    conn = connect(db_path)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS articles ("
        "  id INTEGER PRIMARY KEY AUTOINCREMENT,"
        "  title TEXT,"
        "  content TEXT NOT NULL"
        ")"
    )
    conn.execute("INSERT INTO articles (title, content) VALUES (?, ?)", ("First", "Hello world"))
    conn.execute("INSERT INTO articles (title, content) VALUES (?, ?)", ("Second", "Python testing"))
    conn.execute("INSERT INTO articles (title, content) VALUES (?, ?)", ("Third", "semantic search with vectors"))
    conn.commit()
    conn.close()
    return {"table": "articles", "body_column": "content", "id_column": "rowid", "title_column": "title"}


@pytest.fixture(autouse=True)
def _patch_providers(monkeypatch: pytest.MonkeyPatch, mock_provider: MockEmbeddingProvider) -> None:
    import data_forge.cli.embed_cmd as embed_mod
    import data_forge.cli.ingest_cmd as ingest_mod
    import data_forge.cli.query_cmd as query_mod

    monkeypatch.setattr(embed_mod, "create_provider", lambda _settings: mock_provider)
    monkeypatch.setattr(query_mod, "create_provider", lambda _settings: mock_provider)
    monkeypatch.setattr(ingest_mod, "create_provider", lambda _settings: mock_provider)


@pytest.fixture
def embedded_collection(db_path: Path, seed_table: dict[str, Any]) -> str:
    conn = connect(db_path)
    init_db(conn)
    collection_id = str(uuid.uuid4())
    conn.execute(
        "INSERT INTO _df_collections (id, name, table_name, body_column, id_column, title_column, provider, model, dimensions) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (collection_id, "test_collection", seed_table["table"], seed_table["body_column"], seed_table["id_column"], seed_table["title_column"], "test", "test-model", 4),
    )
    vec_table = f"_df_vec_{collection_id}"
    conn.execute(
        f"CREATE VIRTUAL TABLE IF NOT EXISTS [{vec_table}] USING vec0(embedding FLOAT[4])"
    )
    rows = fetch_all_rows(conn, seed_table["table"], seed_table["id_column"], seed_table["body_column"])
    for r in rows:
        conn.execute(
            f"INSERT INTO [{vec_table}] (rowid, embedding) VALUES (?, ?)",
            (r["_df_rowid"], "[0.1, 0.2, 0.3, 0.4]"),
        )
    conn.execute("UPDATE _df_collections SET record_count = ? WHERE id = ?", (len(rows), collection_id))
    conn.commit()
    conn.close()
    return collection_id

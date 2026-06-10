from __future__ import annotations

COLLECTIONS_TABLE_DDL = """
CREATE TABLE IF NOT EXISTS _df_collections (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    table_name TEXT NOT NULL,
    body_column TEXT NOT NULL,
    id_column TEXT NOT NULL DEFAULT 'rowid',
    title_column TEXT DEFAULT '',
    provider TEXT NOT NULL,
    model TEXT NOT NULL,
    dimensions INTEGER NOT NULL,
    record_count INTEGER DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""

VEC0_TABLE_TPL = """
CREATE VIRTUAL TABLE IF NOT EXISTS [_df_vec_{collection_id}]
USING vec0(
    embedding FLOAT[{dimensions}]
);
"""

COLLECTION_INSERT = """
INSERT INTO _df_collections
(id, name, table_name, body_column, id_column, title_column, provider, model, dimensions)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
ON CONFLICT(name) DO UPDATE SET
    table_name = excluded.table_name,
    body_column = excluded.body_column,
    id_column = excluded.id_column,
    title_column = excluded.title_column,
    provider = excluded.provider,
    model = excluded.model,
    dimensions = excluded.dimensions,
    updated_at = datetime('now');
"""

COLLECTION_UPDATE_COUNT = """
UPDATE _df_collections SET record_count = ?, updated_at = datetime('now') WHERE id = ?
"""

COLLECTION_SELECT_BY_NAME = """
SELECT * FROM _df_collections WHERE name = ?
"""

COLLECTION_SELECT_ALL = """
SELECT * FROM _df_collections ORDER BY created_at DESC
"""

COLLECTION_DELETE = """
DELETE FROM _df_collections WHERE id = ?
"""

VEC0_DROP_TPL = "DROP TABLE IF EXISTS [_df_vec_{collection_id}]"

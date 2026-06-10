from __future__ import annotations

from pathlib import Path
from typing import Any

import sqlite3

from data_forge.core.db import connect
from data_forge.providers.base import EmbeddingProvider
from data_forge.queries import QueryResult


def hybrid_search(
    db_path: str | Path,
    collection_id: str,
    query_text: str,
    provider: EmbeddingProvider,
    *,
    where: str = "",
    limit: int = 10,
    oversample: int = 100,
) -> list[QueryResult]:
    conn = connect(Path(db_path))
    try:
        try:
            cursor = conn.execute(
                "SELECT table_name, id_column, title_column FROM _df_collections WHERE id = ?",
                (collection_id,),
            )
        except sqlite3.OperationalError:
            return []
        row = cursor.fetchone()
        if row is None:
            return []
        table_name = row["table_name"]
        id_column = row["id_column"]
        title_column = row["title_column"]

        query_vec = provider.embed(query_text)
        vec_sql = f"""
            SELECT rowid, distance
            FROM [_df_vec_{collection_id}]
            WHERE embedding MATCH ?
            AND k = ?
        """
        vec_cursor = conn.execute(vec_sql, (str(query_vec), oversample))
        vec_results = vec_cursor.fetchall()

        if not vec_results:
            return []

        row_ids = [r[0] for r in vec_results]
        scores = {r[0]: r[1] for r in vec_results}
        placeholders = ",".join("?" for _ in row_ids)

        data_sql = f"SELECT *, rowid AS _df_rid FROM [{table_name}] WHERE rowid IN ({placeholders})"
        params: list[Any] = list(row_ids)
        if where:
            data_sql += f" AND ({where})"
        data_cursor = conn.execute(data_sql, params)
        data_rows = data_cursor.fetchall()

        results = []
        for data_row in data_rows:
            actual_rid = data_row["_df_rid"]
            rid = str(data_row[id_column]) if id_column != "rowid" else str(actual_rid)
            row_data = dict(data_row)
            row_data.pop("_df_rid", None)
            row_data["_title"] = str(data_row[title_column]) if title_column else ""
            results.append(
                QueryResult(
                    id=rid,
                    score=scores[actual_rid],
                    data=row_data,
                )
            )
        results.sort(key=lambda r: r.score)
        return results[:limit]
    finally:
        conn.close()

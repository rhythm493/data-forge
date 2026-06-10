from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from data_forge.core.db import connect
from data_forge.providers.base import EmbeddingProvider


@dataclass(frozen=True)
class QueryResult:
    id: str
    score: float
    data: dict[str, Any]


def vector_search(
    db_path: str | Path,
    collection_id: str,
    query_text: str,
    provider: EmbeddingProvider,
    *,
    limit: int = 10,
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
        vec_cursor = conn.execute(vec_sql, (str(query_vec), limit))
        vec_results = vec_cursor.fetchall()

        if not vec_results:
            return []

        row_ids = [r[0] for r in vec_results]
        score_map = {r[0]: r[1] for r in vec_results}
        placeholders = ",".join("?" for _ in row_ids)
        data_cursor = conn.execute(
            f"SELECT *, rowid AS _df_rid FROM [{table_name}] WHERE rowid IN ({placeholders})",
            row_ids,
        )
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
                    score=score_map[actual_rid],
                    data=row_data,
                )
            )
        results.sort(key=lambda r: r.score)
        return results
    finally:
        conn.close()

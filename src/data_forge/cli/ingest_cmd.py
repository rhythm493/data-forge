from __future__ import annotations

import json
import uuid
from pathlib import Path

import typer
from rich.console import Console

from data_forge.core.config import get_settings
from data_forge.core.db import connect, drop_vec_table, ensure_vec_table, init_db
from data_forge.core.schema import COLLECTION_INSERT, COLLECTION_UPDATE_COUNT
from data_forge.ingestors.base import Ingestor
from data_forge.ingestors.csv_file import CSVFileIngestor
from data_forge.ingestors.json_stdin import JSONStdinIngestor
from data_forge.providers import create_provider

console = Console()


def ingest(
    source: str = typer.Argument(help="Source type: json or csv"),
    file: Path | None = typer.Argument(
        None,
        help="CSV file path (required for csv source)",
    ),
    name: str = typer.Option(..., "--name", "-n", help="Collection name"),
    body_field: str = typer.Option(
        ..., "--body-field", "-b", help="Field containing text to embed"
    ),
    id_field: str | None = typer.Option(
        None,
        "--id-field",
        "-i",
        help="Field to use as identifier",
    ),
    title_field: str | None = typer.Option(
        None,
        "--title-field",
        "-t",
        help="Field for display title",
    ),
    db: Path = typer.Option(
        None,
        "--db",
        help="Path to SQLite database",
    ),
) -> None:
    """Ingest data from JSON (stdin) or CSV (file), store, and embed."""
    settings = get_settings()
    db_path = db or settings.db_path
    conn = connect(db_path)
    try:
        init_db(conn)

        ingestor: Ingestor
        if source == "json":
            ingestor = JSONStdinIngestor(
                body_field=body_field,
                id_field=id_field,
                title_field=title_field,
            )
        elif source == "csv":
            if file is None:
                console.print("[red]✗[/red] CSV source requires a file path")
                raise typer.Exit(1)
            ingestor = CSVFileIngestor(
                file_path=file,
                body_field=body_field,
                id_field=id_field,
                title_field=title_field,
            )
        else:
            console.print(f"[red]✗[/red] Unknown source: {source}. Use 'json' or 'csv'.")
            raise typer.Exit(1)

        records = ingestor.read()
        if not records:
            console.print("[yellow]No records found[/yellow]")
            return

        table_name = f"_df_data_{name.replace('-', '_').replace(' ', '_')}"
        conn.execute(
            f"""
            CREATE TABLE IF NOT EXISTS [{table_name}] (
                record_id TEXT PRIMARY KEY,
                title TEXT DEFAULT '',
                body TEXT NOT NULL,
                metadata TEXT DEFAULT '{{}}'
            )
            """
        )

        for rec in records:
            conn.execute(
                f"INSERT OR REPLACE INTO [{table_name}] "
                f"(record_id, title, body, metadata) VALUES (?, ?, ?, ?)",
                (
                    rec.id,
                    rec.title,
                    rec.body,
                    json.dumps(rec.metadata),
                ),
            )
        conn.commit()

        existing = conn.execute(
            "SELECT id FROM _df_collections WHERE name = ?", (name,)
        ).fetchone()
        if existing:
            drop_vec_table(conn, existing["id"])
            conn.execute("DELETE FROM _df_collections WHERE id = ?", (existing["id"],))

        collection_id = str(uuid.uuid4())
        provider = create_provider(settings)

        texts = [r.body for r in records]
        response = provider.embed_batch(texts)

        conn.execute(
            COLLECTION_INSERT,
            (
                collection_id,
                name,
                table_name,
                body_field,
                "record_id",
                "title",
                settings.embedding_provider,
                provider.model_name,
                response.dimensions,
            ),
        )
        ensure_vec_table(conn, collection_id, response.dimensions)

        vec_table_name = f"_df_vec_{collection_id}"
        for i, (rec, emb) in enumerate(zip(records, response.embeddings)):
            conn.execute(
                f"INSERT INTO [{vec_table_name}] (rowid, embedding) VALUES (?, ?)",
                (i + 1, str(emb)),
            )

        conn.execute(COLLECTION_UPDATE_COUNT, (len(records), collection_id))
        conn.commit()

        console.print(
            f"[green]✓[/green] Ingested [bold]{len(records)}[/bold] records "
            f"into collection [bold]{name}[/bold] "
            f"using [cyan]{provider.model_name}[/cyan]"
        )
    finally:
        conn.close()

from __future__ import annotations

import logging
import time
import uuid
from pathlib import Path

import typer
from rich.console import Console
from rich.progress import Progress

from data_forge.core.config import get_settings
from data_forge.core.db import (
    connect,
    drop_vec_table,
    ensure_vec_table,
    fetch_all_rows,
    init_db,
    table_exists,
)
from data_forge.core.schema import COLLECTION_INSERT, COLLECTION_UPDATE_COUNT
from data_forge.providers import create_provider

console = Console()
logger = logging.getLogger(__name__)


def embed(
    table: str = typer.Argument(help="Name of existing table to embed"),
    body_field: str = typer.Argument(help="Column containing text to embed"),
    name: str = typer.Option("", "--name", help="Collection name (default: table name)"),
    id_field: str = typer.Option(
        "rowid",
        "--id-field",
        help="Column to use as record identifier",
    ),
    title_field: str = typer.Option("", "--title-field", help="Column for display title"),
    db: Path = typer.Option(
        None,
        "--db",
        help="Path to SQLite database",
    ),
) -> None:
    """Embed text from an existing table column and store vectors."""
    settings = get_settings()
    db_path = db or settings.db_path
    conn = connect(db_path)
    try:
        init_db(conn)

        if not table_exists(conn, table):
            console.print(f"[red]✗[/red] Table [bold]{table}[/bold] does not exist")
            raise typer.Exit(1)

        provider = create_provider(settings)
        collection_name = name or table

        existing = conn.execute(
            "SELECT id FROM _df_collections WHERE name = ?", (collection_name,)
        ).fetchone()
        if existing:
            drop_vec_table(conn, existing["id"])
            conn.execute("DELETE FROM _df_collections WHERE id = ?", (existing["id"],))

        collection_id = str(uuid.uuid4())

        rows = fetch_all_rows(conn, table, id_field, body_field)
        rows = [r for r in rows if r["body"] is not None]
        total = len(rows)
        if total == 0:
            console.print("[yellow]⚠[/yellow] No rows to embed")
            raise typer.Exit(0)

        batch_size = settings.batch_size

        with Progress() as progress:
            task = progress.add_task(
                f"[cyan]Embedding {total} records...[/cyan]",
                total=total,
            )

            # Embed first batch to resolve dimensions
            first_batch = rows[:batch_size]
            first_texts = [r["body"] for r in first_batch]
            logger.info("First batch: %d texts, %d chars", len(first_texts), sum(len(t) for t in first_texts))
            t0 = time.time()
            first_response = provider.embed_batch(first_texts)
            logger.info("First batch done in %.1fs", time.time() - t0)

            # Now dimensions are known — create vec0 table
            dimensions = first_response.dimensions
            conn.execute(
                COLLECTION_INSERT,
                (
                    collection_id,
                    collection_name,
                    table,
                    body_field,
                    id_field,
                    title_field,
                    settings.embedding_provider,
                    provider.model_name,
                    dimensions,
                ),
            )
            ensure_vec_table(conn, collection_id, dimensions)

            # Insert first batch vectors
            vec_table_name = f"_df_vec_{collection_id}"
            vec_conn = connect(db_path)
            try:
                for j, (row_data, emb) in enumerate(
                    zip(first_batch, first_response.embeddings)
                ):
                    vec_conn.execute(
                        f"INSERT INTO [{vec_table_name}] (rowid, embedding) VALUES (?, ?)",
                        (row_data["_df_rowid"], str(emb)),
                    )
                vec_conn.commit()
                progress.update(task, advance=len(first_batch))

                # Embed and insert remaining batches
                for i in range(batch_size, total, batch_size):
                    batch = rows[i : i + batch_size]
                    texts = [r["body"] for r in batch]
                    logger.info("Batch %d/%d: %d texts", i // batch_size + 1, (total + batch_size - 1) // batch_size, len(texts))
                    t0 = time.time()
                    response = provider.embed_batch(texts)
                    logger.info("Batch done in %.1fs", time.time() - t0)
                    for j, (row_data, emb) in enumerate(zip(batch, response.embeddings)):
                        vec_conn.execute(
                            f"INSERT INTO [{vec_table_name}] (rowid, embedding) VALUES (?, ?)",
                            (row_data["_df_rowid"], str(emb)),
                        )
                    vec_conn.commit()
                    progress.update(task, advance=len(batch))
                    time.sleep(settings.batch_delay)
            finally:
                vec_conn.close()

        conn.execute(COLLECTION_UPDATE_COUNT, (total, collection_id))
        conn.commit()

        console.print(
            f"[green]✓[/green] Embedded [bold]{total}[/bold] records "
            f"into collection [bold]{collection_name}[/bold] "
            f"using [cyan]{provider.model_name}[/cyan]"
        )
    finally:
        conn.close()

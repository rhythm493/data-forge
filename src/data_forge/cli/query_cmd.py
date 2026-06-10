from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

import typer
from rich.console import Console
from rich.table import Table

from data_forge.core.config import get_settings
from data_forge.core.db import connect
from data_forge.providers import create_provider
from data_forge.queries.hybrid import hybrid_search
from data_forge.queries.vector import vector_search

console = Console()


def query(
    text: str = typer.Argument(help="Natural language query"),
    collection: str = typer.Option(
        "",
        "--collection",
        "-c",
        help="Collection name (default: first collection)",
    ),
    where: str = typer.Option("", "--where", "-w", help="SQL WHERE clause filter"),
    limit: int = typer.Option(10, "--limit", "-l", help="Maximum results"),
    db: Path = typer.Option(
        None,
        "--db",
        help="Path to SQLite database",
    ),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON"),
) -> None:
    """Query the database using natural language semantic search."""
    settings = get_settings()
    db_path = db or settings.db_path
    provider = create_provider(settings)
    conn = connect(db_path)

    try:
        try:
            if collection:
                cursor = conn.execute(
                    "SELECT id FROM _df_collections WHERE name = ?",
                    (collection,),
                )
            else:
                cursor = conn.execute(
                    "SELECT id FROM _df_collections ORDER BY created_at DESC LIMIT 1"
                )
        except sqlite3.OperationalError:
            cursor = None

        row = cursor.fetchone() if cursor else None
        if row is None:
            console.print(
                "[red]✗[/red] No collections found. Run [bold]data-forge embed[/bold] first."
            )
            raise typer.Exit(1)

        collection_id = row["id"]

        results: list[Any]
        if where:
            results = hybrid_search(
                str(db_path),
                collection_id,
                text,
                provider,
                where=where,
                limit=limit,
            )
        else:
            results = vector_search(
                str(db_path),
                collection_id,
                text,
                provider,
                limit=limit,
            )

        if json_output:
            console.print_json(
                json.dumps(
                    [
                        {
                            "id": r.id,
                            "score": round(r.score, 4),
                            "title": r.data.get("_title", ""),
                            **{k: v for k, v in r.data.items() if not k.startswith("_")},
                        }
                        for r in results
                    ]
                )
            )
            return

        if not results:
            console.print("[yellow]No matching results found[/yellow]")
            return

        table_widget = Table(title=f"Results for: {text}")
        table_widget.add_column("Score", style="cyan")
        table_widget.add_column("Title")
        table_widget.add_column("ID")

        for r in results:
            title = r.data.get("_title", r.data.get("title", ""))
            table_widget.add_row(
                f"{r.score:.4f}",
                str(title)[:80],
                r.id,
            )

        console.print(table_widget)
    finally:
        conn.close()

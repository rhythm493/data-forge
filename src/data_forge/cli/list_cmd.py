from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from data_forge.core.config import get_settings
from data_forge.core.db import connect

console = Console()


def list_collections(
    db: Path = typer.Option(
        None,
        "--db",
        help="Path to SQLite database",
    ),
) -> None:
    """List all collections with embedding status."""
    settings = get_settings()
    db_path = db or settings.db_path
    conn = connect(db_path)
    try:
        cursor = conn.execute(
            """
            SELECT name, table_name, body_column, provider, model, dimensions,
                   record_count, created_at, updated_at
            FROM _df_collections
            ORDER BY created_at DESC
            """
        )
        rows = cursor.fetchall()

        if not rows:
            console.print("[yellow]No collections found[/yellow]")
            return

        table_widget = Table(title="Collections")
        table_widget.add_column("Name")
        table_widget.add_column("Table")
        table_widget.add_column("Provider")
        table_widget.add_column("Model")
        table_widget.add_column("Records")
        table_widget.add_column("Created")

        for row in rows:
            table_widget.add_row(
                row["name"],
                row["table_name"],
                row["provider"],
                row["model"],
                str(row["record_count"]),
                row["created_at"][:19],
            )

        console.print(table_widget)
    finally:
        conn.close()

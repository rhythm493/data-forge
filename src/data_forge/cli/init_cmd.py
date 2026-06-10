from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

from data_forge.core.config import get_settings
from data_forge.core.db import connect, init_db

console = Console()


def init(
    db: Path = typer.Option(
        None,
        "--db",
        help="Path to SQLite database",
    ),
) -> None:
    """Initialize the database with meta-tables for vector search."""
    settings = get_settings()
    db_path = db or settings.db_path
    conn = connect(db_path)
    try:
        init_db(conn)
        console.print(f"[green]✓[/green] Initialized [bold]{db_path}[/bold] with sqlite-vec support")
    finally:
        conn.close()

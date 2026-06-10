from __future__ import annotations

import logging
import os

import typer

from data_forge.cli.embed_cmd import embed
from data_forge.cli.ingest_cmd import ingest
from data_forge.cli.init_cmd import init
from data_forge.cli.list_cmd import list_collections
from data_forge.cli.query_cmd import query

if os.environ.get("DATA_FORGE_LOG_LEVEL"):
    logging.basicConfig(
        level=getattr(logging, os.environ["DATA_FORGE_LOG_LEVEL"].upper(), logging.INFO),
        format="[%(levelname)s] %(name)s: %(message)s",
    )

app = typer.Typer(
    name="data-forge",
    help="Attach semantic search to any SQLite database",
    no_args_is_help=True,
)

app.command()(init)
app.command()(embed)
app.command()(query)
app.command()(ingest)
app.command(name="list")(list_collections)

if __name__ == "__main__":
    app()

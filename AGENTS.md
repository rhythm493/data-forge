# data-forge — Agent Instructions

## Project Overview

data-forge is a CLI tool that attaches semantic search to any SQLite database.
It takes existing tables, adds vector embeddings to a text column, and enables
natural language queries. Built for AI agents to store and query structured data
with zero context cost.

## Project Layout

```
data-forge/
├── pyproject.toml
├── .env.example
├── AGENTS.md
├── ARCHITECTURE.md
├── src/data_forge/
│   ├── cli/         # Typer CLI commands
│   ├── core/        # DB connection, schema, config
│   ├── providers/   # Embedding provider implementations
│   ├── ingestors/   # Data ingestion from stdin/CSV
│   └── queries/     # Vector + hybrid search
├── tests/
└── examples/
```

## Development Practices

### TDD (Test-Driven Development)
- Write tests BEFORE implementation code
- Each module must have a corresponding test file
- Aim for 95%+ test coverage
- Run `pytest --cov=data_forge` to verify
- Use `unittest.mock` for external APIs (embedding providers)

### Code Quality
- Ruff for linting: `ruff check src/ tests/`
- mypy for type checking: `mypy src/`
- All functions must have type annotations (Python 3.12+)
- No `Any` types unless unavoidable
- No bare `except` clauses
- All paths use `pathlib.Path`

### CLI Conventions
- Typer for CLI framework
- Rich for terminal output (Tables, Progress)
- All commands accept `--db PATH` to specify target database
- Default DB: `./data_forge.db`
- JSON output available via `--json` flag on query

### Embedding Providers
- Protocol/ABC in `providers/base.py`
- Google provider is default (`data-forge[google]`)
- Providers are resolved by `DATA_FORGE_EMBEDDING_PROVIDER` env var
- Each provider must implement: `embed(text)`, `embed_batch(texts)`, `dimensions`, `model_name`

### Database
- sqlite-vec for vector storage (virtual tables)
- Never modify existing user tables
- Meta-tables use `_df_` prefix
- One vec0 virtual table per collection

### Testing
- `conftest.py` provides temp SQLite DB fixtures
- Mock embedding providers return fixed-dimension vectors
- Test CLI via Typer CliRunner
- Test providers with real model queries integration-test style

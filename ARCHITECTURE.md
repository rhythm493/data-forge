# data-forge Architecture

## Concept

Attach semantic search to any SQLite database. Bring your data however you like
(MCP export, CSV import, API dump) — data-forge adds vector embeddings to a
text column and lets you query with natural language. Everything stays in one
`.db` file. No servers, no daemons, no separate vector store.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────┐
│                    USER / AGENT                          │
│                                                          │
│  data-forge init    │    data-forge embed    │    query  │
│  data-forge ingest  │    data-forge re-embed │           │
└─────────┬───────────┴──────────┬─────────────┴──────────┘
          │                      │                        │
          ▼                      ▼                        ▼
┌─────────────────────┐ ┌───────────────────┐ ┌──────────────────────┐
│     CLI Layer        │ │     CLI Layer      │ │    CLI Layer         │
│   (typer + rich)     │ │  (typer + rich)    │ │  (typer + rich)      │
└─────────┬────────────┘ └─────────┬──────────┘ └──────────┬───────────┘
          │                        │                        │
          ▼                        ▼                        ▼
┌─────────────────────┐ ┌───────────────────┐ ┌──────────────────────┐
│    Ingestors         │ │  Embed Pipeline   │ │   Query Engine       │
│  ┌───────────────┐   │ │                   │ │ ┌────────────────┐  │
│  │ JSON stdin    │───┼─► 1. Read table     │ │ │ vec0 MATCH     │  │
│  └───────────────┘   │ │ 2. Embed column   │ │ │   (k=100)      │  │
│  ┌───────────────┐   │ │ 3. Store vectors  │ │ └───────┬────────┘  │
│  │ CSV file      │───┼─► 4. Update meta    │ │         │             │
│  └───────────────┘   │ │                   │ │ ┌───────▼────────┐  │
│                      │ └───────────────────┘ │ │ JOIN + WHERE   │  │
└─────────┬────────────┘                       │ │ Sort + Limit   │  │
          │                                    │ └────────────────┘  │
          ▼                                    └──────────────────────┘
┌─────────────────────┐
│   Providers          │
│  ┌─────────────────┐ │
│  │ Google (default)│ │
│  ├─────────────────┤ │
│  │ OpenAI          │ │
│  ├─────────────────┤ │
│  │ Local (SBERT)   │ │
│  └─────────────────┘ │
└───────────────────────┘
```

## Data Flow

### Ingest Path
```
External Data ──► Ingestor (JSON/CSV) ──► SQLite Table ──► Embed ──► vec0
```

### Embed Path (existing data)
```
SQLite Table + Column ──► Read rows ──► EmbeddingProvider.embed_batch() ──► vec0 virtual table
```

### Query Path
```
Natural Language Text ──► EmbeddingProvider.embed() ──► vec0 MATCH ──► JOIN source table ──► Results
                                   │
                          Optional: SQL WHERE filter
                                   │
                          Hybrid: vec0 + WHERE
```

## DB Schema (meta tables)

All meta-tables use `_df_` prefix to avoid conflicts.

### `_df_collections`
| Column | Type | Description |
|--------|------|-------------|
| id | TEXT | UUID primary key |
| name | TEXT | User-assigned collection name |
| table_name | TEXT | Source table being indexed |
| body_column | TEXT | Column containing embeddable text |
| id_column | TEXT | Column used as record identifier |
| title_column | TEXT | Column for display title |
| provider | TEXT | Embedding provider name |
| model | TEXT | Model name used for embeddings |
| dimensions | INTEGER | Embedding vector dimensions |
| record_count | INTEGER | Number of indexed records |
| created_at | TEXT | ISO timestamp |
| updated_at | TEXT | ISO timestamp |

### `_df_vec_{collection_id}` (sqlite-vec)
| Column | Type | Description |
|--------|------|-------------|
| rowid | INTEGER | Primary key (matches source rowid) |
| embedding | FLOAT[N] | Vector column (N = dimensions) |

## Embedding Provider Protocol

```python
class EmbeddingProvider(ABC):
    def embed(self, text: str) -> list[float]: ...
    def embed_batch(self, texts: list[str]) -> EmbeddingResponse: ...
    @property
    def dimensions(self) -> int: ...
    @property
    def model_name(self) -> str: ...
```

Resolved by factory function in `providers/__init__.py` based on
`DATA_FORGE_EMBEDDING_PROVIDER` env var. Default: `google`.

## Configuration (Environment Variables)

| Variable | Default | Required | Notes |
|----------|---------|----------|-------|
| DATA_FORGE_DB_PATH | ./data_forge.db | No | Default target |
| DATA_FORGE_EMBEDDING_PROVIDER | google | No | google, openai, local |
| DATA_FORGE_GOOGLE_API_KEY | — | For Google | Google AI Studio key |
| DATA_FORGE_OPENAI_API_KEY | — | For OpenAI | OpenAI API key |
| DATA_FORGE_BATCH_SIZE | 16 | No | Rows per embed API call |

## CLI Command Reference

```
data-forge init                    Initialize DB with meta-tables
data-forge embed                   Embed existing table column
data-forge query <text>            Natural language query
data-forge ingest json             Ingest JSON from stdin
data-forge ingest csv <file>       Ingest CSV file
data-forge list                    List collections
data-forge re-embed                Rebuild embeddings for a collection
```

## Directory Layout

```
src/data_forge/
├── __init__.py
├── cli/
│   ├── __init__.py
│   ├── app.py              # Typer app definition
│   ├── init_cmd.py
│   ├── ingest_cmd.py
│   ├── embed_cmd.py
│   ├── query_cmd.py
│   └── list_cmd.py
├── core/
│   ├── __init__.py
│   ├── config.py           # pydantic-settings
│   ├── db.py               # SQLite connection, sqlite-vec
│   └── schema.py           # Meta table definitions
├── providers/
│   ├── __init__.py         # Factory
│   ├── base.py             # ABC
│   ├── google.py
│   ├── openai.py
│   └── local.py
├── ingestors/
│   ├── __init__.py
│   ├── base.py             # ABC
│   ├── json_stdin.py
│   └── csv_file.py
└── queries/
    ├── __init__.py
    ├── vector.py           # Pure vector search
    └── hybrid.py           # Filtered vector search
```

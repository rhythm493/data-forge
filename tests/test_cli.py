from __future__ import annotations

import json
from pathlib import Path

from data_forge.core.db import connect, table_exists


def test_init_creates_db(db_path: Path, runner) -> None:
    from data_forge.cli.app import app

    result = runner.invoke(app, ["init", "--db", str(db_path)])
    assert result.exit_code == 0
    assert "Initialized" in result.stdout
    assert db_path.exists()
    conn = connect(db_path)
    try:
        assert table_exists(conn, "_df_collections")
    finally:
        conn.close()


def test_init_idempotent(db_path: Path, runner) -> None:
    from data_forge.cli.app import app

    runner.invoke(app, ["init", "--db", str(db_path)])
    result = runner.invoke(app, ["init", "--db", str(db_path)])
    assert result.exit_code == 0


def test_list_empty(db_path: Path, runner) -> None:
    from data_forge.cli.app import app

    runner.invoke(app, ["init", "--db", str(db_path)])
    result = runner.invoke(app, ["list", "--db", str(db_path)])
    assert result.exit_code == 0
    assert "No collections" in result.stdout


def test_embed_nonexistent_table(db_path: Path, runner) -> None:
    from data_forge.cli.app import app

    result = runner.invoke(app, [
        "embed", "nonexistent", "content",
        "--db", str(db_path),
    ])
    assert result.exit_code == 1
    assert "does not exist" in result.stdout


def test_embed_and_list(db_path: Path, seed_table, runner) -> None:
    from data_forge.cli.app import app

    result = runner.invoke(app, [
        "embed", "articles", "content",
        "--name", "my_articles",
        "--title-field", "title",
        "--db", str(db_path),
    ])
    assert result.exit_code == 0
    assert "Embedded" in result.stdout
    assert "3" in result.stdout

    result = runner.invoke(app, ["list", "--db", str(db_path)])
    assert result.exit_code == 0
    assert "my_articles" in result.stdout
    assert "3" in result.stdout


def test_query_basic(db_path: Path, seed_table, runner) -> None:
    from data_forge.cli.app import app

    runner.invoke(app, ["embed", "articles", "content", "--name", "qa", "--db", str(db_path)])
    result = runner.invoke(app, ["query", "hello", "--db", str(db_path)])
    assert result.exit_code == 0
    assert "Results for" in result.stdout


def test_query_json_output(db_path: Path, seed_table, runner) -> None:
    from data_forge.cli.app import app

    runner.invoke(app, ["embed", "articles", "content", "--name", "qa_json", "--db", str(db_path)])
    result = runner.invoke(app, ["query", "hello", "--db", str(db_path), "--json"])
    assert result.exit_code == 0
    parsed = json.loads(result.stdout.strip())
    assert isinstance(parsed, list)
    assert len(parsed) > 0
    assert "id" in parsed[0]
    assert "score" in parsed[0]


def test_query_no_collection(db_path: Path, runner) -> None:
    from data_forge.cli.app import app

    conn = connect(db_path)
    conn.close()
    result = runner.invoke(app, ["query", "hello", "--db", str(db_path)])
    assert result.exit_code == 1
    assert "No collections found" in result.stdout


def test_query_no_results(db_path: Path, seed_table, runner) -> None:
    from data_forge.cli.app import app

    runner.invoke(app, ["embed", "articles", "content", "--name", "nr", "--db", str(db_path)])
    result = runner.invoke(app, ["query", "xyznonexistent", "--db", str(db_path)])
    assert result.exit_code == 0
    assert "Results for" in result.stdout
    assert "Score" in result.stdout
    assert "ID" in result.stdout


def test_query_specific_collection(db_path: Path, seed_table, runner) -> None:
    from data_forge.cli.app import app

    runner.invoke(app, ["embed", "articles", "content", "--name", "c1", "--db", str(db_path)])
    result = runner.invoke(app, [
        "query", "test", "--collection", "c1", "--db", str(db_path),
    ])
    assert result.exit_code == 0
    assert "Results for" in result.stdout


def test_ingest_json_stdin(db_path: Path, runner) -> None:
    from data_forge.cli.app import app

    data = json.dumps([
        {"text": "hello world", "id": "1"},
        {"text": "second item", "id": "2"},
    ])
    result = runner.invoke(app, [
        "ingest", "json",
        "--name", "json_test",
        "--body-field", "text",
        "--id-field", "id",
        "--db", str(db_path),
    ], input=data)
    assert result.exit_code == 0
    assert "Ingested" in result.stdout
    assert "2" in result.stdout

    list_result = runner.invoke(app, ["list", "--db", str(db_path)])
    assert "json_test" in list_result.stdout


def test_ingest_csv_file(db_path: Path, runner, tmp_path: Path) -> None:
    from data_forge.cli.app import app

    csv_path = tmp_path / "data.csv"
    csv_path.write_text("body,id,title\nhello world,1,First\npython rocks,2,Second\n")

    result = runner.invoke(app, [
        "ingest", "csv", str(csv_path),
        "--name", "csv_test",
        "--body-field", "body",
        "--id-field", "id",
        "--title-field", "title",
        "--db", str(db_path),
    ])
    assert result.exit_code == 0
    assert "Ingested" in result.stdout
    assert "2" in result.stdout
    assert "csv_test" in result.stdout


def test_ingest_csv_no_file(db_path: Path, runner) -> None:
    from data_forge.cli.app import app

    result = runner.invoke(app, [
        "ingest", "csv",
        "--name", "bad",
        "--body-field", "content",
        "--db", str(db_path),
    ])
    assert result.exit_code == 1
    assert "requires a file" in result.stdout


def test_ingest_unknown_source(db_path: Path, runner) -> None:
    from data_forge.cli.app import app

    result = runner.invoke(app, [
        "ingest", "xml",
        "--name", "bad",
        "--body-field", "content",
        "--db", str(db_path),
    ])
    assert result.exit_code == 1
    assert "Unknown source" in result.stdout


def test_ingest_empty_json(db_path: Path, runner) -> None:
    from data_forge.cli.app import app

    result = runner.invoke(app, [
        "ingest", "json",
        "--name", "empty",
        "--body-field", "text",
        "--db", str(db_path),
    ], input=json.dumps([]))
    assert result.exit_code == 0
    assert "No records found" in result.stdout


def test_embed_with_custom_id_field(db_path: Path, runner, tmp_path: Path) -> None:
    from data_forge.cli.app import app

    conn = connect(db_path)
    conn.execute("CREATE TABLE custom (uid TEXT PRIMARY KEY, content TEXT)")
    conn.execute("INSERT INTO custom (uid, content) VALUES ('a1', 'first'), ('b2', 'second')")
    conn.commit()
    conn.close()

    result = runner.invoke(app, [
        "embed", "custom", "content",
        "--name", "custom_id",
        "--id-field", "uid",
        "--db", str(db_path),
    ])
    assert result.exit_code == 0
    assert "Embedded" in result.stdout
    assert "2" in result.stdout


def test_end_to_end_embed_query_json(db_path: Path, seed_table, runner) -> None:
    from data_forge.cli.app import app

    runner.invoke(app, ["embed", "articles", "content", "--name", "e2e", "--db", str(db_path)])
    result = runner.invoke(app, ["query", "hello", "--db", str(db_path), "--json"])
    assert result.exit_code == 0
    parsed = json.loads(result.stdout.strip())
    assert len(parsed) == 3
    ids = {r["id"] for r in parsed}
    assert ids == {"1", "2", "3"} or ids == {1, 2, 3}


def test_cli_hybrid_with_where(db_path: Path, seed_table, runner) -> None:
    from data_forge.cli.app import app

    runner.invoke(app, ["embed", "articles", "content", "--name", "hw", "--title-field", "title", "--db", str(db_path)])
    result = runner.invoke(app, [
        "query", "hello", "--where", "title = 'First'", "--db", str(db_path), "--json",
    ])
    assert result.exit_code == 0
    parsed = json.loads(result.stdout.strip())
    assert len(parsed) == 1
    assert parsed[0]["title"] == "First"


def test_cli_hybrid_with_where_no_match(db_path: Path, seed_table, runner) -> None:
    from data_forge.cli.app import app

    runner.invoke(app, ["embed", "articles", "content", "--name", "hwn", "--db", str(db_path)])
    result = runner.invoke(app, [
        "query", "hello", "--where", "1=0", "--db", str(db_path),
    ])
    assert result.exit_code == 0
    assert "No matching results" in result.stdout


def test_reembed_same_name_replaces_collection(db_path: Path, seed_table, runner) -> None:
    from data_forge.cli.app import app

    runner.invoke(app, ["embed", "articles", "content", "--name", "re", "--db", str(db_path)])
    result = runner.invoke(app, [
        "embed", "articles", "content", "--name", "re", "--db", str(db_path),
    ])
    assert result.exit_code == 0
    assert "Embedded" in result.stdout

    list_result = runner.invoke(app, ["list", "--db", str(db_path)])
    assert "re" in list_result.stdout
    assert "3" in list_result.stdout


def test_ingest_same_name_replaces(db_path: Path, runner) -> None:
    from data_forge.cli.app import app

    data = json.dumps([{"text": "first"}])
    runner.invoke(app, ["ingest", "json", "--name", "dup", "--body-field", "text", "--db", str(db_path)], input=data)
    result = runner.invoke(app, ["ingest", "json", "--name", "dup", "--body-field", "text", "--db", str(db_path)], input=data)
    assert result.exit_code == 0
    assert "Ingested" in result.stdout

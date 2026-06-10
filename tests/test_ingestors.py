from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from data_forge.ingestors.csv_file import CSVFileIngestor
from data_forge.ingestors.json_stdin import JSONStdinIngestor


def test_json_stdin_array(monkeypatch: pytest.MonkeyPatch) -> None:
    data = [
        {"content": "hello world", "id": "1"},
        {"content": "foo bar", "id": "2"},
    ]
    monkeypatch.setattr(sys, "stdin", type("Stdin", (), {"read": lambda self: json.dumps(data)})())
    ingestor = JSONStdinIngestor(body_field="content")
    records = ingestor.read()
    assert len(records) == 2
    assert records[0].body == "hello world"
    assert records[1].body == "foo bar"


def test_json_stdin_single_dict(monkeypatch: pytest.MonkeyPatch) -> None:
    data = {"content": "single record"}
    monkeypatch.setattr(sys, "stdin", type("Stdin", (), {"read": lambda self: json.dumps(data)})())
    ingestor = JSONStdinIngestor(body_field="content")
    records = ingestor.read()
    assert len(records) == 1
    assert records[0].body == "single record"


def test_json_stdin_with_id_and_title(monkeypatch: pytest.MonkeyPatch) -> None:
    data = [
        {"content": "test", "id_field": "42", "name": "My Title"},
    ]
    monkeypatch.setattr(sys, "stdin", type("Stdin", (), {"read": lambda self: json.dumps(data)})())
    ingestor = JSONStdinIngestor(body_field="content", id_field="id_field", title_field="name")
    records = ingestor.read()
    assert len(records) == 1
    assert records[0].id == "42"
    assert records[0].title == "My Title"
    assert records[0].body == "test"


def test_json_stdin_metadata(monkeypatch: pytest.MonkeyPatch) -> None:
    data = [
        {"content": "test", "author": "Alice", "tags": ["python"]},
    ]
    monkeypatch.setattr(sys, "stdin", type("Stdin", (), {"read": lambda self: json.dumps(data)})())
    ingestor = JSONStdinIngestor(body_field="content")
    records = ingestor.read()
    assert records[0].metadata == {"author": "Alice", "tags": ["python"]}


def test_json_stdin_id_and_title_excluded_from_metadata(monkeypatch: pytest.MonkeyPatch) -> None:
    data = [
        {"content": "test", "uid": "1", "ttl": "Doc", "extra": "keep"},
    ]
    monkeypatch.setattr(sys, "stdin", type("Stdin", (), {"read": lambda self: json.dumps(data)})())
    ingestor = JSONStdinIngestor(body_field="content", id_field="uid", title_field="ttl")
    records = ingestor.read()
    assert "uid" not in records[0].metadata
    assert "ttl" not in records[0].metadata
    assert records[0].metadata["extra"] == "keep"


def test_csv_file(tmp_path: Path) -> None:
    csv_path = tmp_path / "test.csv"
    csv_path.write_text("content,author,tags\nhello,Alice,dev\nworld,Bob,ops\n")
    ingestor = CSVFileIngestor(file_path=csv_path, body_field="content")
    records = ingestor.read()
    assert len(records) == 2
    assert records[0].body == "hello"
    assert records[1].body == "world"
    assert records[0].metadata["author"] == "Alice"


def test_csv_file_with_id_and_title(tmp_path: Path) -> None:
    csv_path = tmp_path / "test.csv"
    csv_path.write_text("content,uid,title\nhello,1,First\nworld,2,Second\n")
    ingestor = CSVFileIngestor(file_path=csv_path, body_field="content", id_field="uid", title_field="title")
    records = ingestor.read()
    assert records[0].id == "1"
    assert records[0].title == "First"
    assert records[0].body == "hello"
    assert records[1].id == "2"
    assert records[1].title == "Second"


def test_csv_file_empty(tmp_path: Path) -> None:
    csv_path = tmp_path / "empty.csv"
    csv_path.write_text("content\n")
    ingestor = CSVFileIngestor(file_path=csv_path, body_field="content")
    records = ingestor.read()
    assert records == []


def test_csv_auto_id_for_missing_field(tmp_path: Path) -> None:
    csv_path = tmp_path / "test.csv"
    csv_path.write_text("content\nhello\nworld\n")
    ingestor = CSVFileIngestor(file_path=csv_path, body_field="content")
    records = ingestor.read()
    assert records[0].id == "0"
    assert records[1].id == "1"

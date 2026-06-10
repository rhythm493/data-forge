from __future__ import annotations

from pathlib import Path

from data_forge.queries.hybrid import hybrid_search
from data_forge.queries.vector import vector_search
from tests.helpers import MockEmbeddingProvider


def test_vector_search_returns_results(
    db_path: Path, embedded_collection: str, mock_provider: MockEmbeddingProvider
) -> None:
    results = vector_search(
        db_path, embedded_collection, "hello world", mock_provider, limit=10
    )
    assert len(results) == 3
    assert results[0].score >= 0
    assert results[0].id in ("1", "2", "3")
    assert "_title" in results[0].data


def test_vector_search_respects_limit(
    db_path: Path, embedded_collection: str, mock_provider: MockEmbeddingProvider
) -> None:
    results = vector_search(db_path, embedded_collection, "test", mock_provider, limit=1)
    assert len(results) == 1


def test_vector_search_returns_all_top_k(
    db_path: Path, embedded_collection: str, mock_provider: MockEmbeddingProvider
) -> None:
    results = vector_search(db_path, embedded_collection, "zzzzzzzzz", mock_provider, limit=10)
    assert len(results) == 3  # vec0 always returns nearest neighbors


def test_vector_search_no_collection(
    db_path: Path, mock_provider: MockEmbeddingProvider
) -> None:
    results = vector_search(db_path, "nonexistent-id", "hello", mock_provider, limit=10)
    assert results == []


def test_hybrid_search_returns_results(
    db_path: Path, embedded_collection: str, mock_provider: MockEmbeddingProvider
) -> None:
    results = hybrid_search(
        db_path, embedded_collection, "hello world", mock_provider, limit=10
    )
    assert len(results) == 3
    assert results[0].score >= 0


def test_hybrid_search_with_where(
    db_path: Path, embedded_collection: str, mock_provider: MockEmbeddingProvider
) -> None:
    results = hybrid_search(
        db_path,
        embedded_collection,
        "hello world",
        mock_provider,
        where="title = 'First'",
        limit=10,
    )
    assert len(results) == 1
    assert results[0].data["title"] == "First"


def test_hybrid_search_returns_all_top_k(
    db_path: Path, embedded_collection: str, mock_provider: MockEmbeddingProvider
) -> None:
    results = hybrid_search(
        db_path, embedded_collection, "zzzzzzzzz", mock_provider, limit=10
    )
    assert len(results) == 3  # vec0 always returns nearest neighbors


def test_hybrid_search_no_collection(
    db_path: Path, mock_provider: MockEmbeddingProvider
) -> None:
    results = hybrid_search(db_path, "nonexistent-id", "hello", mock_provider, limit=10)
    assert results == []


def test_hybrid_search_with_where_no_match(
    db_path: Path, embedded_collection: str, mock_provider: MockEmbeddingProvider
) -> None:
    results = hybrid_search(
        db_path,
        embedded_collection,
        "hello",
        mock_provider,
        where="title = 'Nonexistent'",
        limit=10,
    )
    assert len(results) == 0

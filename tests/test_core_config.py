from __future__ import annotations

from pathlib import Path

import pytest

from data_forge.core.config import Settings, get_settings


def test_default_settings() -> None:
    settings = Settings(_env_file=None)
    assert settings.db_path == Path("./data_forge.db")
    assert settings.embedding_provider == "local"
    assert settings.local_model == "Qwen/Qwen3-Embedding-0.6B"
    assert settings.google_api_key == ""
    assert settings.openai_api_key == ""
    assert settings.batch_size == 16
    assert settings.max_seq_length == 512


def test_env_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATA_FORGE_DB_PATH", "/tmp/custom.db")
    monkeypatch.setenv("DATA_FORGE_EMBEDDING_PROVIDER", "openai")
    monkeypatch.setenv("DATA_FORGE_OPENAI_API_KEY", "sk-test")
    monkeypatch.setenv("DATA_FORGE_BATCH_SIZE", "32")
    monkeypatch.setenv("DATA_FORGE_MAX_SEQ_LENGTH", "256")
    settings = Settings()
    assert settings.db_path == Path("/tmp/custom.db")
    assert settings.embedding_provider == "openai"
    assert settings.openai_api_key == "sk-test"
    assert settings.batch_size == 32
    assert settings.max_seq_length == 256


def test_settings_are_frozen() -> None:
    settings = Settings(_env_file=None)
    with pytest.raises(Exception):
        settings.db_path = Path("/other.db")  # type: ignore[misc]


def test_get_settings_returns_instance() -> None:
    s = get_settings()
    assert isinstance(s, Settings)

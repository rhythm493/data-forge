from __future__ import annotations

import pytest

from data_forge.core.config import Settings
from data_forge.providers import create_provider
from data_forge.providers.base import EmbeddingProvider, EmbeddingResponse


def test_abc_cannot_be_instantiated() -> None:
    with pytest.raises(TypeError):
        EmbeddingProvider()  # type: ignore[abstract]


def test_mock_provider(mock_provider: EmbeddingProvider) -> None:
    vec = mock_provider.embed("hello")
    assert len(vec) == 4
    assert all(isinstance(v, float) for v in vec)

    resp = mock_provider.embed_batch(["a", "b"])
    assert isinstance(resp, EmbeddingResponse)
    assert len(resp.embeddings) == 2
    assert resp.dimensions == 4
    assert resp.model == "test-model"

    assert mock_provider.dimensions == 4
    assert mock_provider.model_name == "test-model"


def test_factory_returns_google(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATA_FORGE_EMBEDDING_PROVIDER", "google")
    monkeypatch.setenv("DATA_FORGE_GOOGLE_API_KEY", "test-key")
    settings = Settings()
    provider = create_provider(settings)
    from data_forge.providers.google import GoogleEmbeddingProvider

    assert isinstance(provider, GoogleEmbeddingProvider)
    assert provider.model_name == "gemini-embedding-2"


def test_factory_returns_openai(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATA_FORGE_EMBEDDING_PROVIDER", "openai")
    monkeypatch.setenv("DATA_FORGE_OPENAI_API_KEY", "sk-test")
    settings = Settings()
    provider = create_provider(settings)
    from data_forge.providers.openai import OpenAIEmbeddingProvider

    assert isinstance(provider, OpenAIEmbeddingProvider)
    assert provider.model_name == "text-embedding-3-small"


def test_factory_returns_local(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATA_FORGE_EMBEDDING_PROVIDER", "local")
    settings = Settings()
    provider = create_provider(settings)
    from data_forge.providers.local import LocalEmbeddingProvider

    assert isinstance(provider, LocalEmbeddingProvider)
    assert provider.model_name == "Qwen/Qwen3-Embedding-0.6B"


def test_factory_raises_for_unknown(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATA_FORGE_EMBEDDING_PROVIDER", "nonexistent")
    settings = Settings()
    with pytest.raises(ValueError, match="Unknown embedding provider"):
        create_provider(settings)


def test_google_provider_requires_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    from data_forge.providers.google import GoogleEmbeddingProvider

    provider = GoogleEmbeddingProvider(api_key="")
    mock_models = type("models", (), {"embed_content": lambda *a, **kw: (_ for _ in ()).throw(ValueError("API key required"))})()
    monkeypatch.setattr(provider, "_ensure_client", lambda: None)
    provider._client = type("client", (), {"models": mock_models})()
    with pytest.raises(ValueError, match="API key required"):
        provider.embed("test")


def test_openai_provider_requires_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    from data_forge.providers.openai import OpenAIEmbeddingProvider

    provider = OpenAIEmbeddingProvider(api_key="")
    mock_embeddings = type("embeddings", (), {"create": lambda *a, **kw: (_ for _ in ()).throw(ValueError("API key required"))})()
    monkeypatch.setattr(provider, "_ensure_client", lambda: None)
    provider._client = type("client", (), {"embeddings": mock_embeddings})()
    with pytest.raises(ValueError, match="API key required"):
        provider.embed("test")

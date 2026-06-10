from __future__ import annotations

from data_forge.core.config import Settings
from data_forge.providers.base import EmbeddingProvider
from data_forge.providers.google import GoogleEmbeddingProvider
from data_forge.providers.local import LocalEmbeddingProvider
from data_forge.providers.openai import OpenAIEmbeddingProvider


def create_provider(settings: Settings) -> EmbeddingProvider:
    provider_name = settings.embedding_provider.lower()
    if provider_name == "google":
        return GoogleEmbeddingProvider(api_key=settings.google_api_key)
    if provider_name == "openai":
        return OpenAIEmbeddingProvider(api_key=settings.openai_api_key)
    if provider_name == "local":
        return LocalEmbeddingProvider(
            model_name=settings.local_model,
            max_seq_length=settings.max_seq_length,
        )
    msg = f"Unknown embedding provider: {provider_name}. Choose: google, openai, local"
    raise ValueError(msg)

from __future__ import annotations

from typing import Any

from data_forge.providers.base import EmbeddingProvider, EmbeddingResponse


class OpenAIEmbeddingProvider(EmbeddingProvider):
    def __init__(self, api_key: str, model: str | None = None) -> None:
        self._model = model or "text-embedding-3-small"
        self._api_key = api_key
        self._client: Any = None
        self._dimensions: int = 1536

    def _ensure_client(self) -> None:
        if self._client is not None:
            return
        from openai import OpenAI

        self._client = OpenAI(api_key=self._api_key)

    def embed(self, text: str) -> list[float]:
        self._ensure_client()
        response = self._client.embeddings.create(
            model=self._model,
            input=text,
        )
        emb = list(response.data[0].embedding)
        self._dimensions = len(emb)
        return emb

    def embed_batch(self, texts: list[str]) -> EmbeddingResponse:
        self._ensure_client()
        response = self._client.embeddings.create(
            model=self._model,
            input=texts,
        )
        embeddings = [list(d.embedding) for d in response.data]
        if embeddings:
            self._dimensions = len(embeddings[0])
        return EmbeddingResponse(
            embeddings=embeddings,
            model=self._model,
            dimensions=self._dimensions,
        )

    @property
    def dimensions(self) -> int:
        self._ensure_client()
        return self._dimensions

    @property
    def model_name(self) -> str:
        return self._model

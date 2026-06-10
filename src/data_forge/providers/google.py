from __future__ import annotations

from typing import Any

from data_forge.providers.base import EmbeddingProvider, EmbeddingResponse


class GoogleEmbeddingProvider(EmbeddingProvider):
    def __init__(self, api_key: str, model: str | None = None) -> None:
        self._model = model or "gemini-embedding-2"
        self._api_key = api_key
        self._client: Any = None
        self._dimensions: int = 0

    def _ensure_client(self) -> None:
        if self._client is not None:
            return
        from google import genai

        self._client = genai.Client(api_key=self._api_key)

    def embed(self, text: str) -> list[float]:
        self._ensure_client()
        result = self._client.models.embed_content(
            model=self._model,
            contents=text,
        )
        emb = list(result.embeddings[0].values)
        self._dimensions = len(emb)
        return emb

    def embed_batch(self, texts: list[str]) -> EmbeddingResponse:
        self._ensure_client()
        embeddings = []
        for text in texts:
            result = self._client.models.embed_content(
                model=self._model,
                contents=text,
            )
            emb = list(result.embeddings[0].values)
            embeddings.append(emb)
        if embeddings:
            self._dimensions = len(embeddings[0])
        return EmbeddingResponse(
            embeddings=embeddings,
            model=self._model,
            dimensions=self._dimensions,
        )

    @property
    def batch_size(self) -> int:
        return 1

    @property
    def dimensions(self) -> int:
        self._ensure_client()
        return self._dimensions

    @property
    def model_name(self) -> str:
        return self._model

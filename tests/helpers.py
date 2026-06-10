from __future__ import annotations

from data_forge.providers.base import EmbeddingProvider, EmbeddingResponse


class MockEmbeddingProvider(EmbeddingProvider):
    def __init__(self, dims: int = 4) -> None:
        self._dims = dims
        self._model = "test-model"

    def embed(self, text: str) -> list[float]:
        val = float(hash(text) % 1000) / 1000.0
        return [val] * self._dims

    def embed_batch(self, texts: list[str]) -> EmbeddingResponse:
        return EmbeddingResponse(
            embeddings=[self.embed(t) for t in texts],
            model=self._model,
            dimensions=self._dims,
        )

    @property
    def dimensions(self) -> int:
        return self._dims

    @property
    def model_name(self) -> str:
        return self._model

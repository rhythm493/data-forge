from __future__ import annotations

import logging
import time
from typing import Any, cast

import numpy as np

from data_forge.providers.base import EmbeddingProvider, EmbeddingResponse

logger = logging.getLogger(__name__)


class LocalEmbeddingProvider(EmbeddingProvider):
    def __init__(self, model_name: str | None = None, max_seq_length: int = 512) -> None:
        self._model_name = model_name or "Qwen/Qwen3-Embedding-0.6B"
        self._max_seq_length = max_seq_length
        self._model: Any = None
        self._dimensions: int = 1024

    def _ensure_model(self) -> None:
        if self._model is not None:
            return
        from sentence_transformers import SentenceTransformer

        logger.info("Loading model %s ...", self._model_name)
        t0 = time.time()
        self._model = SentenceTransformer(
            self._model_name,
            processor_kwargs={"padding_side": "left"},
        )
        self._model.max_seq_length = self._max_seq_length
        self._dimensions = int(self._model.get_embedding_dimension())
        logger.info(
            "Model loaded in %.1fs | dims=%d max_seq=%s (configured=%s)",
            time.time() - t0,
            self._dimensions,
            self._model.max_seq_length,
            self._max_seq_length,
        )

    def embed(self, text: str) -> list[float]:
        self._ensure_model()
        emb = self._model.encode(text, show_progress_bar=False)
        return cast("list[float]", np.asarray(emb).tolist())

    def embed_batch(self, texts: list[str]) -> EmbeddingResponse:
        self._ensure_model()
        n = len(texts)
        logger.info("Encoding %d texts (total chars: %d) ...", n, sum(len(t) for t in texts))
        t0 = time.time()
        embeddings = self._model.encode(texts, show_progress_bar=True)
        elapsed = time.time() - t0
        logger.info("Encoded %d texts in %.1fs (%.1f ms/text)", n, elapsed, elapsed / n * 1000)
        return EmbeddingResponse(
            embeddings=np.asarray(embeddings).tolist(),
            model=self._model_name,
            dimensions=self._dimensions,
        )

    @property
    def dimensions(self) -> int:
        self._ensure_model()
        return self._dimensions

    @property
    def model_name(self) -> str:
        return self._model_name

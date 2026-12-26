"""Turn text into vectors with a multilingual E5 model."""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer

EMBEDDING_MODEL = "intfloat/multilingual-e5-small"
EMBEDDING_REVISION = "614241f622f53c4eeff9890bdc4f31cfecc418b3"


class Embedder:
    def __init__(
        self,
        model_name: str = EMBEDDING_MODEL,
        revision: str = EMBEDDING_REVISION,
        model: SentenceTransformer | None = None,
    ):
        self.model_name = model_name
        self.revision = revision
        if model is None:
            from sentence_transformers import SentenceTransformer  # slow to import, so only when it is needed

            model = SentenceTransformer(model_name, revision=revision, device="cpu")
        self._model = model

    def embed_query(self, text: str) -> np.ndarray:
        return self._encode([f"query: {text}"])[0]

    def embed_passages(self, texts: list[str]) -> np.ndarray:
        return self._encode([f"passage: {text}" for text in texts])

    def count_tokens(self, text: str) -> int:
        return len(self._model.tokenizer.encode(text, add_special_tokens=False, verbose=False))

    def _encode(self, texts: list[str]) -> np.ndarray:
        return self._model.encode(
            texts, batch_size=32, normalize_embeddings=True, show_progress_bar=len(texts) > 100
        )

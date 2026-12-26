"""Reorder candidates with a cross-encoder, which reads question and passage together."""

from __future__ import annotations

from typing import TYPE_CHECKING

from rag.models import Hit

if TYPE_CHECKING:
    from sentence_transformers import CrossEncoder

RERANKING_MODEL = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"
RERANKING_REVISION = "1427fd652930e4ba29e8149678df786c240d8825"


class Reranker:
    def __init__(
        self,
        model_name: str = RERANKING_MODEL,
        revision: str = RERANKING_REVISION,
        model: CrossEncoder | None = None,
    ):
        self.model_name = model_name
        self.revision = revision
        if model is None:
            from sentence_transformers import CrossEncoder  # slow to import, so only when it is needed

            model = CrossEncoder(model_name, revision=revision, device="cpu")
        self._model = model

    def rerank(self, query: str, hits: list[Hit], texts: dict[str, str]) -> list[Hit]:
        if not hits:
            return []
        pairs = [(query, texts[hit.chunk_id]) for hit in hits]
        scores = self._model.predict(pairs, show_progress_bar=False)
        scored = [Hit(hit.chunk_id, float(score)) for hit, score in zip(hits, scores, strict=True)]
        return sorted(scored, key=lambda hit: (-hit.score, hit.chunk_id))

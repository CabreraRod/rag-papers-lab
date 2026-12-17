"""Reorder candidates with a cross-encoder, which reads question and passage together."""

from sentence_transformers import CrossEncoder

from rag.models import Hit

RERANKING_MODEL = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"


class Reranker:
    def __init__(self, model_name: str = RERANKING_MODEL, model: CrossEncoder | None = None):
        self.model_name = model_name
        self._model = model or CrossEncoder(model_name, device="cpu")

    def rerank(self, query: str, hits: list[Hit], texts: dict[str, str]) -> list[Hit]:
        if not hits:
            return []
        pairs = [(query, texts[hit.chunk_id]) for hit in hits]
        scores = self._model.predict(pairs, show_progress_bar=False)
        scored = [Hit(hit.chunk_id, float(score)) for hit, score in zip(hits, scores, strict=True)]
        return sorted(scored, key=lambda hit: (-hit.score, hit.chunk_id))

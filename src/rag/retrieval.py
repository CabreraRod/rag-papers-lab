"""The retrieval variants compared in the evaluation."""

import time
from collections import defaultdict
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Literal, Protocol, get_args

import numpy as np

from rag.bm25 import BM25
from rag.models import Chunk, Hit

Variant = Literal["bm25", "dense", "hybrid", "dense_rerank", "hybrid_rerank", "hybrid_rerank_30"]
RERANKED = {"dense_rerank": "dense", "hybrid_rerank": "hybrid", "hybrid_rerank_30": "hybrid"}
CANDIDATES = 20  # taken from each list, and kept after fusion
MORE_CANDIDATES = {"hybrid_rerank_30": 30}  # kept after fusion instead


class QueryEmbedder(Protocol):
    def embed_query(self, text: str) -> np.ndarray: ...


class VectorStore(Protocol):
    def search(self, vector: np.ndarray, k: int) -> list[Hit]: ...


class HitReranker(Protocol):
    def rerank(self, query: str, hits: list[Hit], texts: dict[str, str]) -> list[Hit]: ...


@dataclass(frozen=True)
class SearchResult:
    hits: list[Hit]
    timings_ms: dict[str, float]
    before: list[Hit] = field(default_factory=list)  # the order re-ranking received, if it ran


def rrf(rankings: list[list[Hit]], k: int = 60, limit: int = CANDIDATES) -> list[Hit]:
    """Reciprocal Rank Fusion: combine positions, since the scores are not comparable."""
    scores: dict[str, float] = defaultdict(float)
    for ranking in rankings:
        for rank, hit in enumerate(ranking, start=1):
            scores[hit.chunk_id] += 1 / (k + rank)
    ranked = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
    return [Hit(chunk_id, score) for chunk_id, score in ranked[:limit]]


class Retriever:
    def __init__(
        self,
        embedder: QueryEmbedder,
        store: VectorStore,
        bm25: BM25,
        chunks: list[Chunk],
        reranker: HitReranker | None = None,
        rrf_k: int = 60,
        rerank_texts: dict[str, str] | None = None,
    ):
        self.embedder = embedder
        self.store = store
        self.bm25 = bm25
        self.texts = {chunk.id: chunk.text for chunk in chunks}
        self.rerank_texts = rerank_texts or self.texts
        self.reranker = reranker
        self.rrf_k = rrf_k

    def search(self, query: str, variant: Variant) -> SearchResult:
        if not query.strip():
            raise ValueError("the question is empty")
        if variant not in get_args(Variant):
            raise ValueError(f"unknown variant {variant!r}; use one of {get_args(Variant)}")
        if variant in RERANKED and self.reranker is None:
            raise ValueError(f"{variant} needs a reranker")

        timings: dict[str, float] = {}
        with _timed(timings, "total"):
            hits = self._run(query, RERANKED.get(variant, variant), timings, MORE_CANDIDATES.get(variant, CANDIDATES))
            before: list[Hit] = []
            if variant in RERANKED:
                before = hits
                with _timed(timings, "rerank"):
                    hits = self.reranker.rerank(query, before, self.rerank_texts)
        return SearchResult(hits, timings, before)

    def _run(self, query: str, variant: Variant, timings: dict[str, float], limit: int) -> list[Hit]:
        if variant == "bm25":
            return self._keyword(query, timings)
        if variant == "dense":
            return self._dense(query, timings)
        rankings = [self._dense(query, timings), self._keyword(query, timings)]
        with _timed(timings, "fusion"):
            return rrf(rankings, self.rrf_k, limit)

    def _keyword(self, query: str, timings: dict[str, float]) -> list[Hit]:
        with _timed(timings, "bm25"):
            return self.bm25.search(query, CANDIDATES)

    def _dense(self, query: str, timings: dict[str, float]) -> list[Hit]:
        with _timed(timings, "embed"):
            vector = self.embedder.embed_query(query)
        with _timed(timings, "dense"):
            return self.store.search(vector, CANDIDATES)


@contextmanager
def _timed(timings: dict[str, float], stage: str) -> Iterator[None]:
    start = time.perf_counter()
    yield
    timings[stage] = (time.perf_counter() - start) * 1000

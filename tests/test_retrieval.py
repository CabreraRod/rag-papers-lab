import numpy as np
import pytest

from rag.bm25 import BM25
from rag.models import Chunk, Hit
from rag.retrieval import Retriever, rrf

CHUNKS = [Chunk(f"p:{i:04d}", "p", "S", i, f"retrieval topic{i}") for i in range(50)]


class FakeEmbedder:
    calls = 0

    def embed_query(self, text):
        self.calls += 1
        return np.ones(2)


class FakeStore:
    """Ranks chunks from last to first, the opposite of BM25 ties."""

    def search(self, vector, k):
        return [Hit(c.id, 1 - i / 100) for i, c in enumerate(reversed(CHUNKS))][:k]


class ReversingReranker:
    def rerank(self, query, hits, texts):
        assert all(texts[h.chunk_id].startswith("retrieval") for h in hits)
        return [Hit(h.chunk_id, float(i)) for i, h in enumerate(reversed(hits))]


@pytest.fixture
def retriever():
    return Retriever(FakeEmbedder(), FakeStore(), BM25(CHUNKS), CHUNKS, reranker=ReversingReranker())


def ids(result):
    return [h.chunk_id for h in result.hits]


def test_rrf_hand_computed():
    out = rrf([[Hit("a", 9), Hit("b", 8)], [Hit("b", 0.9), Hit("c", 0.1)]])
    assert [h.chunk_id for h in out] == ["b", "a", "c"]
    assert out[0].score == pytest.approx(1 / 62 + 1 / 61)


def test_every_variant_returns_20_unique_chunks(retriever):
    for variant in ("bm25", "dense", "hybrid", "dense_rerank", "hybrid_rerank"):
        found = ids(retriever.search("retrieval", variant))
        assert len(found) == len(set(found)) == 20


def test_hybrid_mixes_both_rankings(retriever):
    assert {"p:0000", "p:0049"} <= set(ids(retriever.search("retrieval", "hybrid")))


def test_hybrid_rerank_reorders_the_same_chunks(retriever):
    hybrid = ids(retriever.search("retrieval", "hybrid"))
    assert ids(retriever.search("retrieval", "hybrid_rerank")) == hybrid[::-1]


def test_hybrid_rerank_30_reads_ten_more_candidates(retriever):
    result = retriever.search("retrieval", "hybrid_rerank_30")
    assert len(result.before) == 30
    assert result.before[:20] == retriever.search("retrieval", "hybrid").hits
    assert ids(result) == [hit.chunk_id for hit in result.before][::-1]


def test_dense_rerank_reorders_dense_results_without_keywords(retriever):
    dense = ids(retriever.search("retrieval", "dense"))
    result = retriever.search("retrieval", "dense_rerank")
    assert ids(result) == dense[::-1]
    assert set(result.timings_ms) == {"embed", "dense", "rerank", "total"}


def test_bm25_variant_does_not_call_the_embedder(retriever):
    result = retriever.search("topic7", "bm25")
    assert ids(result) == ["p:0007"]
    assert retriever.embedder.calls == 0


def test_timings_cover_only_the_stages_that_ran(retriever):
    assert set(retriever.search("retrieval", "bm25").timings_ms) == {"bm25", "total"}
    assert set(retriever.search("retrieval", "hybrid_rerank").timings_ms) == {
        "embed", "dense", "bm25", "fusion", "rerank", "total",
    }


@pytest.mark.parametrize("query", ["", "   \n"])
def test_blank_query_is_rejected(retriever, query):
    with pytest.raises(ValueError, match="empty"):
        retriever.search(query, "hybrid")


def test_unknown_variant_is_rejected(retriever):
    with pytest.raises(ValueError, match="magic"):
        retriever.search("retrieval", "magic")


@pytest.mark.parametrize("variant", ["dense_rerank", "hybrid_rerank"])
def test_rerank_without_a_reranker_explains_what_is_missing(variant):
    retriever = Retriever(FakeEmbedder(), FakeStore(), BM25(CHUNKS), CHUNKS)
    with pytest.raises(ValueError, match="reranker"):
        retriever.search("retrieval", variant)


def test_reranked_result_keeps_the_order_it_had_before(retriever):
    result = retriever.search("retrieval", "dense_rerank")
    assert [h.chunk_id for h in result.before] == ids(retriever.search("retrieval", "dense"))
    assert retriever.search("retrieval", "dense").before == []

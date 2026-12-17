import pytest

from rag.bm25 import BM25, tokenize
from rag.models import Chunk, Hit


def chunks(*texts):
    return [Chunk(f"p:{i:04d}", "p", "S", i, text) for i, text in enumerate(texts)]


def test_tokenize_keeps_technical_terms():
    text = "nDCG@10, BM25 y Evaluación re-ranking."
    assert tokenize(text) == ["ndcg@10", "bm25", "y", "evaluación", "re-ranking"]


def test_hand_computed_score():
    # two one-word chunks: N=2, df=1, tf=1, equal lengths, so the score is ln(2)
    assert BM25(chunks("cat", "dog")).search("cat", 5) == [Hit("p:0000", pytest.approx(0.6931, abs=1e-4))]


def test_rare_term_beats_common_term():
    index = BM25(chunks("retrieval alpha", "retrieval beta", "retrieval colbert"))
    assert index.search("retrieval colbert", 3)[0].chunk_id == "p:0002"


def test_shorter_chunk_wins_when_matches_are_equal():
    index = BM25(chunks("colbert and many other unrelated words here", "colbert model"))
    assert [h.chunk_id for h in index.search("colbert", 2)] == ["p:0001", "p:0000"]


def test_ties_are_ordered_by_id_and_k_limits_results():
    index = BM25(chunks("cat", "cat", "cat"))
    assert [h.chunk_id for h in index.search("cat", 2)] == ["p:0000", "p:0001"]


def test_query_without_matches_returns_empty_list():
    assert BM25(chunks("cat", "dog")).search("pájaro", 5) == []


def test_empty_index_returns_empty_list():
    assert BM25([]).search("cat", 5) == []


def test_spanish_function_words_do_not_match_citations():
    index = BM25(chunks("Cai et al., 2021; de Jong et al., 2022", "cross-encoder latency"))
    found = index.search("¿Cuál es el costo de pasar al cross-encoder?", 5)
    assert [h.chunk_id for h in found] == ["p:0001"]


def test_question_made_only_of_function_words_finds_nothing():
    assert BM25(chunks("what is the cat", "dog")).search("what is the", 5) == []

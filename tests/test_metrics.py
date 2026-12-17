import pytest

from rag.metrics import bootstrap_ci, covered, matches, mrr_at, ndcg_at, recall_at

E1 = "dense vectors capture meaning"
E2 = "keyword search finds exact terms"


def test_matches_half_contiguous_but_not_scattered_words():
    quote = "reranking improves the precision of the top results"  # 8 words
    assert matches("We show reranking improves the precision here.", quote)  # 4 in a row
    assert not matches("The cost of reranking and the precision of results", quote)


def test_matches_ignores_case_punctuation_and_line_breaks():
    assert matches("Dense\nvectors, CAPTURE (meaning)!", E1)


def test_matches_words_not_parts_of_words():
    assert not matches("rerankings", "reranking")


def test_empty_quote_never_matches():
    assert not matches("anything", " ... ")


def test_recall_counts_evidence_not_chunks():
    cov = covered([E1, f"again {E1}", "nothing"], [[E1], [E2]])
    assert cov == [{0}, set(), set()]
    assert recall_at(cov, n=2, k=3) == 0.5


def test_recall_only_looks_at_the_first_k():
    assert recall_at(covered(["nothing", E1], [[E1]]), n=1, k=1) == 0.0


def test_mrr_uses_first_correct_rank():
    assert mrr_at(["nothing", E1], [[E1]], k=10) == 0.5
    assert mrr_at(["nothing"], [[E1]], k=10) == 0.0
    assert mrr_at(["nothing", E1], [[E1]], k=1) == 0.0


def test_ndcg_hand_computed():
    assert ndcg_at(covered(["nothing", E1], [[E1]]), n=1, k=10) == pytest.approx(0.6309, abs=1e-4)


def test_ndcg_is_one_for_ideal_order_and_never_more():
    assert ndcg_at(covered([E1, E2], [[E1], [E2]]), n=2, k=10) == pytest.approx(1.0)
    assert ndcg_at(covered([f"{E1} {E2}"], [[E1], [E2]]), n=2, k=10) == 1.0


def test_bootstrap_is_reproducible_and_contains_mean():
    low, high = bootstrap_ci([0, 1, 1, 0, 1])
    assert (low, high) == bootstrap_ci([0, 1, 1, 0, 1])
    assert 0 <= low <= 0.6 <= high <= 1


def test_bootstrap_of_constant_values_has_no_width():
    assert bootstrap_ci([0.5, 0.5, 0.5]) == (0.5, 0.5)


def test_an_alternative_quote_counts_as_the_same_evidence():
    same = "embeddings represent what text means"
    cov = covered([same, E1], [[E1, same]])
    assert cov == [{0}, set()]
    assert recall_at(cov, n=1, k=1) == 1.0
    assert mrr_at([same], [[E1, same]], k=10) == 1.0

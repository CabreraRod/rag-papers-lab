import pytest

from rag.evaluate import (
    extremes,
    Record,
    Run,
    differences,
    evaluate,
    load_run,
    save_run,
    select_questions,
    to_markdown,
)
from rag.models import Evidence, Hit, Question
from rag.retrieval import SearchResult

FACT = "dense vectors capture the meaning of a text"
OTHER = "keyword search finds exact terms in a text"
TEXTS = {"a": "nothing here", "b": FACT, "c": OTHER}
VARIANTS = ["bm25", "dense", "hybrid", "hybrid_rerank"]


def question(id="q1", split="dev", kind="concept", reviewed=True):
    evidence = [] if split == "unanswerable" else [Evidence("p", FACT), Evidence("p", OTHER)]
    return Question(id, kind, split, {"es": "¿qué?", "en": "what?"}, evidence, reviewed)


class FakeRetriever:
    """Spanish finds one of the two facts at rank 2; English finds both."""

    def __init__(self):
        self.queries = []

    def search(self, query, variant):
        self.queries.append(query)
        ids = ["a", "b"] if query == "¿qué?" else ["b", "c"]
        return SearchResult([Hit(i, 1.0) for i in ids], {"total": 10.0})


def run(questions=None):
    return evaluate(questions or [question()], FakeRetriever(), TEXTS, VARIANTS, {"rrf_k": 60})


def test_scores_each_question_in_both_languages_and_all_variants():
    records = run().records
    assert len(records) == 8
    spanish = next(r for r in records if r.language == "es")
    assert (spanish.recall_5, spanish.recall_20, spanish.mrr_10) == (0.5, 0.5, 0.5)
    english = next(r for r in records if r.language == "en")
    assert (english.recall_5, english.mrr_10, english.ndcg_10) == (1.0, 1.0, pytest.approx(1.0))
    assert english.chunk_ids == ["b", "c"]


def test_warms_up_before_measuring_time():
    retriever = FakeRetriever()
    evaluate([question()], retriever, TEXTS, ["dense"], {})
    assert len(retriever.queries) == 3  # one warm-up, then Spanish and English


def test_only_reviewed_questions_of_the_split_are_used():
    questions = [
        question("q1"),
        question("q2", reviewed=False),
        question("q3", split="test"),
        question("u1", split="unanswerable", kind="unanswerable"),
    ]
    assert [q.id for q in select_questions(questions, "dev", final=False)] == ["q1"]


def test_test_split_requires_final_flag():
    questions = [question("q3", split="test")]
    with pytest.raises(ValueError, match="--final"):
        select_questions(questions, "test", final=False)
    with pytest.raises(ValueError, match="reserved"):
        select_questions([question("q4", split="test2")], "test2", final=False)
    assert [q.id for q in select_questions(questions, "test", final=True)] == ["q3"]


def test_no_reviewed_questions_is_an_error():
    with pytest.raises(ValueError, match="reviewed"):
        select_questions([question(reviewed=False)], "dev", final=False)


def test_table_has_four_variants_times_two_languages():
    rows = [line for line in to_markdown(run()).splitlines() if line.startswith("| ")]
    assert len(rows) == 1 + 8
    assert "| bm25 | es | 0.50 [0.50, 0.50] |" in rows[1]
    assert rows[1].endswith("| 10 | 10 |")


def test_saved_run_can_be_read_back_identical(tmp_path):
    original = run()
    assert load_run(save_run(original, tmp_path)) == original


def test_differences_are_paired_by_question_across_languages():
    def record(question_id, language, variant, score):
        return Record(question_id, language, variant, [], 0.0, 0.0, 0.0, score, {"total": 1.0})

    records = [
        record("q1", "es", "dense", 0.2), record("q1", "en", "dense", 0.4),
        record("q1", "es", "hybrid", 0.6), record("q1", "en", "hybrid", 0.6),
        record("q2", "es", "dense", 0.9), record("q2", "en", "dense", 0.9),
        record("q2", "es", "hybrid", 0.8), record("q2", "en", "hybrid", 0.8),
    ]
    # q1 improves 0.3 on average, q2 drops 0.1: mean +0.10, and the interval spans both
    line = differences(Run("now", {}, records), baseline="dense")
    assert line == "nDCG@10 against dense: hybrid +0.10 [-0.10, +0.30]"


def test_differences_need_the_baseline():
    assert differences(Run("now", {}, []), baseline="dense") == ""


def test_p95_is_the_nearest_rank_and_not_the_maximum():
    records = [
        Record(f"q{i}", "es", "dense", [], 0.0, 0.0, 0.0, 0.0, {"total": float(i)})
        for i in range(1, 21)
    ]
    assert to_markdown(Run("now", {}, records)).endswith("| 10 | 19 |")


def test_extremes_finds_where_a_piece_helped_and_hurt_most():
    def row(question, variant, ndcg, language="es"):
        return Record(question, language, variant, [], 0, 0, 0, ndcg, {"total": 1.0})

    rows = [row("q1", "dense", 0.2), row("q1", "dense_rerank", 0.9), row("q2", "dense", 0.8),
            row("q2", "dense_rerank", 0.5), row("q3", "dense", 0.4), row("q3", "dense_rerank", 0.4),
            row("q3", "dense_rerank", 1.0, "en"), row("q3", "dense", 0.0, "en")]
    helped, hurt = extremes(Run("now", {}, rows), "dense", "dense_rerank", "es")
    assert [r.question_id for r in helped] == ["q1", "q1"]
    assert [(r.question_id, r.variant) for r in hurt] == [("q2", "dense"), ("q2", "dense_rerank")]


def test_extremes_is_none_when_a_piece_never_hurt():
    rows = [Record("q1", "es", v, [], 0, 0, 0, n, {"total": 1.0}) for v, n in (("dense", 0.1), ("hybrid", 0.2))]
    helped, hurt = extremes(Run("now", {}, rows), "dense", "hybrid", "es")
    assert helped is not None and hurt is None

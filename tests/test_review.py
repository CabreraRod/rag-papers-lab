from rag.evaluate import Record, Run
from rag.models import Evidence, Question
from rag.review import pool, rescore

FACT = "dense vectors capture the meaning of a text"
TEXTS = {"a": "nothing here", "b": FACT, "c": "a passage nobody labelled", "d": "another one"}


def question(evidence=(FACT,)):
    return Question("q1", "concept", "test", {"es": "¿?", "en": "?"}, [Evidence("p", q) for q in evidence], True)


def record(variant, ids, language="es"):
    return Record("q1", language, variant, ids, 0.0, 0.0, 0.0, 0.0, {"total": 7.0})


RUN = Run("now", {"split": "test"}, [record("dense", ["a", "b", "c"]), record("hybrid", ["d", "a"], "en")])


def test_pool_never_names_the_variant_and_has_no_repeats():
    found = pool(RUN, [question()], TEXTS)
    assert sorted(c.chunk_id for c in found) == ["a", "c", "d"]
    assert all(not hasattr(c, "variant") for c in found)


def test_pool_skips_passages_already_accepted():
    assert "b" not in {c.chunk_id for c in pool(RUN, [question()], TEXTS)}


def test_pool_order_is_shuffled_but_reproducible():
    assert pool(RUN, [question()], TEXTS) == pool(RUN, [question()], TEXTS)


def test_pool_looks_only_at_the_top():
    assert "c" not in {c.chunk_id for c in pool(RUN, [question()], TEXTS, top=2)}


def test_rescore_uses_saved_chunks_and_new_labels():
    relabelled = question(evidence=(FACT, "a passage nobody labelled"))
    new = rescore(RUN, [relabelled], TEXTS)
    dense = next(r for r in new.records if r.variant == "dense")
    assert dense.chunk_ids == ["a", "b", "c"]
    assert dense.recall_5 == 1.0 and dense.mrr_10 == 0.5


def test_rescore_keeps_timings_and_marks_the_run():
    new = rescore(RUN, [question()], TEXTS)
    assert [r.timings_ms for r in new.records] == [{"total": 7.0}] * 2
    assert new.config["rescored_from"] == "now" and new.config["split"] == "test"

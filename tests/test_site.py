import json

import numpy as np
import pytest

from rag.evaluate import Record, Run
from rag.models import Chunk, Evidence, Hit, Paper, Question
from rag.site import best_rank, build_evaluation, write_site

PAPER = Paper("2401.00001", 2, "A title", ["Ana", "Bo"], "http://creativecommons.org/licenses/by/4.0/")
QUOTE = "one two three four five six seven eight"
CHUNKS = [
    Chunk("2401.00001:0000", "2401.00001", "Intro", 0, "nothing to see"),
    Chunk("2401.00001:0001", "2401.00001", "Method", 1, f"so {QUOTE} indeed"),
    Chunk("2401.00001:0002", "2401.00001", "End", 2, "goodbye"),
]
IDS = [chunk.id for chunk in CHUNKS]
QUESTION = Question("q1", "exact", "test", {"es": "¿qué?", "en": "what?"}, [Evidence("2401.00001", QUOTE)], True)


def record(variant, language, ids, ndcg=0.5):
    return Record("q1", language, variant, ids, 1.0, 1.0, 0.5, ndcg, {"total": 7.0})


def run(ids_of):
    records = [record(v, lang, ids_of[v]) for v in ids_of for lang in ("es", "en")]
    return Run("2026-01-01", {"split": "test"}, records)


PUBLISHED = {
    "bm25": [IDS[0]],
    "dense": [IDS[2], IDS[0]],
    "hybrid": [IDS[0], IDS[2]],
    "dense_rerank": [IDS[0], IDS[2]],
    "hybrid_rerank": [IDS[2], IDS[0]],
}


@pytest.fixture(autouse=True)
def short_cut(monkeypatch):
    monkeypatch.setattr("rag.site.CANDIDATES", 2)


def rank_all(text, language):
    return {"bm25": [IDS[0]], "dense": [IDS[2], IDS[0], IDS[1]]}


def test_best_rank_is_the_first_right_passage_or_none():
    assert best_rank([5, 3, 9], {9, 3}) == 2
    assert best_rank([5], {9}) is None


def test_each_question_says_where_the_right_passage_was_even_below_the_cut():
    question = build_evaluation(run(PUBLISHED), [QUESTION], CHUNKS, rank_all)["questions"][0]

    assert question["right"] == [1]
    assert question["source"] == {"paper": "2401.00001", "quote": QUOTE}
    spanish = question["languages"]["es"]
    assert spanish["ranks"] == {
        "bm25": None, "dense": 3, "hybrid": None, "dense_rerank": None, "hybrid_rerank": None
    }
    assert spanish["lists"]["hybrid_rerank"] == [2, 0]


def test_refuses_an_index_that_no_longer_reproduces_the_published_run():
    def changed(text, language):
        return {"bm25": [IDS[0]], "dense": [IDS[1], IDS[2], IDS[0]]}

    with pytest.raises(ValueError, match="q1 .*dense"):
        build_evaluation(run(PUBLISHED), [QUESTION], CHUNKS, changed)


def test_scores_keep_their_intervals_and_latency():
    scores = build_evaluation(run(PUBLISHED), [QUESTION], CHUNKS, rank_all)["scores"]
    assert scores["dense"]["es"]["ndcg_10"] == [0.5, 0.5, 0.5]
    assert scores["dense"]["es"]["median_ms"] == 7.0


def test_changes_are_paired_against_dense():
    changes = build_evaluation(run(PUBLISHED), [QUESTION], CHUNKS, rank_all)["against_dense"]
    assert changes["bm25"] == [0.0, 0.0, 0.0] and "dense" not in changes


def test_writes_passages_and_one_signed_byte_per_dimension(tmp_path):
    vectors = np.array([[0.5, -0.25], [0.0, 0.1], [-0.5, 0.5]], dtype=np.float32)
    write_site(tmp_path, [PAPER], CHUNKS, vectors, {"questions": []})

    corpus = json.loads((tmp_path / "corpus.json").read_text(encoding="utf-8"))
    assert corpus["papers"][0]["title"] == "A title"
    assert corpus["passages"][1] == [0, "Method", f"so {QUOTE} indeed"]
    stored = np.frombuffer((tmp_path / "vectors.bin").read_bytes(), dtype=np.int8).reshape(3, 2)
    assert stored.tolist() == [[127, -64], [0, 25], [-127, 127]]

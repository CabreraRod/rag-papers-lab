import pytest

from rag import engine
from rag.bm25 import BM25
from rag.engine import Engine, Passage, open_engine
from rag.models import Chunk, Hit, Paper
from rag.retrieval import Retriever

PAPER = Paper("2401.00001", 2, "A title", ["Ana"], "http://creativecommons.org/licenses/by/4.0/")
CHUNKS = [Chunk(f"2401.00001:{i:04d}", "2401.00001", "1 Intro", i, f"text {i}") for i in range(3)]


def test_passage_links_to_the_quoted_words():
    url = Passage(CHUNKS[0], PAPER).url("dense vectors, 95%")
    assert url == "https://arxiv.org/html/2401.00001v2#:~:text=dense%20vectors%2C%2095%25"


def test_passage_link_escapes_hyphens_that_have_a_meaning_in_text_fragments():
    assert Passage(CHUNKS[0], PAPER).url("cross-encoder").endswith("text=cross%2Dencoder")


def test_passage_without_quote_links_to_the_paper():
    assert Passage(CHUNKS[0], PAPER).url() == "https://arxiv.org/html/2401.00001v2"


def test_passages_keep_the_order_of_the_hits():
    search = Engine([PAPER], Retriever(None, None, BM25(CHUNKS), CHUNKS), CHUNKS)
    passages = search.passages([Hit(CHUNKS[2].id, 0.9), Hit(CHUNKS[0].id, 0.1)])
    assert [p.chunk.position for p in passages] == [2, 0]
    assert passages[0].paper == PAPER


def test_index_with_a_paper_missing_from_the_list_says_what_to_run(tmp_path, monkeypatch):
    class OldStore:
        def __enter__(self):
            return self

        def __exit__(self, *exception):
            pass

        def has_context(self):
            return False

        def all_chunks(self):
            return CHUNKS

    (tmp_path / "papers.yaml").write_text("[]")
    monkeypatch.setattr(engine, "Store", OldStore)
    monkeypatch.setattr(engine, "Embedder", lambda: None)
    with pytest.raises(RuntimeError, match="rag index"):
        with open_engine(tmp_path / "papers.yaml", rerank=False):
            pass

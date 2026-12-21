from rag.bm25 import BM25
from rag.engine import with_context
from rag.models import Chunk, Hit
from rag.retrieval import Retriever

CHUNK = Chunk("p:0000", "p", "4.2 Results", 0, "LTC is faster.")


def test_context_adds_title_and_section_before_the_text():
    assert with_context(CHUNK, "Token Compression") == "Token Compression\n4.2 Results\nLTC is faster."


def test_long_titles_and_sections_are_shortened_but_never_the_chunk():
    chunk = Chunk("p:0000", "p", "section " * 80, 0, "word " * 300)
    title, section, text = with_context(chunk, "title " * 80).split("\n")
    assert len(title.split()) == len(section.split()) == 25
    assert text == chunk.text


def test_reranker_reads_the_context_and_the_result_keeps_the_stored_text():
    seen = {}

    class Reranker:
        def rerank(self, query, hits, texts):
            seen.update(texts)
            return hits

    class Store:
        def search(self, vector, k):
            return [Hit("p:0000", 1.0)]

    class Embedder:
        def embed_query(self, text):
            return [1.0]

    context = {"p:0000": with_context(CHUNK, "Token Compression")}
    retriever = Retriever(Embedder(), Store(), BM25([CHUNK]), [CHUNK], Reranker(), rerank_texts=context)
    retriever.search("why?", "dense_rerank")
    assert seen == context
    assert retriever.texts == {"p:0000": "LTC is faster."}

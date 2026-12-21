"""One place that opens the index and the models, shared by the commands and the demo."""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote as percent_encode

from rag.bm25 import BM25
from rag.corpus import load_papers
from rag.embeddings import Embedder
from rag.models import Chunk, Hit, Paper
from rag.rerank import Reranker
from rag.retrieval import Retriever, SearchResult, Variant
from rag.store import Store

INDEX_HINT = "Run: rag index"
MAX_CONTEXT_WORDS = 25  # leaves room for a full chunk within the 512 tokens of the models


@dataclass(frozen=True)
class Passage:
    chunk: Chunk
    paper: Paper

    def url(self, quote: str = "") -> str:
        """Link to the paper; with a quote, browsers scroll to it and highlight it."""
        page = f"https://arxiv.org/html/{self.paper.arxiv_id}v{self.paper.version}"
        if not quote:
            return page
        return f"{page}#:~:text={percent_encode(quote, safe='').replace('-', '%2D')}"


def with_context(chunk: Chunk, title: str) -> str:
    """The text the models read: an excerpt says little without its paper and section."""
    short = (" ".join(text.split()[:MAX_CONTEXT_WORDS]) for text in (title, chunk.section))
    return "\n".join([*short, chunk.text])


class Engine:
    def __init__(
        self,
        papers: list[Paper],
        retriever: Retriever,
        chunks: list[Chunk],
        has_context: bool = False,
    ):
        self.has_context = has_context
        self.papers = {paper.arxiv_id: paper for paper in papers}
        self.chunks = {chunk.id: chunk for chunk in chunks}
        self.retriever = retriever

    def search(self, question: str, variant: Variant) -> SearchResult:
        return self.retriever.search(question, variant)

    def passages(self, hits: list[Hit]) -> list[Passage]:
        chunks = [self.chunks[hit.chunk_id] for hit in hits]
        return [Passage(chunk, self.papers[chunk.paper_id]) for chunk in chunks]


@contextmanager
def open_engine(
    papers_path: Path,
    rerank: bool,
    k1: float = 1.2,
    b: float = 0.75,
    rrf_k: int = 60,
) -> Iterator[Engine]:
    papers = load_papers(papers_path)
    with Store() as store:
        chunks = store.all_chunks()
        if not chunks:
            raise RuntimeError(f"the index is empty. {INDEX_HINT}")
        if {chunk.paper_id for chunk in chunks} != {paper.arxiv_id for paper in papers}:
            raise RuntimeError(f"the index does not match the list of papers. {INDEX_HINT}")
        reranker = Reranker() if rerank else None
        has_context = store.has_context()
        titles = {paper.arxiv_id: paper.title for paper in papers}
        texts = {c.id: with_context(c, titles[c.paper_id]) for c in chunks} if has_context else None
        bm25 = BM25(chunks, k1, b)
        retriever = Retriever(Embedder(), store, bm25, chunks, reranker, rrf_k, texts)
        yield Engine(papers, retriever, chunks, has_context)

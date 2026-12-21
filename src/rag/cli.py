"""Command line entry point: `rag <command>`."""

import argparse
import os
import hashlib
import json
import sys
import time
from collections import Counter
from dataclasses import astuple
from http.client import HTTPException
from pathlib import Path
from typing import get_args

import yaml
from dotenv import load_dotenv

from rag import corpus, ingest
from rag.answer import DEFAULT_MODEL, Answer, Answerer, AnswerUnavailable, estimate_cost
from rag.chunking import chunk_sections
from rag.embeddings import Embedder
from rag.engine import INDEX_HINT, Passage, open_engine, with_context
from rag.evaluate import differences, evaluate, load_run, save_run, select_questions, to_markdown
from rag.review import pool, rescore
from rag.models import Chunk, Paper, Question
from rag.questions import load_questions
from rag.retrieval import RERANKED, Variant
from rag.store import Store

PAPERS = Path("corpus/papers.yaml")
HTML_CACHE = Path("data/html")
QUESTIONS = Path("eval/questions.yaml")
RUNS = Path("eval/runs")
FROZEN = Path("eval/frozen.yaml")


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")  # papers contain symbols Windows consoles reject

    load_dotenv()  # ANTHROPIC_API_KEY and RAG_ANSWER_MODEL may live in .env
    parser = argparse.ArgumentParser(prog="rag")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add-paper", help="add an open-license arXiv paper to the corpus")
    add.add_argument("arxiv_id")
    add.add_argument("--papers", type=Path, default=PAPERS)
    add.set_defaults(run=_add_paper)

    download = commands.add_parser("download", help="download and check every paper")
    download.add_argument("--papers", type=Path, default=PAPERS)
    download.add_argument("--cache", type=Path, default=HTML_CACHE)
    download.set_defaults(run=_download)

    check = commands.add_parser("check-questions", help="validate the evaluation questions")
    check.add_argument("--papers", type=Path, default=PAPERS)
    check.add_argument("--cache", type=Path, default=HTML_CACHE)
    check.add_argument("--questions", type=Path, default=QUESTIONS)
    check.set_defaults(run=_check_questions)

    index = commands.add_parser("index", help="chunk, embed and store the corpus")
    index.add_argument("--papers", type=Path, default=PAPERS)
    index.add_argument("--cache", type=Path, default=HTML_CACHE)
    index.add_argument(
        "--context", action="store_true", help="embed the paper title and section with each chunk"
    )
    index.set_defaults(run=_index)

    search = commands.add_parser("search", help="show the chunks found for a question")
    search.add_argument("question")
    search.add_argument("--papers", type=Path, default=PAPERS)
    search.add_argument("--variant", choices=get_args(Variant), default="hybrid")
    search.add_argument("--top", type=int, default=5)
    search.set_defaults(run=_search)

    ask = commands.add_parser("ask", help="answer a question with citations (calls the Claude API)")
    ask.add_argument("question")
    ask.add_argument("--papers", type=Path, default=PAPERS)
    ask.add_argument("--frozen", type=Path, default=FROZEN)
    ask.set_defaults(run=_ask)

    gaps = commands.add_parser("pool", help="list top passages no label covers, for a blind review")
    gaps.add_argument("run_file", metavar="RUN", type=Path)
    gaps.add_argument("--papers", type=Path, default=PAPERS)
    gaps.add_argument("--cache", type=Path, default=HTML_CACHE)
    gaps.add_argument("--questions", type=Path, default=QUESTIONS)
    gaps.add_argument("--sheet", type=Path, required=True)
    gaps.set_defaults(run=_pool)

    again = commands.add_parser("rescore", help="score a saved run again with the current labels")
    again.add_argument("run_file", metavar="RUN", type=Path)
    again.add_argument("--papers", type=Path, default=PAPERS)
    again.add_argument("--cache", type=Path, default=HTML_CACHE)
    again.add_argument("--questions", type=Path, default=QUESTIONS)
    again.add_argument("--out", type=Path, default=RUNS)
    again.set_defaults(run=_rescore)

    measure = commands.add_parser("evaluate", help="measure every variant on the questions")
    measure.add_argument("--papers", type=Path, default=PAPERS)
    measure.add_argument("--cache", type=Path, default=HTML_CACHE)
    measure.add_argument("--questions", type=Path, default=QUESTIONS)
    measure.add_argument("--out", type=Path, default=RUNS)
    measure.add_argument("--split", choices=("dev", "test"), default="dev")
    measure.add_argument("--final", action="store_true", help="allow the reserved test questions")
    measure.add_argument("--variants", nargs="+", choices=get_args(Variant), default=get_args(Variant))
    measure.add_argument("--frozen", type=Path, default=FROZEN, help="settings the final run must use")
    measure.add_argument("--k1", type=float, default=1.2)
    measure.add_argument("--b", type=float, default=0.75)
    measure.add_argument("--rrf-k", type=int, default=60)
    measure.set_defaults(run=_evaluate)

    args = parser.parse_args(argv)
    try:
        args.run(args)
    except (ValueError, RuntimeError, OSError, AnswerUnavailable) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


def _add_paper(args: argparse.Namespace) -> None:
    paper = corpus.add_paper(args.arxiv_id, args.papers)
    print(f"added {paper.arxiv_id}v{paper.version}: {paper.title}")


def _download(args: argparse.Namespace) -> None:
    failed = []
    for paper in corpus.load_papers(args.papers):
        try:
            sections = ingest.load_sections(paper, args.cache)
        except (ValueError, OSError, HTTPException) as error:
            failed.append(paper.arxiv_id)
            print(f"{paper.arxiv_id}  failed: {error}", file=sys.stderr)
            continue
        words = sum(len(text.split()) for section in sections for text in section.paragraphs)
        print(f"{paper.arxiv_id}  {len(sections)} sections  {words} words  {paper.title}")
    if failed:
        raise RuntimeError(f"{len(failed)} papers could not be read: {', '.join(failed)}")


def _check_questions(args: argparse.Namespace) -> None:
    questions = _questions(args)
    splits = Counter(question.split for question in questions)
    pending = sum(not question.reviewed for question in questions)
    counts = ", ".join(f"{split} {splits[split]}" for split in ("dev", "test", "unanswerable"))
    print(f"{counts}, pending review {pending}")


def _questions(args: argparse.Namespace) -> list[Question]:
    paper_text = {
        paper.arxiv_id: "\n".join(
            text
            for section in ingest.load_sections(paper, args.cache)
            for text in section.paragraphs
        )
        for paper in corpus.load_papers(args.papers)
    }
    return load_questions(args.questions, paper_text)


def _index(args: argparse.Namespace) -> None:
    start = time.perf_counter()
    embedder = Embedder()
    papers = corpus.load_papers(args.papers)
    chunks = _chunk_corpus(papers, args.cache, embedder)
    with Store() as store:  # fail early if the database is off, before the slow step
        titles = {paper.arxiv_id: paper.title for paper in papers}
        texts = [with_context(c, titles[c.paper_id]) if args.context else c.text for c in chunks]
        store.replace_all(chunks, embedder.embed_passages(texts), args.context)
    seconds = time.perf_counter() - start
    print(f"indexed {len(chunks)} chunks from {len(papers)} papers in {seconds:.0f} s")


def _chunk_corpus(papers: list[Paper], cache: Path, embedder: Embedder) -> list[Chunk]:
    return [
        chunk
        for paper in papers
        for chunk in chunk_sections(
            paper.arxiv_id, ingest.load_sections(paper, cache), embedder.count_tokens
        )
    ]


def _search(args: argparse.Namespace) -> None:
    with open_engine(args.papers, rerank=args.variant in RERANKED) as engine:
        result = engine.search(args.question, args.variant)
        passages = engine.passages(result.hits[: args.top])
    for rank, passage in enumerate(passages, start=1):
        chunk = passage.chunk
        print(f"{rank}. {chunk.id}  {chunk.section}\n   {' '.join(chunk.text.split())[:220]}\n")
    print("  ".join(f"{stage} {ms:.0f} ms" for stage, ms in result.timings_ms.items()))


def _ask(args: argparse.Namespace) -> None:
    variant = yaml.safe_load(args.frozen.read_text(encoding="utf-8"))["answer_variant"]
    with open_engine(args.papers, rerank=variant in RERANKED) as engine:
        passages = engine.passages(engine.search(args.question, variant).hits[:5])
    model = os.environ.get("RAG_ANSWER_MODEL", DEFAULT_MODEL)
    try:
        answer = Answerer(model=model).answer(args.question, passages)
    except AnswerUnavailable:
        _print_passages(passages)
        raise
    _print_answer(answer, passages)


def _print_answer(answer: Answer, passages: list[Passage]) -> None:
    if not answer.found:
        print(f"{answer.text.strip()}\n\n(not found in the papers)")
        return
    numbers: dict[int, int] = {}  # passage position -> citation number, in order of first use
    sources: list[tuple[int, str]] = []
    text = ""
    for part in answer.parts:
        marks = []
        for citation in part.citations:
            if citation.passage not in numbers:
                numbers[citation.passage] = len(numbers) + 1
                sources.append((citation.passage, citation.quote))
            marks.append(f"[{numbers[citation.passage]}]")
        text += part.text + (" " + "".join(dict.fromkeys(marks)) if marks else "")
    print(text.strip() + "\n")
    for position, quote in sources:
        passage = passages[position]
        print(f"[{numbers[position]}] {passage.paper.title}, {passage.chunk.section}")
        print(f"    {passage.url(quote)}")
    cost = estimate_cost(answer.input_tokens, answer.output_tokens, answer.model)
    price = f", about ${cost:.3f}" if cost is not None else ""
    print(f"\n{answer.model}: {answer.input_tokens} input and {answer.output_tokens} output tokens{price}")


def _print_passages(passages: list[Passage]) -> None:
    print("The answer could not be written. These are the passages found:\n")
    for rank, passage in enumerate(passages, start=1):
        text = " ".join(passage.chunk.text.split())[:220]
        print(f"{rank}. {passage.chunk.id}  {passage.paper.title}, {passage.chunk.section}\n   {text}\n")


def _pool(args: argparse.Namespace) -> None:
    run = load_run(args.run_file)
    texts, papers = _texts_and_papers(args)
    questions = {q.id: q for q in _questions(args)}
    lines = [
        "# Passages that may answer but carry no label",
        "",
        "For each row: could someone answer the question from this passage alone? Mark yes or no.",
        "The list does not say which variant found each passage.",
        "",
        "| # | Question | Passage | Paper |",
        "|---|---|---|---|",
    ]
    candidates = pool(run, list(questions.values()), texts)
    for n, c in enumerate(candidates, start=1):
        paper = papers[c.chunk_id.split(":")[0]]
        text = " ".join(texts[c.chunk_id].split()).replace("|", "/")
        lines.append(f"| {n} | {c.question_id}: {questions[c.question_id].text['es']} | {text} | {paper.title} (`{c.chunk_id}`) |")
    args.sheet.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(candidates)} passages to review, written to {args.sheet}")


def _rescore(args: argparse.Namespace) -> None:
    texts, _ = _texts_and_papers(args)
    run = rescore(load_run(args.run_file), _questions(args), texts)
    print(to_markdown(run))
    print(f"\n{differences(run)}")
    print(f"\nrescored {args.run_file.name}, saved to {save_run(run, args.out)}")


def _texts_and_papers(args: argparse.Namespace) -> tuple[dict[str, str], dict[str, Paper]]:
    with Store() as store:
        texts = {chunk.id: chunk.text for chunk in store.all_chunks()}
    return texts, {paper.arxiv_id: paper for paper in corpus.load_papers(args.papers)}


def _evaluate(args: argparse.Namespace) -> None:
    questions = select_questions(_questions(args), args.split, args.final)
    rerank = bool(RERANKED.keys() & set(args.variants))
    with open_engine(args.papers, rerank, args.k1, args.b, args.rrf_k) as engine:
        retriever = engine.retriever
        embedder, reranker = retriever.embedder, retriever.reranker
        chunks = list(engine.chunks.values())
        current = _chunk_corpus(corpus.load_papers(args.papers), args.cache, embedder)
        if _sha256(current) != _sha256(chunks):
            raise RuntimeError(f"the index does not match the papers or the chunking. {INDEX_HINT}")
        config = {
            "split": args.split,
            "questions": len(questions),
            "chunks": len(chunks),
            "chunks_sha256": _sha256(chunks),
            "context": engine.has_context,
            "embedding_model": embedder.model_name,
            "embedding_revision": embedder.revision,
            "reranking_model": reranker.model_name if reranker else None,
            "reranking_revision": reranker.revision if reranker else None,
            "k1": args.k1,
            "b": args.b,
            "rrf_k": args.rrf_k,
        }
        if args.final:
            _require_frozen(config, args.frozen)
        run = evaluate(questions, retriever, retriever.texts, list(args.variants), config)
    print(to_markdown(run))
    print(f"\n{differences(run)}")
    print(f"\n{len(questions)} {args.split} questions, saved to {save_run(run, args.out)}")


def _require_frozen(config: dict[str, object], path: Path) -> None:
    """The final result only counts if it uses the settings chosen before seeing it."""
    frozen = yaml.safe_load(path.read_text(encoding="utf-8"))["retrieval"]
    changed = [key for key, value in frozen.items() if config.get(key) != value]
    if changed:
        raise RuntimeError(f"these settings differ from {path}: {', '.join(changed)}")


def _sha256(chunks: list[Chunk]) -> str:
    """Fingerprint of the indexed text, the same whatever order the chunks come in."""
    rows = sorted(astuple(chunk) for chunk in chunks)
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()


if __name__ == "__main__":
    sys.exit(main())

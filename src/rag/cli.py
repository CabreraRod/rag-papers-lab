"""Command line entry point: `rag <command>`."""

import argparse
import os
import hashlib
import json
import sys
import time
from collections import Counter
from dataclasses import asdict, astuple
from http.client import HTTPException
from pathlib import Path
from typing import get_args

import yaml
from dotenv import load_dotenv

from rag import corpus, ingest
from rag.answer import (
    DEFAULT_MODEL,
    EXPECTED_TOKENS,
    Answer,
    Answerer,
    AnswerUnavailable,
    Citation,
    Part,
    StoppedEarly,
    estimate_cost,
    numbered,
)
from rag.chunking import chunk_sections
from rag.embeddings import Embedder
from rag.engine import INDEX_HINT, Passage, open_engine, with_context
from rag.evaluate import differences, evaluate, load_run, save_run, select_questions, to_markdown
from rag.review import Verdict, pool, rescore, summary
from rag.models import Chunk, Hit, Paper, Question, Split
from rag.questions import load_questions
from rag.retrieval import RERANKED, Variant
from rag.site import build_evaluation, write_site
from rag.store import Store

PAPERS = Path("corpus/papers.yaml")
HTML_CACHE = Path("data/html")
QUESTIONS = Path("eval/questions.yaml")
RUNS = Path("eval/runs")
FROZEN = Path("eval/frozen.yaml")
ANSWERS = Path("eval/answers")
PUBLISHED_RUN = RUNS / "2026-12-22T051714.886Z.json"
SITE_DATA = Path("site/data")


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

    ask = commands.add_parser("ask", help="answer a question with citations (with --yes, calls the Claude API)")
    ask.add_argument("question")
    ask.add_argument("--papers", type=Path, default=PAPERS)
    ask.add_argument("--frozen", type=Path, default=FROZEN)
    ask.add_argument("--yes", action="store_true", help="confirm the spending shown without it")
    ask.set_defaults(run=_ask)

    batch = commands.add_parser(
        "answer-all", help="answer the test and unanswerable questions in Spanish (calls the Claude API)"
    )
    batch.add_argument("--papers", type=Path, default=PAPERS)
    batch.add_argument("--questions", type=Path, default=QUESTIONS)
    batch.add_argument("--cache", type=Path, default=HTML_CACHE)
    batch.add_argument("--frozen", type=Path, default=FROZEN)
    batch.add_argument("--out", type=Path, default=ANSWERS)
    batch.add_argument("--yes", action="store_true", help="confirm the spending shown without it")
    batch.set_defaults(run=_answer_all)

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
    again.add_argument("--baseline", choices=get_args(Variant), default="dense")
    again.add_argument("--out", type=Path, default=RUNS)
    again.set_defaults(run=_rescore)

    measure = commands.add_parser("evaluate", help="measure every variant on the questions")
    measure.add_argument("--papers", type=Path, default=PAPERS)
    measure.add_argument("--cache", type=Path, default=HTML_CACHE)
    measure.add_argument("--questions", type=Path, default=QUESTIONS)
    measure.add_argument("--out", type=Path, default=RUNS)
    measure.add_argument("--split", choices=("dev", "test", "dev2", "test2"), default="dev")
    measure.add_argument("--final", action="store_true", help="allow the reserved test questions")
    measure.add_argument("--variants", nargs="+", choices=get_args(Variant), default=get_args(Variant))
    measure.add_argument("--frozen", type=Path, default=FROZEN, help="settings the final run must use")
    measure.add_argument("--baseline", choices=get_args(Variant), default="dense")
    measure.add_argument("--k1", type=float, default=1.2)
    measure.add_argument("--b", type=float, default=0.75)
    measure.add_argument("--rrf-k", type=int, default=60)
    measure.set_defaults(run=_evaluate)

    site = commands.add_parser("export-site", help="write the files the static site reads")
    site.add_argument("--papers", type=Path, default=PAPERS)
    site.add_argument("--cache", type=Path, default=HTML_CACHE)
    site.add_argument("--questions", type=Path, default=QUESTIONS)
    site.add_argument("--run", dest="run_file", type=Path, default=PUBLISHED_RUN)
    site.add_argument("--out", type=Path, default=SITE_DATA)
    site.set_defaults(run=_export_site)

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
    counts = ", ".join(f"{split} {splits[split]}" for split in get_args(Split))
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
    if not args.yes:
        print("These are the passages found:\n")
        _print_passages(passages)
        print(f"{_estimate(1, model)}. Nothing was sent: add --yes to get a written answer.")
        return
    try:
        answer = Answerer(model=model).answer(args.question, passages)
    except AnswerUnavailable:
        print("The answer could not be written. These are the passages found:\n")
        _print_passages(passages)
        raise
    _print_answer(answer, passages)


def _print_answer(answer: Answer, passages: list[Passage]) -> None:
    print(_render(answer, passages))
    cost = estimate_cost(answer.input_tokens, answer.output_tokens, answer.model)
    price = f", about ${cost:.3f}" if cost is not None else ""
    print(f"\n{answer.model}: {answer.input_tokens} input and {answer.output_tokens} output tokens{price}")


def _estimate(calls: int, model: str) -> str:
    cost = estimate_cost(*EXPECTED_TOKENS, model)
    total = f"about ${cost * calls:.2f}" if cost is not None else "cost unknown for this model"
    return f"{calls} call{'' if calls == 1 else 's'} to {model}, {total} (estimated)"


def _render(answer: Answer, passages: list[Passage]) -> str:
    """The answer with numbered citations, then each citation with its link."""
    if not answer.found:
        return f"{answer.text.strip()}\n\n(not found in the papers)"
    text, citations = numbered(answer)
    lines = [text, ""]
    for number, citation in citations.items():
        passage = passages[citation.passage]
        lines.append(f"[{number}] {passage.paper.title}, {passage.chunk.section}")
        lines.append(f"    {passage.url(citation.quote)}")
    return "\n".join(lines)


def _print_passages(passages: list[Passage]) -> None:
    for rank, passage in enumerate(passages, start=1):
        text = " ".join(passage.chunk.text.split())[:220]
        print(f"{rank}. {passage.chunk.id}  {passage.paper.title}, {passage.chunk.section}\n   {text}\n")


def _answer_all(args: argparse.Namespace) -> None:
    """Answer every held-out question once. Answers are saved as they arrive, so a rerun pays only for the rest."""
    frozen = yaml.safe_load(args.frozen.read_text(encoding="utf-8"))
    variant = frozen["answer_variant"]
    model = os.environ.get("RAG_ANSWER_MODEL", DEFAULT_MODEL)
    questions = [q for q in _questions(args) if q.split in ("test", "unanswerable")]
    store = args.out / "answers.json"
    saved: dict[str, dict] = json.loads(store.read_text(encoding="utf-8")) if store.exists() else {}
    pending = [q for q in questions if q.id not in saved]

    print(_estimate(len(pending), model))
    if pending and not args.yes:
        raise RuntimeError("nothing was sent. Run again with --yes to confirm the spending")
    args.out.mkdir(parents=True, exist_ok=True)

    failed = 0
    with open_engine(args.papers, rerank=bool(pending) and variant in RERANKED) as engine:
        _require_frozen_index(engine, frozen["retrieval"])
        answerer = Answerer(model=model)
        for question in pending:
            text = question.text["es"]
            passages = engine.passages(engine.search(text, variant).hits[:5])
            entry = {"question": text, "passages": [p.chunk.id for p in passages]}
            try:
                answer = answerer.answer(text, passages)
            except StoppedEarly as error:  # already billed: keep it, so a rerun does not pay again
                saved[question.id] = {**entry, "stopped": str(error)}
                _write_atomically(store, json.dumps(saved, ensure_ascii=False, indent=1))
                print(f"{question.id}: {error}", file=sys.stderr)
                continue
            except AnswerUnavailable as error:
                print(f"{question.id}: {error}", file=sys.stderr)
                failed += 1
                continue
            saved[question.id] = {**entry, **asdict(answer)}
            _write_atomically(store, json.dumps(saved, ensure_ascii=False, indent=1))
            print(f"{question.id}: {'answered' if answer.found else 'not found'}")
        _write_atomically(store, json.dumps(saved, ensure_ascii=False, indent=1))
        _write_answer_sheet(args.out / "review.md", questions, saved, engine)

    complete = {question_id: item for question_id, item in saved.items() if "stopped" not in item}
    verdicts = _verdicts(args.out / "verdicts.yaml", questions, complete)
    print("\n" + summary(verdicts, questions))
    if stopped := len(saved) - len(complete):
        print(f"{stopped} stopped early. They were billed; to pay for another try, delete them from {store}")
    if failed:
        raise RuntimeError(f"{failed} answers failed and were not saved; run the command again to retry them")


def _require_frozen_index(engine, frozen: dict[str, object]) -> None:
    current = {"chunks_sha256": _sha256(list(engine.chunks.values())), "context": engine.has_context}
    changed = [key for key in current if key in frozen and frozen[key] != current[key]]
    if changed:
        raise RuntimeError(f"the index differs from the frozen settings: {', '.join(changed)}. {INDEX_HINT}")


def _stored_answer(saved: dict) -> Answer:
    parts = [Part(p["text"], [Citation(**c) for c in p["citations"]]) for p in saved["parts"]]
    return Answer(parts, saved["found"], saved["model"], saved["input_tokens"], saved["output_tokens"])


def _write_answer_sheet(path: Path, questions: list[Question], saved: dict[str, dict], engine) -> None:
    lines = [
        "# Answers to review",
        "",
        "For each answer, fill in `verdicts.yaml`: does it say only what the passages say (`faithful`),",
        "and does every citation back the sentence it is attached to (`citations_support`)?",
        "For unanswerable questions, the right answer is to say the papers do not contain it.",
    ]
    for question in questions:
        if question.id not in saved:
            continue
        item = saved[question.id]
        passages = engine.passages([Hit(chunk_id, 0.0) for chunk_id in item["passages"]])
        lines += ["", f"## {question.id} ({question.split}): {item['question']}", ""]
        lines.append(item["stopped"] if "stopped" in item else _render(_stored_answer(item), passages))
        lines += ["", "<details><summary>Passages given to Claude</summary>", ""]
        for n, passage in enumerate(passages, start=1):
            lines.append(f"{n}. **{passage.paper.title}, {passage.chunk.section}**: {' '.join(passage.chunk.text.split())}")
        lines += ["", "</details>"]
    _write_atomically(path, "\n".join(lines) + "\n")


def _verdicts(path: Path, questions: list[Question], saved: dict[str, dict]) -> list[Verdict]:
    """Read the author's verdicts, adding an empty entry for every new answer. Existing ones are kept."""
    filled = yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else None
    entries = {entry["question"]: entry for entry in filled or []}
    for question in questions:
        if question.id in saved and question.id not in entries:
            entries[question.id] = {"question": question.id, "faithful": None, "citations_support": None}
    ordered = [entries[q.id] for q in questions if q.id in entries]
    header = "# Verdicts are the author's. true, false, or null while not judged yet.\n"
    _write_atomically(path, header + yaml.safe_dump(ordered, sort_keys=False, allow_unicode=True))
    return [
        Verdict(e["question"], e["faithful"], e["citations_support"], abstained=not saved[e["question"]]["found"])
        for e in ordered
        if e["question"] in saved
    ]


def _write_atomically(path: Path, text: str) -> None:
    part = path.with_name(path.name + ".part")
    part.write_text(text, encoding="utf-8", newline="\n")
    part.replace(path)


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
    print(f"\n{differences(run, args.baseline)}")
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
    print(f"\n{differences(run, args.baseline)}")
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



def _export_site(args: argparse.Namespace) -> None:
    run = load_run(args.run_file)
    asked = {record.question_id for record in run.records}
    questions = [q for q in _questions(args) if q.id in asked]
    with open_engine(args.papers, rerank=False) as engine, Store() as store:
        chunks = store.all_chunks()
        retriever = engine.retriever

        def rank_all(text: str, language: str) -> dict[str, list[str]]:
            dense = retriever.store.search(retriever.embedder.embed_query(text), len(chunks))
            ranked = {"bm25": retriever.bm25.search(text, len(chunks)), "dense": dense}
            return {variant: [hit.chunk_id for hit in hits] for variant, hits in ranked.items()}

        evaluation = build_evaluation(run, questions, chunks, rank_all)
        write_site(args.out, list(engine.papers.values()), chunks, store.all_vectors(), evaluation)
    print(f"Wrote {len(chunks)} passages and {len(questions)} questions to {args.out}")


if __name__ == "__main__":
    sys.exit(main())

"""Files the static site needs: passages, vectors and where every search put the right passage."""

import json
from collections.abc import Callable, Collection, Sequence
from dataclasses import asdict
from pathlib import Path
from statistics import fmean, median

import numpy as np

from rag.evaluate import METRICS, Record, Run, paired_changes
from rag.metrics import bootstrap_ci, matches
from rag.models import Chunk, Paper, Question
from rag.questions import LANGUAGES
from rag.retrieval import CANDIDATES

# Question and language -> every chunk id in order, for the two first-stage searches.
RankAll = Callable[[str, str], dict[str, list[str]]]


def best_rank(ranked: Sequence, right: Collection) -> int | None:
    return next((rank for rank, item in enumerate(ranked, start=1) if item in right), None)


def build_evaluation(
    run: Run, questions: list[Question], chunks: list[Chunk], rank_all: RankAll
) -> dict[str, object]:
    """The published run, plus the rank of the right passage below the cut it could not record."""
    index = {chunk.id: i for i, chunk in enumerate(chunks)}
    records = {(r.question_id, r.language, r.variant): r for r in run.records}
    variants = list(dict.fromkeys(r.variant for r in run.records))
    rows = []
    for question in questions:
        quotes = [quote for evidence in question.evidence for quote in evidence.quotes]
        right = [c.id for c in chunks if any(matches(c.text, quote) for quote in quotes)]
        languages = {}
        for language in LANGUAGES:
            lists = {v: records[question.id, language, v].chunk_ids for v in variants}
            full = rank_all(question.text[language], language)
            for variant, ranked in full.items():
                if ranked[:CANDIDATES] != lists[variant]:
                    raise ValueError(
                        f"{question.id} in {language}: {variant} no longer gives the published "
                        "result, so its deeper ranks would describe another search"
                    )
            languages[language] = {
                "ranks": {v: best_rank(full.get(v, lists[v]), right) for v in variants},
                "lists": {v: [index[chunk_id] for chunk_id in lists[v]] for v in variants},
            }
        rows.append(
            {
                "id": question.id,
                "kind": question.kind,
                "text": question.text,
                "source": {"paper": question.evidence[0].paper_id, "quote": question.evidence[0].quote},
                "right": [index[chunk_id] for chunk_id in right],
                "languages": languages,
            }
        )
    scores = {
        v: {lang: _scores([r for r in run.records if (r.variant, r.language) == (v, lang)]) for lang in LANGUAGES}
        for v in variants
    }
    changes = {v: [round(x, 4) for x in change] for v, change in paired_changes(run).items()}
    return {"scores": scores, "against_dense": changes, "questions": rows}


def _scores(records: list[Record]) -> dict[str, object]:
    result: dict[str, object] = {}
    for name in METRICS:
        values = [getattr(r, name) for r in records]
        result[name] = [round(x, 4) for x in (fmean(values), *bootstrap_ci(values))]
    result["median_ms"] = round(median(r.timings_ms["total"] for r in records), 1)
    return result


def write_site(
    out: Path, papers: list[Paper], chunks: list[Chunk], vectors: np.ndarray, evaluation: dict
) -> None:
    out.mkdir(parents=True, exist_ok=True)
    position = {paper.arxiv_id: i for i, paper in enumerate(papers)}
    passages = [[position[c.paper_id], c.section, c.text] for c in chunks]
    _write_json(out / "corpus.json", {"papers": [asdict(p) for p in papers], "passages": passages})
    _write_json(out / "evaluation.json", evaluation)
    # One scale for all: only the order of the scores matters.
    small = np.round(vectors * (127 / np.abs(vectors).max())).astype(np.int8)
    (out / "vectors.bin").write_bytes(small.tobytes())


def _write_json(path: Path, value: object) -> None:
    text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    path.write_text(text + "\n", encoding="utf-8", newline="\n")

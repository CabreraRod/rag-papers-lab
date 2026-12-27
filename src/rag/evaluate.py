"""Run every retrieval variant over the questions and summarise the results."""

import json
import math
from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from statistics import fmean, median
from typing import Protocol

from rag.metrics import bootstrap_ci, covered, mrr_at, ndcg_at, recall_at
from rag.models import Question, Split
from rag.questions import LANGUAGES
from rag.retrieval import SearchResult, Variant

METRICS = {
    "recall_5": "Recall@5",
    "recall_20": "Recall@20",
    "mrr_10": "MRR@10",
    "ndcg_10": "nDCG@10",
}


@dataclass(frozen=True)
class Record:
    question_id: str
    language: str
    variant: str
    chunk_ids: list[str]
    recall_5: float
    recall_20: float
    mrr_10: float
    ndcg_10: float
    timings_ms: dict[str, float]


@dataclass(frozen=True)
class Run:
    created_at: str
    config: dict[str, object]
    records: list[Record]


class Searcher(Protocol):
    def search(self, query: str, variant: Variant) -> SearchResult: ...


def select_questions(questions: list[Question], split: Split, final: bool) -> list[Question]:
    if split.startswith("test") and not final:
        raise ValueError("the test questions are reserved for the final result; add --final to use them")
    selected = [q for q in questions if q.split == split and q.reviewed and q.evidence]
    if not selected:
        raise ValueError(f"there are no reviewed questions with evidence in {split!r}")
    return selected


def evaluate(
    questions: list[Question],
    retriever: Searcher,
    texts: dict[str, str],
    variants: list[Variant],
    config: dict[str, object],
) -> Run:
    records = []
    for variant in variants:
        retriever.search("warm up", variant)  # the first call pays for loading and caches
        for question in questions:
            for language in LANGUAGES:
                result = retriever.search(question.text[language], variant)
                records.append(score(question, language, variant, result, texts))
    return Run(datetime.now(UTC).isoformat(timespec="milliseconds"), config, records)


def score(
    question: Question, language: str, variant: str, result: SearchResult, texts: dict[str, str]
) -> Record:
    ranked = [texts[hit.chunk_id] for hit in result.hits]
    evidence = [item.quotes for item in question.evidence]
    found, total = covered(ranked, evidence), len(evidence)
    return Record(
        question_id=question.id,
        language=language,
        variant=variant,
        chunk_ids=[hit.chunk_id for hit in result.hits],
        recall_5=recall_at(found, total, 5),
        recall_20=recall_at(found, total, 20),
        mrr_10=mrr_at(ranked, evidence, 10),
        ndcg_10=ndcg_at(found, total, 10),
        timings_ms=result.timings_ms,
    )


def to_markdown(run: Run) -> str:
    """One row per variant and language: mean [95% interval], then latency."""
    lines = [
        "| Variant | Language | " + " | ".join(METRICS.values()) + " | Median ms | p95 ms |",
        "|---" * (len(METRICS) + 4) + "|",
    ]
    groups = dict.fromkeys((r.variant, r.language) for r in run.records)
    for variant, language in groups:
        rows = [r for r in run.records if (r.variant, r.language) == (variant, language)]
        scores = [_interval(rows, lambda r, name=name: getattr(r, name)) for name in METRICS]
        times = sorted(r.timings_ms["total"] for r in rows)
        p95 = times[math.ceil(0.95 * len(times)) - 1]
        cells = [variant, language, *scores, f"{median(times):.0f}", f"{p95:.0f}"]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def paired_changes(run: Run, baseline: str = "dense") -> dict[str, tuple[float, float, float]]:
    """Mean nDCG@10 change per question, both languages together, with its 95% interval.

    Comparing question by question removes the noise of some being harder than others.
    """
    scores: dict[str, dict[str, list[float]]] = {}
    for r in run.records:
        scores.setdefault(r.variant, {}).setdefault(r.question_id, []).append(r.ndcg_10)
    if baseline not in scores:
        return {}
    changed = {}
    for variant in scores:
        if variant != baseline:
            changes = [fmean(v) - fmean(scores[baseline][q]) for q, v in scores[variant].items()]
            changed[variant] = (fmean(changes), *bootstrap_ci(changes))
    return changed


def differences(run: Run, baseline: str = "dense") -> str:
    parts = [
        f"{variant} {mean:+.2f} [{low:+.2f}, {high:+.2f}]"
        for variant, (mean, low, high) in paired_changes(run, baseline).items()
    ]
    return f"nDCG@10 against {baseline}: {', '.join(parts)}" if parts else ""


def extremes(
    run: Run, before: str, after: str, language: str
) -> tuple[tuple[Record, Record] | None, tuple[Record, Record] | None]:
    """The question that gained most nDCG@10 between two variants and the one that lost most.

    Either is None when no question gained, or none lost.
    """
    rows = {(r.question_id, r.variant): r for r in run.records if r.language == language}
    pairs = [(r, rows[question, after]) for (question, variant), r in rows.items() if variant == before]
    changes = [(new.ndcg_10 - old.ndcg_10, (old, new)) for old, new in pairs]
    most, least = max(changes, key=lambda c: c[0]), min(changes, key=lambda c: c[0])
    return (most[1] if most[0] > 0 else None), (least[1] if least[0] < 0 else None)


def _interval(rows: list[Record], value: Callable[[Record], float]) -> str:
    values = [value(row) for row in rows]
    low, high = bootstrap_ci(values)
    return f"{fmean(values):.2f} [{low:.2f}, {high:.2f}]"


def save_run(run: Run, directory: Path) -> Path:
    name = run.created_at.replace(":", "").replace("+0000", "Z")
    path = Path(directory) / f"{name}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(asdict(run), ensure_ascii=False, indent=1)
    path.write_text(text + "\n", encoding="utf-8", newline="\n")
    return path


def load_run(path: Path) -> Run:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return Run(data["created_at"], data["config"], [Record(**r) for r in data["records"]])
